"""ProfileManager — owns the per-install shared.db and the active per-profile save.db.

Connection-as-identity: a profile's save.db connection IS the user
scope; repos take that connection, no `user_id` threading. Deleting a profile dir is a
total delete. Single active profile at a time.
"""
from __future__ import annotations

import shutil
import threading
from pathlib import Path

from src.b_core import paths
from src.b_core.event_bus import EventBus
from src.c_data.database import Database
from src.c_data.migrations import PROFILE_MIGRATIONS, SHARED_MIGRATIONS

DEFAULT_PROFILE = "default"


class ProfileError(RuntimeError):
    pass


class ProfileNotFoundError(ProfileError):
    pass


class ProfileManager:
    def __init__(self, root_dir: Path | None = None) -> None:
        self._root = Path(root_dir) if root_dir else paths.app_data_root()
        self._profiles_dir = self._root / "profiles"
        self._shared_db_path = self._root / "shared.db"
        self._profiles_dir.mkdir(parents=True, exist_ok=True)

        self._lock = threading.RLock()
        self._shared_db: Database | None = None
        self._active_profile: str | None = None
        self._active_db: Database | None = None
        self._event_bus: EventBus | None = None

    # ---- shared (per-install) --------------------------------------------
    @property
    def shared_db(self) -> Database:
        with self._lock:
            if self._shared_db is None:
                self._shared_db = Database(self._shared_db_path, SHARED_MIGRATIONS)
            return self._shared_db

    # ---- profiles ---------------------------------------------------------
    def list_profiles(self) -> list[str]:
        if not self._profiles_dir.is_dir():
            return []
        return sorted(
            p.name for p in self._profiles_dir.iterdir()
            if p.is_dir() and (p / "save.db").is_file()
        )

    def create_profile(self, name: str) -> str:
        with self._lock:
            prof_dir = self._profiles_dir / name
            if prof_dir.exists():
                raise ProfileError(f"profile {name!r} already exists")
            (prof_dir / "media").mkdir(parents=True)
            (prof_dir / "vectors").mkdir()
            Database(prof_dir / "save.db", PROFILE_MIGRATIONS).close() # run migrations, close
            return name

    def ensure_profile(self, name: str = DEFAULT_PROFILE) -> str:
        """Create the profile if absent and make it active. Returns its name."""
        with self._lock:
            if name not in self.list_profiles():
                self.create_profile(name)
            if self._active_profile != name:
                self.switch_profile(name)
            return name

    def switch_profile(self, name: str) -> None:
        with self._lock:
            save_path = self._profiles_dir / name / "save.db"
            if not save_path.is_file():
                raise ProfileNotFoundError(f"profile {name!r} not found")
            if self._active_profile == name:
                return
            if self._active_db is not None:
                self._active_db.close()
            self._active_profile = name
            self._active_db = Database(save_path, PROFILE_MIGRATIONS)
            self._event_bus = EventBus() # fresh bus per profile

    def delete_profile(self, name: str) -> None:
        with self._lock:
            if self._active_profile == name:
                raise ProfileError(f"cannot delete the active profile {name!r}")
            prof_dir = self._profiles_dir / name
            if not prof_dir.is_dir():
                raise ProfileNotFoundError(f"profile {name!r} not found")
            shutil.rmtree(prof_dir) # total delete

    # ---- active scope -----------------------------------------------------
    @property
    def active_profile(self) -> str | None:
        return self._active_profile

    @property
    def active_db(self) -> Database:
        if self._active_db is None:
            raise ProfileError("no active profile; call ensure_profile()/switch_profile() first")
        return self._active_db

    @property
    def event_bus(self) -> EventBus:
        if self._event_bus is None:
            raise ProfileError("no active profile; event bus unavailable")
        return self._event_bus

    @property
    def profile_dir(self) -> Path:
        """The active profile's directory (holds save.db, media/, vectors/) — per-profile user data,
        tmp-isolated under the install root. The home for per-profile app data like session records."""
        if self._active_profile is None:
            raise ProfileError("no active profile")
        return self._profiles_dir / self._active_profile

    @property
    def media_dir(self) -> Path:
        if self._active_profile is None:
            raise ProfileError("no active profile")
        return self._profiles_dir / self._active_profile / "media"

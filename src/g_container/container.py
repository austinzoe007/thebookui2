"""Container — the one wiring site (clean repo).

Builds the app graph: config + the active profile DB → repos → the conditioning substrate →
the games + casino. The cast is synthetic. Each provider is a thin construction so the routes and
templates work.
"""
from __future__ import annotations

from pathlib import Path

from src.b_core.config import ConfigManager
from src.b_core.toy_controller_local import IntifaceToyController
from src.c_data.profile_manager import DEFAULT_PROFILE, ProfileManager
from src.c_data.repositories import (
    BullRepository,
    CreditRepository,
    MemoryRepository,
    ScoreRepository,
)
from src.f_services.arcade.roulette_service import FapRouletteService
from src.f_services.casino.blackjack import Blackjack
from src.f_services.casino.casino_service import CasinoService
from src.f_services.casino.craps import CrapsTable
from src.f_services.casino.mantra_service import MantraService
from src.f_services.casino.poker import PokerTable
from src.f_services.casino.spin_the_slut import SpinTheSlut
from src.f_services.conditioning.breeding_log import BreedingLog
from src.f_services.conditioning.chastity import ChastityService
from src.f_services.conditioning.insecurity_learner import InsecurityLearner
from src.f_services.conditioning.orgasm_log import OrgasmLog
from src.f_services.conditioning.tasks import TaskService
from src.f_services.conditioning.toy_autodrive import ToyAutoDrive
from src.f_services.conditioning.trigger_service import TriggerService
from src.f_services.games.accepted_world import AcceptedWorld
from src.f_services.games.basement import Basement
from src.f_services.games.bloodline import Bloodline, dams, sires
from src.f_services.games.censor import CensorGame
from src.f_services.games.cleanup_crew import CleanupCrew
from src.f_services.games.corruption import Corruption
from src.f_services.games.diary import DiaryGame
from src.f_services.games.dress_heels import DressAndHeels
from src.f_services.games.honest_ruler import HonestRuler
from src.f_services.games.hope_gamble import HopeGamble
from src.f_services.games.invitation import BoundaryScenario
from src.f_services.games.keep_up import KeepUp
from src.f_services.games.live_reporting import LiveReporting
from src.f_services.games.lottery import LotteryDraw
from src.f_services.games.making_rent import MakingRent
from src.f_services.games.milker import Milker
from src.f_services.games.rent import RentGame
from src.f_services.games.scouting import ScoutingDraft, demo_pool
from src.f_services.games.throughput import ThroughputEngine
from src.f_services.games.watch_obey import WatchObey
from src.f_services.reveal.reveal_service import RevealService


class Container:
    """The app graph. Repos are built per-call on the active profile DB (connection-as-identity);
    stateful games are process singletons (via ``_one``/``_shared``) so per-session state persists
    across routes; ``start_*`` replaces a singleton to begin a fresh round."""

    def __init__(self, profiles: ProfileManager, config: ConfigManager) -> None:
        self.profiles = profiles
        self.config = config
        self._shared: dict = {}

    def _one(self, key: str, build):
        if key not in self._shared:
            self._shared[key] = build()
        return self._shared[key]

    # --- repositories (on the active profile DB) ---------------------------------------------
    @property
    def bulls(self) -> BullRepository:
        return BullRepository(self.profiles.active_db)

    @property
    def scores(self) -> ScoreRepository:
        return ScoreRepository(self.profiles.active_db)

    @property
    def credits(self) -> CreditRepository:
        return CreditRepository(self.profiles.active_db)

    @property
    def memory(self) -> MemoryRepository:
        return MemoryRepository(self.profiles.active_db)

    # --- conditioning substrate ---------------------------------------------------------------
    def mantras(self) -> MantraService:
        return MantraService(self.bulls, self.scores, self.credits, self.memory)

    def trigger(self) -> TriggerService:
        return TriggerService(self.memory, self.mantras())

    def orgasm_log(self) -> OrgasmLog:
        return OrgasmLog(self.memory)

    def breeding_log(self) -> BreedingLog:
        return BreedingLog(self.memory, self.orgasm_log())

    def learner(self) -> InsecurityLearner:
        return InsecurityLearner(self.memory)

    def chastity(self) -> ChastityService:
        return ChastityService(self.memory)

    def tasks(self) -> TaskService:
        # retrieval severed (tasks ground to nothing here)
        return TaskService(self.memory, self.learner())

    def reveals(self) -> RevealService:
        # SYNTHETIC: fictional confession lines + a generic voice (text-only until a TTS is wired)
        return RevealService()

    # --- hardware seam: the USER'S OWN toy (dormant no-op when no device) ---------------------
    def toy(self) -> IntifaceToyController:
        return self._one("toy", lambda: IntifaceToyController())

    def toy_autodrive(self) -> ToyAutoDrive:
        return ToyAutoDrive(self.toy())

    # --- games --------------------------------------------------------------------------------
    def censor_game(self) -> CensorGame:
        return CensorGame(self.memory, self.credits)

    def diary_game(self) -> DiaryGame:
        return DiaryGame(self.memory, self.credits, self.reveals(), self.trigger())

    def cleanup_crew(self) -> CleanupCrew:
        return CleanupCrew(self.tasks())

    def hope_gamble(self) -> HopeGamble:
        return self._one("hope_gamble", lambda: HopeGamble(tone="warm"))

    def start_hope_gamble(self, *, tone: str = "warm") -> HopeGamble:
        self._shared["hope_gamble"] = HopeGamble(tone=tone)
        return self._shared["hope_gamble"]

    def basement(self) -> Basement:
        return self._one("basement", lambda: Basement(tone="cruel"))

    def start_basement(self, *, tone: str = "cruel") -> Basement:
        self._shared["basement"] = Basement(tone=tone)
        return self._shared["basement"]

    def honest_ruler(self) -> HonestRuler:
        return self._one("honest_ruler", lambda: HonestRuler(tone="cruel"))

    def rent(self) -> RentGame:
        return self._one("rent", lambda: RentGame(self.memory, self.credits))

    def start_rent(self, *, tone: str = "rival") -> RentGame:
        game = RentGame(self.memory, self.credits, tone=tone)
        game.start()
        self._shared["rent"] = game
        return game

    def throughput(self) -> ThroughputEngine:
        return self._one("throughput", lambda: ThroughputEngine(setting="gangbang"))

    def start_throughput(self, *, setting: str = "gangbang") -> ThroughputEngine:
        self._shared["throughput"] = ThroughputEngine(setting=setting)
        return self._shared["throughput"]

    def tryouts(self) -> ScoutingDraft:
        return self._one("tryouts", lambda: ScoutingDraft(demo_pool(), her_favorite="enjoyment"))

    def start_tryouts(self) -> ScoutingDraft:
        self._shared["tryouts"] = ScoutingDraft(demo_pool(), her_favorite="enjoyment")
        return self._shared["tryouts"]

    def bloodline(self) -> Bloodline:
        return self._one("bloodline", lambda: Bloodline(self.memory, self.credits))

    def breeding_sires(self) -> list[dict]:
        return sires()

    def breeding_dams(self) -> list[dict]:
        return dams()

    def keep_up(self) -> KeepUp:
        return self._one("keep_up", lambda: KeepUp())

    def start_keep_up(self) -> KeepUp:
        self._shared["keep_up"] = KeepUp()
        return self._shared["keep_up"]

    def watch_obey(self) -> WatchObey:
        return self._one("watch_obey", lambda: WatchObey())

    def start_watch_obey(self) -> WatchObey:
        self._shared["watch_obey"] = WatchObey()
        return self._shared["watch_obey"]

    def accepted_world(self) -> AcceptedWorld:
        return self._one("accepted_world", lambda: AcceptedWorld())

    def start_accepted_world(self) -> AcceptedWorld:
        self._shared["accepted_world"] = AcceptedWorld()
        return self._shared["accepted_world"]

    def dress_heels(self) -> DressAndHeels:
        return self._one("dress_heels", lambda: DressAndHeels(self.memory, self.credits))

    def start_dress_heels(self) -> DressAndHeels:
        self._shared["dress_heels"] = DressAndHeels(self.memory, self.credits)
        return self._shared["dress_heels"]

    def corruption(self) -> Corruption:
        return self._one("corruption", lambda: Corruption())

    def start_corruption(self) -> Corruption:
        self._shared["corruption"] = Corruption()
        return self._shared["corruption"]

    def making_rent(self) -> MakingRent:
        return self._one("making_rent", lambda: MakingRent())

    def start_making_rent(self) -> MakingRent:
        self._shared["making_rent"] = MakingRent()
        return self._shared["making_rent"]

    def invitation(self) -> BoundaryScenario:
        return self._one("invitation", lambda: BoundaryScenario())

    def start_invitation(self) -> BoundaryScenario:
        self._shared["invitation"] = BoundaryScenario()
        return self._shared["invitation"]

    def live_reporting(self) -> LiveReporting:
        return self._one("live_reporting", lambda: LiveReporting(self.memory, self.credits))

    def start_live_reporting(self, reporter: str = "nova") -> LiveReporting:
        self._shared["live_reporting"] = LiveReporting(self.memory, self.credits, reporter)
        return self._shared["live_reporting"]

    def lottery(self) -> LotteryDraw:
        return self._one("lottery", lambda: LotteryDraw(self.memory, self.credits))

    def start_lottery(self) -> LotteryDraw:
        self._shared["lottery"] = LotteryDraw(self.memory, self.credits)
        return self._shared["lottery"]

    def milker(self) -> Milker:
        return self._one("milker", lambda: Milker(self.orgasm_log(), self.breeding_log()))

    def start_milker(self, mode: str = "harvest", intensity: str = "standard",
                     framer: str = "nova") -> Milker:
        game = Milker(self.orgasm_log(), self.breeding_log())
        game.start(mode, intensity, framer)
        self._shared["milker"] = game
        return game

    # --- casino -------------------------------------------------------------------------------
    def blackjack(self) -> Blackjack:
        return self._one("blackjack", lambda: Blackjack(self.memory, self.credits))

    def start_blackjack(self, host: str = "nova") -> Blackjack:
        self._shared["blackjack"] = Blackjack(self.memory, self.credits, host=host)
        return self._shared["blackjack"]

    def poker(self) -> PokerTable:
        return self._one("poker", lambda: PokerTable(self.memory, self.credits))

    def start_poker(self, bull: str = "the bull") -> PokerTable:
        self._shared["poker"] = PokerTable(self.memory, self.credits, bull=bull)
        return self._shared["poker"]

    def craps(self) -> CrapsTable:
        return self._one("craps", lambda: CrapsTable(self.memory, self.credits))

    def start_craps(self) -> CrapsTable:
        old = self._shared.get("craps")
        if isinstance(old, CrapsTable):
            old.clear_bet()
        self._shared["craps"] = CrapsTable(self.memory, self.credits)
        return self._shared["craps"]

    def spin_the_slut(self) -> SpinTheSlut:
        return self._one("spin_the_slut", lambda: SpinTheSlut(self.memory, self.credits))

    def start_spin_the_slut(self) -> SpinTheSlut:
        self._shared["spin_the_slut"] = SpinTheSlut(self.memory, self.credits)
        return self._shared["spin_the_slut"]

    def casino_service(self) -> CasinoService:
        return CasinoService(self.credits, self.memory)

    def roulette(self) -> FapRouletteService:
        return FapRouletteService(self.bulls)


def build_container(
    *, root_dir: Path | None = None, profile: str = DEFAULT_PROFILE
) -> Container:
    """Build the app graph and activate a profile. The one wiring site."""
    profiles = ProfileManager(root_dir=root_dir)
    profiles.ensure_profile(profile)
    config = ConfigManager()
    return Container(profiles, config)

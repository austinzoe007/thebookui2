"""ScoutingDraft — the scouting/draft + selection engine.

The shared sub-system, built ONCE (DRY): Bull Tryouts is this standalone; Onyx's "Their Baby" is this aimed at her breeding, with the emasculation framing. A real sports-GM draft:

  SCOUT — a pool of candidates with HIDDEN breeding axes. Scouting actions are LIMITED (you can't
           test everyone), so you gamble budget on who to evaluate — a scout reveals the true axes.
  RANK — the standings by breeding score. He is in the pool too, rigged LAST — the SPH is the
           ranking itself (he scouts and ranks his own betters), a mechanic not a caption.
  SELECT — pick the bull to breed her, optimising the breeding score across the axes vs HER
           preference (the biggest vs the one she's most into). Real multi-axis strategy; his agency
           is agency in his own exclusion. The better the bull he picks, the more it confirms his
           inadequacy.

Pure of LLM/web/repos — axis-agnostic (candidates carry an ``axes`` dict; the web feeds SIZE/
ENJOYMENT from the real ``LeagueRow.per_axis`` + the bull stable). ``her_favorite`` boosts the axis
she most responds to (``her_reactions``). Phase 3 (the witnessed breeding / conception) hands off to
the live loop + the Bloodline. Eugenics framing is FLAVOR-ONLY, kept light. The bull stable is
here it's stats + invented names.
"""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

_DEFAULT_WEIGHTS = {"size": 0.6, "enjoyment": 0.4} # mirrors the League's size/enjoyment weights
_FAVORITE_BOOST = 1.6 # her preferred axis weighs this much more


@dataclass
class Candidate:
    id: str
    name: str
    axes: dict[str, float] # hidden until scouted (values ~0..1)
    is_him: bool = False # the cuck — rigged low, anchored last
    scouted: bool = False


class ScoutingDraft:
    SCOUT_BUDGET = 3 # limited scouting actions — you can't test the whole pool

    def __init__(self, candidates: list[Candidate], *, weights: dict[str, float] | None = None,
                 her_favorite: str | None = None, rng: Random | None = None) -> None:
        self._pool = list(candidates)
        self._base_weights = dict(weights) if weights else dict(_DEFAULT_WEIGHTS)
        self._favorite = her_favorite
        self._rng = rng or Random()
        self.budget = self.SCOUT_BUDGET
        self.selected_id: str | None = None

    def _weights(self) -> dict[str, float]:
        w = dict(self._base_weights)
        if self._favorite and self._favorite in w:
            w[self._favorite] = round(w[self._favorite] * _FAVORITE_BOOST, 3)
        return w

    def breeding_score(self, c: Candidate) -> float:
        """Weighted blend of the candidate's axes, scaled 0–100 (the League idiom)."""
        w = self._weights()
        num = sum(c.axes.get(a, 0.0) * wt for a, wt in w.items())
        den = sum(w.get(a, 0.0) for a in w)
        return round(num / den * 100.0, 1) if den else 0.0

    def _find(self, cid: str) -> Candidate | None:
        return next((c for c in self._pool if c.id == cid), None)

    def scout(self, cid: str) -> Candidate | None:
        """Spend a scouting action to reveal a candidate's axes. No-op if out of budget, scouted,
        himself (you know what you are), or an unknown id. Returns the candidate, or None."""
        c = self._find(cid)
        if c is None or c.is_him or c.scouted or self.budget <= 0:
            return None
        c.scouted = True
        self.budget -= 1
        return c

    def rankings(self) -> list[dict]:
        """The standings: scouted candidates carry a real score, unscouted show None ('?'); he is
        anchored dead last regardless. Scouted sort best→worst; unscouted by name (the hidden score
        must NOT leak the order — that's the point of scouting); him at the bottom."""
        rows = sorted(
            self._pool,
            key=lambda c: (
                c.is_him,
                0 if c.scouted else 1,
                -self.breeding_score(c) if c.scouted else 0.0,
                c.name,
            ),
        )
        out = []
        for i, c in enumerate(rows, start=1):
            out.append({"id": c.id, "name": c.name, "is_him": c.is_him, "scouted": c.scouted,
                        "score": self.breeding_score(c) if c.scouted else None, "rank": i})
        return out

    def his_row(self) -> dict | None:
        for r in self.rankings():
            if r["is_him"]:
                return r
        return None

    def select(self, cid: str) -> dict:
        """Phase 2 — pick the bull to breed her. Selecting himself is rejected (he can't breed her).
        Returns the pick + the gap vs his own score (the SPH), or ok=False if the id is unknown."""
        c = self._find(cid)
        if c is None:
            return {"ok": False, "line": "No such candidate."}
        if c.is_him:
            return {"ok": False, "line": "You? No. You don't get to breed her. Pick a real one."}
        self.selected_id = cid
        him = next((b for b in self._pool if b.is_him), None)
        his_score = self.breeding_score(him) if him else 0.0
        score = self.breeding_score(c)
        return {"ok": True, "id": cid, "name": c.name, "score": score,
                "his_score": his_score, "gap": round(score - his_score, 1), "scouted": c.scouted,
                "line": f"You picked {c.name} to breed her — and optimised your own replacement."}

    def summary(self) -> dict:
        return {"budget": self.budget, "max_budget": self.SCOUT_BUDGET,
                "pool": len(self._pool), "scouted": sum(1 for c in self._pool if c.scouted),
                "her_favorite": self._favorite, "selected": self.selected_id,
                "rankings": self.rankings(), "his": self.his_row()}


def candidates_from(rows: list[dict], *, him_id: str | None = None) -> list[Candidate]:
    """Build a pool from simple {id, name, axes, is_him} dicts (the web adapts LeagueRow data)."""
    out = []
    for r in rows:
        is_him = bool(r.get("is_him", him_id is not None and r["id"] == him_id))
        out.append(Candidate(id=str(r["id"]), name=str(r.get("name", r["id"])),
                             axes=dict(r.get("axes", {})), is_him=is_him))
    return out


def demo_pool() -> list[Candidate]:
    """A representative build-now pool (clips bulls + him) so the draft is always playable. The
    build-up swaps this for the real ``LeagueRow.per_axis`` + bull stable + a her_reactions axis."""
    return candidates_from([
        {"id": "zane", "name": "Zane", "axes": {"size": 0.88, "enjoyment": 0.82}},
        {"id": "kase", "name": "Kase", "axes": {"size": 0.74, "enjoyment": 0.61}},
        {"id": "reed", "name": "Reed", "axes": {"size": 0.52, "enjoyment": 0.9}},
        {"id": "drake", "name": "Drake", "axes": {"size": 0.95, "enjoyment": 0.55}},
        {"id": "rook", "name": "Rook", "axes": {"size": 0.66, "enjoyment": 0.78}},
        {"id": "him", "name": "You", "axes": {"size": 0.14, "enjoyment": 0.12}, "is_him": True},
    ])

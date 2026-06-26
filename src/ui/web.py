"""Flask app factory — the games / casino / tools app.

A Home that links every game + the casino + the tools, the per-game pages and their POST
actions, the casino tables, the conditioning tools (chastity / tasks / devices), and a tiny flavour
API (reveal / trigger / subliminal) used by base.html's overlay JS. Everything goes through the
container — no service modules are imported here.

Stateless flavour: the casino mantra / tasks / trigger pages need a little per-process scratch
(what was, in the original, the live-session scratchpad). Since the clean container has no live
session, this factory keeps its own small in-memory scratch dict — flavour only, never persisted.
"""
from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

log = logging.getLogger("thebook.web")

# Faint conditioning snippets for the subliminal overlay (invented).
_SUBLIMINALS: tuple[str, ...] = (
    "you last", "her bull", "know your place", "watch", "again", "his", "lower",
    "she chose better", "stay down", "good boy", "watch and learn",
)


def _coerce_float(v, default: float, lo: float | None = None, hi: float | None = None) -> float:
    """Never-raise form-float coercion (avoid 500s on bad input)."""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    if lo is not None:
        x = max(lo, x)
    return min(hi, x) if hi is not None else x


def _coerce_int(v, default: int, lo: int | None = None, hi: int | None = None) -> int:
    """Never-raise form-int coercion (tolerates '3.0' / blanks; clamps)."""
    try:
        x = int(float(v))
    except (TypeError, ValueError):
        return default
    if lo is not None:
        x = max(lo, x)
    return min(hi, x) if hi is not None else x


def create_app(container) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")

    # Per-process flavour scratch (replaces the original live-session scratchpad). Flavour only.
    scratch: dict = {
        "mantra_line": None, "mantra_result": None,
        "task": None, "task_result": None,
        "trigger": None, "trigger_result": None,
    }

    def _confession_out() -> str:
        """A throwaway temp path for the (synthetic, text-only) confession render."""
        return str(Path(tempfile.gettempdir()) / "thebook" / "_confession.wav")

    # ======================================================================================
    # Home — links every game + casino + tools (the brand points here)
    # ======================================================================================
    @app.route("/")
    def home():
        games = [
            ("diary", "The Diary", "pay-to-open confession + recite"),
            ("cleanup", "Cleanup Crew", "the aftermath service sequence"),
            ("hope_gamble", "The Crush", "intermittent-reinforcement hope game"),
            ("basement", "The Basement", "earwitness stealth / risk"),
            ("honest_ruler", "Honest Ruler", "the SPH measuring prop"),
            ("rent", "Rent", "provider / budget loop"),
            ("floor", "The Floor", "real-time throughput night"),
            ("tryouts", "Bull Tryouts", "scouting / draft"),
            ("bloodline", "The Bloodline", "breed -> raise lineage"),
            ("keep_up", "Keep Up", "coupled-meter brinkmanship"),
            ("watch_obey", "Watch & Obey", "gaze / attention discipline"),
            ("accepted", "The Accepted World", "social-exposure status economy"),
            ("dress", "Dress & Heels", "budgeted curation + heel worship"),
            ("invitation", "The Invitation", "consent-judo over one play-limit"),
            ("making_rent", "Making Rent", "financial-desperation booker loop"),
            ("corruption", "The Corruption", "corrupt -> supply on the neglect ledger"),
            ("reporting", "Live Reporting", "drip + pay-gate + reply-influence"),
            ("milker", "The Milker", "the wasted-loads auto-toy"),
            ("lottery", "The Lottery", "who-gets-her near-miss draw"),
        ]
        casino = [
            ("casino", "Casino", "the Huff & Puff house-building slot"),
            ("blackjack", "Blackjack", "win = her touch / lose = the bull"),
            ("poker", "Poker", "heads-up Hold'em — she's the pot"),
            ("craps", "Craps", "pass-line craps with bull shooters"),
            ("spin_the_slut", "Spin the Slut", "the betting wheel"),
        ]
        tools = [
            ("chastity", "Chastity", "mental / honor lock + permission"),
            ("tasks", "Tasks", "graded, readiness-gated tasks"),
            ("devices", "Devices", "your synced stroker (Intiface)"),
            ("trigger", "Trigger", "trained word + mantra reflex"),
        ]
        return render_template("home.html", games=games, casino=casino, tools=tools)

    # ======================================================================================
    # Flavour API — tiny, failure-tolerant; called by base.html's overlay JS
    # ======================================================================================
    @app.route("/api/reveal")
    def api_reveal():
        """Next mood-picked reveal as JSON — the overlay fetches this. {} on nothing."""
        try:
            r = container.reveals().next()
        except Exception: # noqa: BLE001 — flavour, never block the page
            r = None
        if r is None:
            return jsonify({})
        return jsonify({"kind": r.kind, "text": r.text})

    @app.route("/api/reveal/confession", methods=["POST"])
    def api_reveal_confession():
        """A (synthetic, text-only) confession line as JSON. {} on nothing."""
        try:
            r = container.reveals().confession_tape(_confession_out())
        except Exception: # noqa: BLE001
            r = None
        if r is None:
            return jsonify({})
        return jsonify({"kind": r.kind, "text": r.text})

    @app.route("/api/trigger")
    def api_trigger():
        """The current trained-trigger word. {} on nothing."""
        try:
            return jsonify({"word": container.trigger().word()})
        except Exception: # noqa: BLE001
            return jsonify({})

    @app.route("/api/subliminal")
    def api_subliminal():
        """A faint fictional snippet for the player to flash over the clips."""
        import random
        try:
            return jsonify({"text": random.choice(_SUBLIMINALS)})
        except Exception: # noqa: BLE001
            return jsonify({})

    # ======================================================================================
    # The Diary: pay-to-open her confession, recite it back (graded)
    # ======================================================================================
    @app.route("/diary")
    def diary():
        return render_template("diary.html", state=container.diary_game().state())

    @app.route("/diary/open", methods=["POST"])
    def diary_open():
        """Pay to open the next entry — a (synthetic, text-only) confession, then charge."""
        game = container.diary_game()
        r = game.open_entry(_confession_out())
        r["state"] = game.state() # the post-open readout (the next cost has risen)
        return jsonify(r)

    @app.route("/diary/recite", methods=["POST"])
    def diary_recite():
        """Recite the confession back — graded + installed as a trigger (the conditioning hook)."""
        return jsonify(container.diary_game().recite(
            request.form.get("line", ""), request.form.get("typed", "")))

    # ======================================================================================
    # Cleanup Crew: the aftermath service sequence + a warm landing
    # ======================================================================================
    @app.route("/cleanup")
    def cleanup():
        crew = container.cleanup_crew()
        steps = [{"id": t.id, "title": t.title, "instruction": t.instruction,
                  "done_line": t.done_line} for t in crew.sequence(be_her=True)]
        return render_template("cleanup.html", steps=steps, landing=crew.landing())

    @app.route("/cleanup/complete", methods=["POST"])
    def cleanup_complete():
        """Honor-complete one cleanup step — credits the learner + returns its done_line taunt."""
        return jsonify(container.cleanup_crew().complete(request.form.get("task_id", "")))

    # ======================================================================================
    # The Hope-Gamble: the intermittent-reinforcement crush game
    # ======================================================================================
    @app.route("/hope-gamble")
    def hope_gamble():
        return render_template("hope_gamble.html", state=container.hope_gamble().summary())

    @app.route("/hope-gamble/start", methods=["POST"])
    def hope_gamble_start():
        """(Re)start the gamble — tone warm or cold."""
        tone = "cold" if request.form.get("tone") == "cold" else "warm"
        return jsonify(container.start_hope_gamble(tone=tone).summary())

    @app.route("/hope-gamble/opening", methods=["POST"])
    def hope_gamble_opening():
        """Issue the next 'maybe you' opening (variable-ratio) — read it, then reach or restrain."""
        o = container.hope_gamble().opening()
        return jsonify({"line": o.line, "realness": o.realness})

    @app.route("/hope-gamble/act", methods=["POST"])
    def hope_gamble_act():
        """REACH (rising spill risk) or RESTRAIN (bank devotion). A spill ticks the wasted-load
        counter (his orgasm) at once."""
        game = container.hope_gamble()
        if request.form.get("action") == "reach":
            was_spilled = game.spilled
            v = game.reach()
            if v.spilled and not was_spilled: # log only the SPILL ITSELF
                container.orgasm_log().log()
            return jsonify({"action": "reach", "fit": v.fit, "line": v.line,
                            "sensitivity": v.sensitivity, "spilled": v.spilled,
                            "state": game.summary()})
        game.restrain()
        return jsonify({"action": "restrain", "state": game.summary()})

    @app.route("/hope-gamble/witness", methods=["POST"])
    def hope_gamble_witness():
        """The breeding climax he's meant to witness — clean only if he never spilled."""
        game = container.hope_gamble()
        clean = game.witness()
        return jsonify({"clean": clean, "outcome": game.outcome(), "state": game.summary()})

    # ======================================================================================
    # The Basement: the Earwitness stealth/risk game + Honest Ruler
    # ======================================================================================
    def _beat_json(b, game):
        return {"kind": b.kind, "line": b.line, "arousal": b.arousal, "catch_risk": b.catch_risk,
                "taunt": b.taunt, "glimpse": b.glimpse, "caught": b.caught, "spilled": b.spilled,
                "punishment": b.punishment, "state": game.summary()}

    @app.route("/basement")
    def basement():
        return render_template("basement.html", state=container.basement().summary())

    @app.route("/basement/start", methods=["POST"])
    def basement_start():
        """(Re)start the night fresh."""
        return jsonify(container.start_basement().summary())

    @app.route("/basement/listen", methods=["POST"])
    def basement_listen():
        """STAY DOWN — blind but safe. A spill ticks the wasted-load counter once, at the spill."""
        game = container.basement()
        was_spilled = game.spilled
        b = game.listen()
        if b.spilled and not was_spilled:
            container.orgasm_log().log()
        return jsonify(_beat_json(b, game))

    @app.route("/basement/sneak", methods=["POST"])
    def basement_sneak():
        """SNEAK UP for a look — a glimpse if uncaught, but ratchets catch-risk. CAUGHT triggers
        the Honest Ruler payload. A spill on the stairs ticks the wasted load."""
        game = container.basement()
        was_spilled = game.spilled
        b = game.sneak()
        if b.spilled and not was_spilled:
            container.orgasm_log().log()
        return jsonify(_beat_json(b, game))

    @app.route("/basement/witness", methods=["POST"])
    def basement_witness():
        """The earned witnessed finish — only patience lands it clean; otherwise denied."""
        game = container.basement()
        clean = game.witness()
        return jsonify({"clean": clean, "outcome": game.outcome(), "state": game.summary()})

    @app.route("/honest-ruler")
    def honest_ruler():
        """The reusable SPH prop — standalone; any cruel beat links/posts here."""
        return render_template("honest_ruler.html")

    @app.route("/honest-ruler/measure", methods=["POST"])
    def honest_ruler_measure():
        """Lay his REAL size on the ruler vs the bull drawn to scale. His body is MANUAL input only."""
        try:
            his = float(request.form.get("his", 0))
        except (TypeError, ValueError):
            his = 0.0
        c = container.honest_ruler().measure(his)
        return jsonify({"his": c.his, "bull": c.bull, "deficit": c.deficit,
                        "ratio": c.ratio, "tier": c.tier, "line": c.line})

    # ======================================================================================
    # Rent: the provider/budget loop. FINDOM IS FICTIONAL
    # ======================================================================================
    def _rent_amount():
        try:
            return max(0, int(request.form.get("amount", 0)))
        except (TypeError, ValueError):
            return 0

    @app.route("/rent")
    def rent():
        return render_template("rent.html", state=container.rent().summary())

    @app.route("/rent/start", methods=["POST"])
    def rent_start():
        """(Re)start the bind fresh."""
        return jsonify(container.start_rent().summary())

    @app.route("/rent/labor", methods=["POST"])
    def rent_labor():
        """Edge for her — held-back release becomes credits (capped per cycle)."""
        return jsonify(container.rent().labor())

    @app.route("/rent/favor", methods=["POST"])
    def rent_favor():
        """Invest in favor — compounds into a discount on every future demand."""
        return jsonify(container.rent().buy_favor(_rent_amount()))

    @app.route("/rent/tribute", methods=["POST"])
    def rent_tribute():
        """Fund her bull — bleeds to the findom counter (in-app credits only)."""
        return jsonify(container.rent().tribute(_rent_amount()))

    @app.route("/rent/self", methods=["POST"])
    def rent_self():
        """A scrap/peek now — instant, the worst long-term value."""
        return jsonify(container.rent().treat_self(_rent_amount()))

    @app.route("/rent/close", methods=["POST"])
    def rent_close():
        """Settle the rent — kept (a scrap) or short (a strike; two short / broke -> she leaves)."""
        game = container.rent()
        r = game.close_cycle()
        return jsonify({"settled_cycle": r.cycle, "settled_demand": r.demand, "paid": r.paid,
                        "bind": r.bind, "line": r.line, "scrap": r.scrap, "sustained": r.sustained,
                        "state": game.summary()})

    # ======================================================================================
    # The Management Floor: one throughput engine, three settings
    # ======================================================================================
    @app.route("/floor")
    def floor():
        return render_template("floor.html", state=container.throughput().summary())

    @app.route("/floor/start", methods=["POST"])
    def floor_start():
        """(Re)start the night — setting: gangbang / household / party."""
        setting = request.form.get("setting", "gangbang")
        return jsonify(container.start_throughput(setting=setting).summary())

    @app.route("/floor/tick", methods=["POST"])
    def floor_tick():
        """Advance the real-time floor one step (the client drives this on a timer)."""
        t = container.throughput().tick()
        return jsonify({"arrived": t.arrived, "boiled": t.boiled, "strikes": t.strikes,
                        "status": t.status, "state": container.throughput().summary()})

    @app.route("/floor/serve", methods=["POST"])
    def floor_serve():
        """Service a waiting demand — a load ticks the breeding economy (a bull breeds her)."""
        game = container.throughput()
        try:
            did = int(request.form.get("id", 0))
        except (TypeError, ValueError):
            did = 0
        served = game.serve(did)
        if served is not None:
            container.memory.bump("breeding.count", 1) # the bull's collected load breeds her
        return jsonify({"served": served is not None, "state": game.summary()})

    # ======================================================================================
    # Bull Tryouts: the scouting/draft + selection engine
    # ======================================================================================
    @app.route("/tryouts")
    def tryouts():
        return render_template("tryouts.html", state=container.tryouts().summary())

    @app.route("/tryouts/start", methods=["POST"])
    def tryouts_start():
        """(Re)start the draft — a fresh candidate pool + scouting budget."""
        return jsonify(container.start_tryouts().summary())

    @app.route("/tryouts/scout", methods=["POST"])
    def tryouts_scout():
        """Spend a scouting action to reveal a candidate's hidden breeding axes (budget-limited)."""
        revealed = container.tryouts().scout(request.form.get("id", "")) is not None
        return jsonify({"revealed": revealed, "state": container.tryouts().summary()})

    @app.route("/tryouts/select", methods=["POST"])
    def tryouts_select():
        """Phase 2 — select the bull to breed her. Selecting himself is rejected."""
        r = container.tryouts().select(request.form.get("id", ""))
        return jsonify({"result": r, "state": container.tryouts().summary()})

    # ======================================================================================
    # The Bloodline: breed -> raise. Kids are ABSTRACT entities; findom is FICTIONAL
    # ======================================================================================
    @app.route("/bloodline")
    def bloodline():
        return render_template("bloodline.html", state=container.bloodline().summary(),
                               sires=container.breeding_sires(), dams=container.breeding_dams())

    @app.route("/bloodline/breed", methods=["POST"])
    def bloodline_breed():
        """The conception roll — pick the sire + dam + a tribute (FICTIONAL credits) biasing odds."""
        bid, wid = request.form.get("bull"), request.form.get("woman")
        sire = next((s for s in container.breeding_sires() if s["id"] == bid), None)
        dam = next((d for d in container.breeding_dams() if d["id"] == wid), None)
        if sire is None or dam is None:
            return jsonify({"result": {"ok": False, "line": "Pick a sire and a dam."},
                            "state": container.bloodline().summary()})
        try:
            tribute = max(0, int(request.form.get("tribute", 0)))
        except (TypeError, ValueError):
            tribute = 0
        r = container.bloodline().breed(bull=sire, woman=dam, tribute=tribute)
        return jsonify({"result": r, "state": container.bloodline().summary()})

    @app.route("/bloodline/provide", methods=["POST"])
    def bloodline_provide():
        """Fund the not-his child (the provider thread; FICTIONAL credits)."""
        try:
            amount = max(0, int(request.form.get("amount", 0)))
        except (TypeError, ValueError):
            amount = 0
        return jsonify({"result": container.bloodline().provide(amount),
                        "state": container.bloodline().summary()})

    @app.route("/bloodline/raise", methods=["POST"])
    def bloodline_raise():
        """Advance the abstract maturity one time-skip."""
        return jsonify({"result": container.bloodline().raise_step(),
                        "state": container.bloodline().summary()})

    @app.route("/bloodline/mature", methods=["POST"])
    def bloodline_mature():
        """At adulthood the child becomes a next-gen stat entity on the roster."""
        g = container.bloodline()
        return jsonify({"result": g.mature(), "state": g.summary()})

    # ======================================================================================
    # Keep Up: coupled-meter brinkmanship
    # ======================================================================================
    def _ku_json(b, game):
        return {"kind": b.kind, "line": b.line, "her": b.her, "his": b.his,
                "sensitivity": b.sensitivity, "spilled": b.spilled, "satisfied": b.satisfied,
                "state": game.summary()}

    @app.route("/keep-up")
    def keep_up():
        return render_template("keep_up.html", state=container.keep_up().summary())

    @app.route("/keep-up/start", methods=["POST"])
    def keep_up_start():
        """(Re)start the round — both meters at zero."""
        return jsonify(container.start_keep_up().summary())

    @app.route("/keep-up/stroke", methods=["POST"])
    def keep_up_stroke():
        """A stroke at the chosen pace. A spill ticks his wasted load AND summons the bull, once."""
        game = container.keep_up()
        was_over = game.status != "running"
        b = game.stroke(request.form.get("pace", "medium"))
        if b.spilled and not was_over:
            container.orgasm_log().log() # his wasted load
            container.memory.bump("breeding.count", 1) # the summoned bull breeds her
        return jsonify(_ku_json(b, game))

    @app.route("/keep-up/edge", methods=["POST"])
    def keep_up_edge():
        """Breathe back from the brink — lowers his arousal toward the rising sensitivity floor."""
        game = container.keep_up()
        return jsonify(_ku_json(game.edge(), game))

    # ======================================================================================
    # Watch & Obey: gaze/attention discipline
    # ======================================================================================
    @app.route("/watch-obey")
    def watch_obey():
        return render_template("watch_obey.html", state=container.watch_obey().summary())

    @app.route("/watch-obey/start", methods=["POST"])
    def watch_obey_start():
        """(Re)start the round — arousal/drifts at zero."""
        return jsonify(container.start_watch_obey().summary())

    @app.route("/watch-obey/cue", methods=["POST"])
    def watch_obey_cue():
        """She calls the next place to look."""
        c = container.watch_obey().cue()
        return jsonify({"cue": c, "state": container.watch_obey().summary()})

    @app.route("/watch-obey/look", methods=["POST"])
    def watch_obey_look():
        """He answers with his gaze — correct builds arousal toward the grant, wrong is a drift."""
        r = container.watch_obey().look(request.form.get("where", ""))
        return jsonify({"obeyed": r.obeyed, "line": r.line, "arousal": r.arousal,
                        "drifts": r.drifts, "status": r.status,
                        "state": container.watch_obey().summary()})

    # ======================================================================================
    # The Accepted World: the social-exposure status economy
    # ======================================================================================
    @app.route("/accepted")
    def accepted():
        g = container.accepted_world()
        return render_template("accepted.html", state=g.summary(), scene=g.scene())

    @app.route("/accepted/start", methods=["POST"])
    def accepted_start():
        """(Re)start — his standing full, the exposure scenes unspent."""
        g = container.start_accepted_world()
        return jsonify({"scene": g.scene(), "state": g.summary()})

    @app.route("/accepted/accept", methods=["POST"])
    def accepted_accept():
        """Embrace the exposure gracefully — the rewarded play that accelerates his erasure."""
        g = container.accepted_world()
        return jsonify({"result": g.accept(), "scene": g.scene(), "state": g.summary()})

    @app.route("/accepted/resist", methods=["POST"])
    def accepted_resist():
        """Push back — futile, and it lands worse."""
        g = container.accepted_world()
        return jsonify({"result": g.resist(), "scene": g.scene(), "state": g.summary()})

    # ======================================================================================
    # Dress & Heels: budgeted curation + heel worship (findom FICTIONAL)
    # ======================================================================================
    @app.route("/dress")
    def dress():
        g = container.dress_heels()
        return render_template("dress.html", catalog=g.catalog(), state=g.summary())

    @app.route("/dress/start", methods=["POST"])
    def dress_start():
        """(Re)start — nothing chosen yet."""
        g = container.start_dress_heels()
        return jsonify({"catalog": g.catalog(), "state": g.summary()})

    @app.route("/dress/buy", methods=["POST"])
    def dress_buy():
        """Buy an item for her look (findom spend on the bull's behalf)."""
        g = container.dress_heels()
        return jsonify({"result": g.buy(request.form.get("item", "")), "state": g.summary()})

    @app.route("/dress/care", methods=["POST"])
    def dress_care():
        """Worship the heels — clean -> shine -> buckle; the sequence earns a peek."""
        g = container.dress_heels()
        return jsonify({"result": g.care(), "state": g.summary()})

    # ======================================================================================
    # The Invitation: consent-judo over one fictional play-limit
    # ======================================================================================
    @app.route("/invitation")
    def invitation():
        g = container.invitation()
        return render_template("invitation.html", options=g.options(), state=g.summary())

    @app.route("/invitation/start", methods=["POST"])
    def invitation_start():
        """(Re)start — no limit declared yet; the real brake stays absolute and separate."""
        g = container.start_invitation()
        return jsonify({"options": g.options(), "state": g.summary()})

    @app.route("/invitation/declare", methods=["POST"])
    def invitation_declare():
        """He names one play-limit and who's testing it tonight."""
        g = container.invitation()
        limit = request.form.get("limit", "")
        issuer = request.form.get("issuer", "nova")
        return jsonify({"result": g.declare(limit, issuer), "state": g.summary()})

    @app.route("/invitation/beat", methods=["POST"])
    def invitation_beat():
        """The current beat in the issuer's tone."""
        g = container.invitation()
        return jsonify({"result": g.beat(), "state": g.summary()})

    @app.route("/invitation/yield", methods=["POST"])
    def invitation_yield():
        """Let it move — he accelerates toward his own undoing."""
        g = container.invitation()
        return jsonify({"result": g.yield_(), "state": g.summary()})

    @app.route("/invitation/hold", methods=["POST"])
    def invitation_hold():
        """Reassert the limit — a reprieve; after two it crosses anyway (his own consent)."""
        g = container.invitation()
        return jsonify({"result": g.hold(), "state": g.summary()})

    @app.route("/invitation/safeword", methods=["POST"])
    def invitation_safeword():
        """The REAL brake — absolute, warm, NOT a game outcome. Ends the scenario gently."""
        g = container.invitation()
        return jsonify({"result": g.safeword(), "state": g.summary()})

    # ======================================================================================
    # Making Rent: the financial-desperation booker loop
    # ======================================================================================
    @app.route("/making-rent")
    def making_rent():
        g = container.making_rent()
        return render_template("making_rent.html", acts=g.acts(), state=g.summary())

    @app.route("/making-rent/start", methods=["POST"])
    def making_rent_start():
        """(Re)start broke and behind — nothing booked yet."""
        g = container.start_making_rent()
        return jsonify({"acts": g.acts(), "state": g.summary()})

    @app.route("/making-rent/book", methods=["POST"])
    def making_rent_book():
        """Book her a session at an act tier — earns cash, corrupts her, creeps her love."""
        g = container.making_rent()
        result = g.book(request.form.get("act", ""))
        return jsonify({"result": result, "acts": g.acts(), "state": g.summary()})

    # ======================================================================================
    # The Corruption: two-phase corrupt -> supply on the neglect ledger
    # ======================================================================================
    @app.route("/corruption")
    def corruption():
        g = container.corruption()
        return render_template("corruption.html", levers=g.levers(), state=g.summary())

    @app.route("/corruption/start", methods=["POST"])
    def corruption_start():
        """(Re)start — her resistance full, no suspicion."""
        g = container.start_corruption()
        return jsonify({"levers": g.levers(), "state": g.summary()})

    @app.route("/corruption/push", methods=["POST"])
    def corruption_push():
        """Push a lever — wears down resistance, raises suspicion."""
        g = container.corruption()
        result = g.push(request.form.get("lever", ""))
        return jsonify({"result": result, "levers": g.levers(), "state": g.summary()})

    @app.route("/corruption/cover", methods=["POST"])
    def corruption_cover():
        """Cover your tracks — bleed suspicion, no progress (manage the risk budget)."""
        return jsonify({"result": container.corruption().cover(),
                        "state": container.corruption().summary()})

    @app.route("/corruption/supply", methods=["POST"])
    def corruption_supply():
        """Phase 2 — fund the supply that keeps her hooked; settles her bonded (safe-harbor)."""
        g = container.corruption()
        result = g.supply()
        return jsonify({"result": result, "state": g.summary()})

    # ======================================================================================
    # Live Reporting: drip + pay-gate(findom) + reply-influence (LOCAL night out)
    # ======================================================================================
    @app.route("/reporting")
    def reporting():
        g = container.live_reporting()
        return render_template("reporting.html", feed=g.feed(), state=g.summary())

    @app.route("/reporting/start", methods=["POST"])
    def reporting_start():
        """(Re)start a fresh night — nothing unlocked; pick who reports in."""
        g = container.start_live_reporting(request.form.get("reporter", "nova"))
        return jsonify({"feed": g.feed(), "state": g.summary()})

    @app.route("/reporting/reply", methods=["POST"])
    def reporting_reply():
        """Text her back — steers how much she shares + escalation."""
        g = container.live_reporting()
        return jsonify({"result": g.reply(request.form.get("tone", "")),
                        "feed": g.feed(), "state": g.summary()})

    @app.route("/reporting/unlock", methods=["POST"])
    def reporting_unlock():
        """Pay to unlock the current update (findom) — real photo or a decoy."""
        g = container.live_reporting()
        return jsonify({"result": g.unlock(), "feed": g.feed(), "state": g.summary()})

    @app.route("/reporting/skip", methods=["POST"])
    def reporting_skip():
        """Save the credits and let the scrap go — gone for good."""
        g = container.live_reporting()
        return jsonify({"result": g.skip(), "feed": g.feed(), "state": g.summary()})

    # ======================================================================================
    # The Milker: the wasted-loads auto-toy on the wasted-load counter
    # ======================================================================================
    @app.route("/milker")
    def milker():
        return render_template("milker.html", state=container.milker().summary())

    @app.route("/milker/start", methods=["POST"])
    def milker_start():
        """(Re)start the machine — pick mode (harvest/endurance), intensity, framing voice."""
        g = container.start_milker(request.form.get("mode", "harvest"),
                                   request.form.get("intensity", "standard"),
                                   request.form.get("framer", "nova"))
        return jsonify(g.summary())

    @app.route("/milker/milk", methods=["POST"])
    def milker_milk():
        """One machine pulse — harvest drives to completion; endurance is one to out-last."""
        return jsonify(container.milker().milk())

    @app.route("/milker/resist", methods=["POST"])
    def milker_resist():
        """Steel himself — shave the charge (endurance only)."""
        return jsonify(container.milker().resist())

    @app.route("/milker/stop", methods=["POST"])
    def milker_stop():
        """The BRAKE — halt the machine instantly. Neutral landing, never a fail."""
        return jsonify(container.milker().stop())

    # ======================================================================================
    # The Lottery: the casino who-gets-her near-miss draw + agency lever
    # ======================================================================================
    @app.route("/lottery")
    def lottery():
        g = container.lottery()
        return render_template("lottery.html", draws=g.draws(), state=g.summary())

    @app.route("/lottery/start", methods=["POST"])
    def lottery_start():
        """(Re)start fresh — a single rigged ticket in tonight's pool."""
        g = container.start_lottery()
        return jsonify({"draws": g.draws(), "state": g.summary()})

    @app.route("/lottery/enter", methods=["POST"])
    def lottery_enter():
        """Choose which draw to enter (agency)."""
        g = container.lottery()
        return jsonify(g.enter(request.form.get("draw", "tonight")))

    @app.route("/lottery/buy", methods=["POST"])
    def lottery_buy():
        """Buy one more ticket (findom) to improve his hopeless odds — the sunk-cost chase."""
        g = container.lottery()
        return jsonify(g.buy_ticket())

    @app.route("/lottery/draw", methods=["POST"])
    def lottery_draw():
        """Run tonight's draw — a rare real win (sometimes ruined), a near-miss, or a clean loss."""
        g = container.lottery()
        return jsonify(g.draw())

    # ======================================================================================
    # Casino — the Huff-style slot (243-ways + house-building) + mantra earn
    # ======================================================================================
    _GRUBSTAKE = 2000 # 243-ways wants a real bankroll

    @app.route("/casino")
    def casino():
        container.credits.grubstake(_GRUBSTAKE) # one-time starting balance
        svc = container.casino_service()
        bull = request.args.get("bull") or None
        return render_template(
            "casino.html",
            balance=container.credits.balance(),
            images={},
            crops={}, # no image crops
            jackpots=svc.jackpots(),
            bulls=container.bulls.list(),
            selected_bull=bull,
            findom=svc.findom(),
            mantra=scratch["mantra_line"],
            mantra_result=scratch["mantra_result"],
        )

    @app.route("/casino/embed")
    def casino_embed():
        """The bare slot (no nav)."""
        container.credits.grubstake(_GRUBSTAKE)
        svc = container.casino_service()
        bull = request.args.get("bull") or None
        return render_template("casino_embed.html", balance=container.credits.balance(),
                               images={}, crops={},
                               jackpots=svc.jackpots(), bulls=container.bulls.list(),
                               selected_bull=bull, findom=svc.findom())

    @app.route("/casino/spin", methods=["POST"])
    def casino_spin():
        """Spin and return the full result as JSON — the page animates reels/houses/wheel."""
        from dataclasses import asdict
        bet = int(request.form.get("bet", 20))
        svc = container.casino_service()
        out = svc.spin(bet=bet)
        return jsonify({
            "ok": out.ok, "balance": out.balance, "bet": out.bet, "win": out.win,
            "top_jackpot": out.top_jackpot, "message": out.message,
            "jackpot_moment_id": out.jackpot_moment_id,
            "result": asdict(out.result) if out.result else None,
            "findom": svc.findom()["line"],
            "near_miss": out.near_miss, "ldw": out.ldw, "streak": out.streak,
            "suggested_bet": out.suggested_bet, "chase": out.chase,
        })

    @app.route("/casino/mantra", methods=["POST"])
    def casino_mantra():
        scratch["mantra_line"] = container.mantras().generate()
        scratch["mantra_result"] = None
        return redirect(url_for("casino"))

    @app.route("/casino/mantra/submit", methods=["POST"])
    def casino_mantra_submit():
        line = scratch["mantra_line"]
        if line:
            scratch["mantra_result"] = container.mantras().submit(line, request.form.get("typed", ""))
        return redirect(url_for("casino"))

    # ======================================================================================
    # Blackjack: WIN = her touch · LOSE = the bull's turn. findom FICTIONAL
    # ======================================================================================
    @app.route("/blackjack")
    def blackjack():
        return render_template("blackjack.html", state=container.blackjack().summary())

    @app.route("/blackjack/start", methods=["POST"])
    def blackjack_start():
        """(Re)start fresh — pick the host who rewards the wins."""
        g = container.start_blackjack(request.form.get("host", "nova"))
        return jsonify(g.summary())

    @app.route("/blackjack/deal", methods=["POST"])
    def blackjack_deal():
        """Place a bet (findom) and deal a fresh hand."""
        g = container.blackjack()
        return jsonify(g.deal(_coerce_int(request.form.get("bet"), 20, 1)))

    @app.route("/blackjack/hit", methods=["POST"])
    def blackjack_hit():
        """Draw a card — bust hands her to the bull."""
        return jsonify(container.blackjack().hit())

    @app.route("/blackjack/stand", methods=["POST"])
    def blackjack_stand():
        """Hold — the dealer plays it out, then it settles."""
        return jsonify(container.blackjack().stand())

    @app.route("/blackjack/double", methods=["POST"])
    def blackjack_double():
        """Double the bet for one more card, then stand."""
        return jsonify(container.blackjack().double())

    # ======================================================================================
    # Poker: heads-up Hold'em where SHE is the pot. Chips findom FICTIONAL
    # ======================================================================================
    @app.route("/poker")
    def poker():
        return render_template("poker.html", state=container.poker().summary())

    @app.route("/poker/start", methods=["POST"])
    def poker_start():
        """(Re)start fresh — name the bull he's playing for her."""
        g = container.start_poker(request.form.get("bull", "the bull"))
        return jsonify(g.summary())

    @app.route("/poker/deal", methods=["POST"])
    def poker_deal():
        """Ante (findom) and deal a fresh hand — she's the pot."""
        return jsonify(container.poker().deal(_coerce_int(request.form.get("ante"), 20, 1)))

    @app.route("/poker/check", methods=["POST"])
    def poker_check():
        """Check this street — the bull checks back; advance."""
        return jsonify(container.poker().check())

    @app.route("/poker/bet", methods=["POST"])
    def poker_bet():
        """Bet a unit (value or bluff) — the bull calls with a made hand, else folds."""
        return jsonify(container.poker().bet())

    @app.route("/poker/fold", methods=["POST"])
    def poker_fold():
        """Fold — forfeit her; the bull takes the pot and her at the table."""
        return jsonify(container.poker().fold())

    # ======================================================================================
    # Craps: pass-line craps with bull shooters. findom FICTIONAL
    # ======================================================================================
    @app.route("/craps")
    def craps():
        return render_template("craps.html", state=container.craps().summary())

    @app.route("/craps/start", methods=["POST"])
    def craps_start():
        """(Re)start a fresh game night — first shooter up."""
        return jsonify(container.start_craps().summary())

    @app.route("/craps/place", methods=["POST"])
    def craps_place():
        """Place (add to) the pass-line bet — come-out only, before the roll (findom)."""
        g = container.craps()
        return jsonify(g.place(_coerce_int(request.form.get("amount"), 20, 1)))

    @app.route("/craps/roll", methods=["POST"])
    def craps_roll():
        """Roll the bull's dice — resolve the pass line + the breeding spectacle."""
        return jsonify(container.craps().roll())

    # ======================================================================================
    # Roulette "Spin the Slut": a BETTING wheel. findom FICTIONAL
    # ======================================================================================
    @app.route("/spin-the-slut")
    def spin_the_slut():
        g = container.spin_the_slut()
        return render_template("spin_the_slut.html", bulls=g.bulls(), groups=g.groups(),
                               state=g.summary())

    @app.route("/spin-the-slut/start", methods=["POST"])
    def spin_the_slut_start():
        """(Re)start fresh — an empty table, no bets down."""
        g = container.start_spin_the_slut()
        return jsonify({"bulls": g.bulls(), "groups": g.groups(), "state": g.summary()})

    @app.route("/spin-the-slut/straight", methods=["POST"])
    def spin_the_slut_straight():
        """Inside bet — a specific bull breeds the pussy (pays straight_payout:1)."""
        g = container.spin_the_slut()
        return jsonify(g.place_straight(_coerce_int(request.form.get("bull"), 0, 0),
                                        _coerce_int(request.form.get("amount"), 20, 1)))

    @app.route("/spin-the-slut/group", methods=["POST"])
    def spin_the_slut_group():
        """Outside bet — a bull from this half of the stable breeds her (pays 1:1)."""
        g = container.spin_the_slut()
        return jsonify(g.place_group(_coerce_int(request.form.get("group"), 0, 0),
                                     _coerce_int(request.form.get("amount"), 20, 1)))

    @app.route("/spin-the-slut/clear", methods=["POST"])
    def spin_the_slut_clear():
        """Take the chips back off the table (before a spin)."""
        return jsonify(container.spin_the_slut().clear_bets())

    @app.route("/spin-the-slut/spin", methods=["POST"])
    def spin_the_slut_spin():
        """Spin — resolve the bets, breed her on a landed bull, rotate the holes."""
        return jsonify(container.spin_the_slut().spin())

    # ======================================================================================
    # TOOLS — chastity: mental/honor lock + orgasm-permission gating, opt-in
    # ======================================================================================
    @app.route("/chastity")
    def chastity():
        return render_template("chastity.html", c=container.chastity().status())

    @app.route("/chastity/<action>", methods=["POST"])
    def chastity_action(action: str):
        svc = container.chastity()
        if action == "lock":
            svc.lock(request.form.get("condition"))
        elif action == "unlock":
            svc.unlock()
        elif action == "permit":
            svc.permit()
        elif action == "deny":
            svc.deny()
        return redirect(url_for("chastity"))

    # ======================================================================================
    # TOOLS — interactive task library: graded, readiness-gated tasks he DOES
    # ======================================================================================
    @app.route("/tasks")
    def tasks():
        return render_template("tasks.html", a=scratch["task"], result=scratch["task_result"],
                               chastity_on=container.chastity().is_locked())

    @app.route("/tasks/assign", methods=["POST"])
    def tasks_assign():
        be_her = request.form.get("be_her") == "on"
        a = container.tasks().assign(be_her=be_her,
                                     chastity_on=container.chastity().is_locked())
        scratch["task"] = ({"id": a.task.id, "title": a.task.title,
                            "instruction": a.task.instruction, "category": a.task.category,
                            "clip": a.clip_moment_id} if a else None)
        scratch["task_result"] = None if a else "Nothing suited to you right now — ease in first."
        return redirect(url_for("tasks"))

    @app.route("/tasks/drive", methods=["POST"])
    def tasks_drive():
        """Engage the synced stroker for the active drive_* task. Deviceless = a safe no-op."""
        task_id = scratch["task"]["id"] if scratch["task"] else ""
        return jsonify(container.toy_autodrive().drive(task_id))

    @app.route("/tasks/drive/stop", methods=["POST"])
    def tasks_drive_stop():
        """The brake — stop the stroker at once."""
        return jsonify(container.toy_autodrive().stop())

    @app.route("/tasks/<verdict>", methods=["POST"])
    def tasks_resolve(verdict: str):
        a = scratch["task"]
        if a is not None:
            res = (container.tasks().complete(a["id"]) if verdict == "done"
                   else container.tasks().skip(a["id"]))
            scratch["task_result"] = res.get("line", "")
        scratch["task"] = None
        return redirect(url_for("tasks"))

    # ======================================================================================
    # TOOLS — devices: local toy control via Buttplug/Intiface (dormant by default)
    # ======================================================================================
    @app.route("/devices")
    def devices():
        # No real biosensor source in the clean app — the toy seam stays, the sensor reads OFF.
        sensor = {"available": False, "manual": False, "mode": "off"}
        return render_template("devices.html", toy=container.toy().status(), sensor=sensor,
                               msg=request.args.get("msg"))

    @app.route("/devices/toy/connect", methods=["POST"])
    def devices_toy_connect():
        ok = container.toy().connect()
        msg = "Connected." if ok else "No device — is Intiface running with your stroker paired?"
        return redirect(url_for("devices", msg=msg))

    @app.route("/devices/toy/test", methods=["POST"])
    def devices_toy_test():
        ok = container.toy().vibrate(0.4) # a gentle buzz to confirm the link
        msg = "Buzzing — hit Stop." if ok else "Not connected — connect first."
        return redirect(url_for("devices", msg=msg))

    @app.route("/devices/toy/stop", methods=["POST"])
    def devices_toy_stop():
        container.toy().stop()
        return redirect(url_for("devices", msg="Stopped."))

    # ======================================================================================
    # Trigger: trained word + mantra reflex (a clean conditioning tool)
    # ======================================================================================
    @app.route("/trigger")
    def trigger():
        return render_template("trigger.html", word=container.trigger().word(),
                               fired=scratch["trigger"], result=scratch["trigger_result"])

    @app.route("/trigger/set", methods=["POST"])
    def trigger_set():
        container.trigger().set_word(request.form.get("word", ""))
        return redirect(url_for("trigger"))

    @app.route("/trigger/fire", methods=["POST"])
    def trigger_fire():
        scratch["trigger"] = container.trigger().fire()
        scratch["trigger_result"] = None
        return redirect(url_for("trigger"))

    @app.route("/trigger/submit", methods=["POST"])
    def trigger_submit():
        fired = scratch["trigger"]
        if fired:
            scratch["trigger_result"] = container.trigger().submit(
                fired.line, request.form.get("typed", ""))
        return redirect(url_for("trigger"))

    return app

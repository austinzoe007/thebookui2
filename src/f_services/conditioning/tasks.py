"""TaskService — the interactive task library.

The conditioning is interactive: the AI assigns TASKS he DOES (not just watches) — the proven BCTs
*behavioral rehearsal* + *graded tasks*, plus Pavlovian pairing of the act with the clips/arousal.
The catalog is GRADED (easy → hard) and **readiness-gated** against the learner's escalation level
(G8) — don't surface a task above his capacity. Some tasks are opt-in-only (be-her / chastity).
Grounded tasks would pull a clip to perform to (none in the clean repo).

Verification is **manual** for now (a done-button / honour) — camera/sensor proof is aspirational
(round-15). Consequence is context-dependent (the AI decides reward vs deny per goal); v1 logs the
completion + notes the category as landing for the learner. Opt-in; the brake ("pickles") still ends
any session. The supplement task is REFERENCED + opt-in (his autonomous choice — never coercively
hard-direct real substance use; round-5/18).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from random import Random

from src.c_data.repositories import MemoryRepository
from src.f_services.conditioning import signals
from src.f_services.conditioning.insecurity_learner import InsecurityLearner

log = logging.getLogger(__name__)

_READINESS_MARGIN = 0.3 # offer tasks up to escalation_level + this (graded unlock)


@dataclass(frozen=True, slots=True)
class Task:
    id: str
    title: str
    instruction: str
    category: str
    difficulty: float # 0..1 — gated against the learner's escalation level
    grounded: bool = False # performed to a clip (none in the clean repo)
    requires: tuple[str, ...] = () # 'be_her' / 'chastity' — only offered when opted in
    done_line: str = "" # the taunt/affirmation shown on completion


# graded easy -> hard. The harder/identity tasks unlock only as he progresses (readiness-gating).
TASKS: tuple[Task, ...] = (
    Task("mantra", "Recite your mantra", "Type your mantra back slowly, three times over.",
         "mantra", 0.10),
    Task("worship", "Worship his cock", "Eyes on his cock on screen — say out loud how much bigger he is.",
         "worship", 0.20, grounded=True),
    Task("kneel", "Kneel and hold", "On your knees, hands behind your back. Hold the posture as you watch.",
         "posture", 0.20),
    Task("pills", "Take your supplements", "Take your sperm-count pills and log it — if you want to.",
         "supplement", 0.30,
         done_line="More useless sperm. Look at you, trying to compete — her bulls breed her; "
                   "you just make more, for nothing."),
    Task("edge", "Edge on command", "Stroke to the very edge — then STOP. Hold it. Do not cum.",
         "edge", 0.35),
    Task("tribute", "Pay tribute", "Send a tribute to a bull. You'll pay — that's your place.",
         "findom", 0.45),
    Task("locked", "Stay locked today", "Stay in chastity today. No release without permission.",
         "chastity", 0.50, requires=("chastity",)),
    Task("pace", "Finish only when he does", "Stroke in time with the bull — you may only cum when he does.",
         "pace", 0.60, grounded=True),
    Task("rehearse", "Rehearse for the bulls",
         "Take a dildo and suck it in time with her, to the clips — learn to please them.",
         "rehearsal", 0.70, grounded=True, requires=("be_her",)),
    # deeper oral-service + size humiliation, extending the ladder upward. The oral/body work is
    # opt-in (be_her — he steers how far); readiness still gates each rung.
    Task("measure", "Measure up",
         "Get a ruler. Measure yourself, then look at him — say the gap out loud.",
         "sph", 0.40,
         done_line="That's the gap she feels every time. No wonder she needs him."),
    Task("oral_warm", "Practice on a toy",
         "Take a dildo in your mouth — slow. Learn the shape of what she takes.",
         "oral", 0.50, requires=("be_her",)),
    Task("deepthroat", "Take it deep",
         "Take the dildo deeper each pass, in time with the bull — train your throat.",
         "oral", 0.80, grounded=True, requires=("be_her",)),
    Task("cleanup", "Clean up after",
         "Watch him finish in her, then clean the toy with your mouth — that's your place now.",
         "cleanup", 0.85, grounded=True, requires=("be_her",),
         done_line="Good. You know what you're for now — the part no one else wants."),
    # --- EXPANDED CATALOG (2026-06-20): solo, prop-aware; from the JOI/edging/gooning/CEI/SPH/
    # feminization/chastity ecosystems. Grouped by theme; difficulty still gates each rung. ---
    # edging / denial
    Task("edge_to_the_beat", "Edge on the beat",
         "Match your strokes to the metronome — speed up as it does, edge when it peaks.",
         "edging", 0.35),
    Task("count_your_edges", "Count your edges",
         "Edge five times tonight. Say the number out loud each time you back off.",
         "edging", 0.45),
    Task("denied_again", "Denied again",
         "Stroke to the brink, then hands off for sixty seconds. No finish tonight.",
         "edging", 0.50,
         done_line="Of course you didn't get to cum. You never do."),
    Task("edge_to_his_pace", "Edge to his pace",
         "Stroke only as fast as he's pounding her — when he slows, you stop dead.",
         "edging", 0.55, grounded=True),
    Task("ruin_it", "Ruin it",
         "Take it to the edge, then squeeze and stop the instant it starts — ruin it.",
         "edging", 0.60,
         done_line="A ruined little mess. That's all you get."),
    Task("marathon_denial", "The long denial",
         "One hour. Stay hard, stay close, never cum. Restart the clock if you slip.",
         "edging", 0.75,
         done_line="An hour of wanting and still nothing. Pathetic."),
    # gooning / trance
    Task("slow_stroke_trance", "Slow-stroke trance",
         "Stroke as slowly as you can for ten minutes — long lazy pulls. Just drift.",
         "gooning", 0.30),
    Task("eyes_locked_on_him", "Eyes locked on him",
         "Pick one clip and don't look away — stroke, but your eyes stay on his cock.",
         "gooning", 0.40, grounded=True),
    Task("goon_to_his_breeding", "Goon to his breeding",
         "Loop the creampie and bate to it on repeat. Don't finish — just goon.",
         "gooning", 0.55, grounded=True),
    Task("surround_yourself", "Surround yourself",
         "Fill every screen with her and her bulls, then bate in the middle of it.",
         "gooning", 0.65, grounded=True,
         done_line="Drowning in her and her men. Where you belong."),
    Task("chant_while_you_goon", "Chant while you goon",
         "Stroke slow and say 'bigger, better, hers' out loud on every pull.",
         "gooning", 0.70),
    # worship / humiliation
    Task("thank_the_bull", "Thank the bull",
         "Out loud, thank him for taking care of her — say his name and mean it.",
         "worship", 0.25, grounded=True),
    Task("kiss_the_screen", "Kiss the screen",
         "When he finishes in her, lean in and kiss the screen. Closest you get.",
         "worship", 0.35, grounded=True,
         done_line="The glass is as close as you'll ever be."),
    Task("mark_yourself", "Mark yourself",
         "Write one word she'd call you on your thigh — skin-safe marker. Wear it.",
         "humiliation", 0.50),
    Task("narrate_your_place", "Know your place",
         "Watch a full scene and narrate out loud why he's the one she needs, not you.",
         "humiliation", 0.60, grounded=True,
         done_line="Said it yourself. He's the one. You're the audience."),
    Task("beg_for_nothing", "Beg for nothing",
         "On your knees, beg out loud to cum — then deny yourself. He said no.",
         "humiliation", 0.80,
         done_line="You begged so nicely. The answer is still no."),
    # CEI / cum-play — fake cum is the default; real is never forced
    Task("taste_test", "Taste test",
         "Put a drop of the fake cum on your finger and taste it. Get used to it.",
         "cei", 0.30),
    Task("countdown_swallow", "Countdown swallow",
         "On a five-count, load the fake cum in your mouth and swallow on zero.",
         "cei", 0.45),
    Task("eat_his_load", "Eat his load",
         "When he creampies her, that's your cue — fake cum in your mouth, swallow.",
         "cei", 0.60, grounded=True,
         done_line="You cleaned up after him. Good little cuck."),
    Task("your_own_mess", "Your own mess",
         "If you're allowed to finish, you finish into your hand and eat every drop.",
         "cei", 0.70,
         done_line="You made it, you eat it. Every time."),
    Task("breed_yourself", "Breed yourself",
         "Coat the dildo in fake cum, then clean it off slow with your mouth.",
         "cei", 0.75, requires=("be_her",),
         done_line="Tongue still sticky. That's all you're good for."),
    # SPH / size
    Task("the_pinky_test", "The pinky test",
         "Hold your pinky next to yourself and admit which she'd rather have in her.",
         "sph", 0.40),
    Task("side_by_side", "Side by side",
         "Pause on his cock, hold the ruler to the screen, read how many of you fit.",
         "sph", 0.45, grounded=True,
         done_line="Two of you and still short. Noted."),
    Task("too_small_to_count", "Too small to count",
         "Try his full-fist grip. Notice there's no room, and say why out loud.",
         "sph", 0.55,
         done_line="Couldn't even fill your own hand. He fills her."),
    # feminization / oral-service (opt-in)
    Task("say_her_name", "Say her name",
         "In the mirror, say the name she'd give you three times. Just the name.",
         "feminization", 0.30, requires=("be_her",)),
    Task("practice_your_face", "Practice your face",
         "In the mirror, hold the open-mouth look you'd give a man before he uses you.",
         "feminization", 0.45, requires=("be_her",)),
    Task("dressed_to_watch", "Dressed to watch",
         "Put on the prettiest thing you own and watch a full scene that way.",
         "feminization", 0.60, grounded=True, requires=("be_her",),
         done_line="All dressed up just to watch real men. Sweet."),
    Task("her_understudy", "Her understudy",
         "Watch her take him and shadow her with your mouth on the toy, move for move.",
         "feminization", 0.80, grounded=True, requires=("be_her",),
         done_line="Still the understudy. She gets the man, you get the rehearsal."),
    # chastity / denial-arc
    Task("lock_and_log", "Lock and log",
         "Cage up before the session and log the time. No touching it — just watch.",
         "chastity", 0.30),
    Task("caged_while_he_breeds", "Caged while he breeds",
         "Stay locked the whole scene. Feel it strain when he finishes in her.",
         "chastity", 0.50, grounded=True, requires=("chastity",),
         done_line="Straining in a cage while a real man finishes the job."),
    Task("earn_the_key", "Earn the key",
         "No unlock tonight. Finish two other tasks first — the key is earned.",
         "chastity", 0.65, requires=("chastity",)),
    Task("another_day_denied", "Another day denied",
         "Stay caged till tomorrow and write one line on why you didn't earn release.",
         "chastity", 0.75, requires=("chastity",),
         done_line="Another day, still locked, still not good enough."),
    # ritual / identity
    Task("open_the_ritual", "Open the ritual",
         "Before anything else, kneel and say one line out loud about why you're here.",
         "ritual", 0.20),
    Task("write_the_mantra", "Write the mantra",
         "Write your mantra out by hand, ten times, no shortcuts. Read the last aloud.",
         "ritual", 0.35),
    Task("tribute_the_crown", "Crown the bull",
         "Stake 50 casino credits as tribute to him before you start. The crown's his.",
         "findom", 0.40),
    Task("daily_devotion", "Daily devotion",
         "Once today, away from any session, stop and recite your mantra from memory.",
         "ritual", 0.55),
    Task("name_what_you_are", "Name what you are",
         "In the mirror, say in your own words what watching her with real men made you.",
         "identity", 0.90,
         done_line="Said it to your own face. No taking it back now."),
    # anal: GRADED, opt-in, gated HIGH — start small, work up to bigger (user direction)
    Task("plug_in", "Start small",
         "Seat your smallest plug and keep it in while you watch. Just get used to it.",
         "anal", 0.62, requires=("be_her",)),
    Task("anal_warm", "Warm up slow",
         "Work your smallest toy in slow — a few minutes, no deeper than easy.",
         "anal", 0.72, requires=("be_her",)),
    Task("anal_train", "Take more",
         "Take a bigger toy than last time, work it deeper to the clips.",
         "anal", 0.82, grounded=True, requires=("be_her",)),
    Task("anal_ride", "Ride to his pace",
         "Ride a toy in time with the bull breeding her — finish only when he does.",
         "anal", 0.92, grounded=True, requires=("be_her",),
         done_line="The closest you'll get to her place. Pathetic — and you loved it."),
    # --- TOY BATCH (2026-06-20): around his kit; NO pain-play (clamps/overstim cut). ---
    # stroker / sleeve (he has several textures)
    Task("sleeve_pick_his_pace", "Match his sleeve",
         "Use the sleeve the app names tonight — not your pick, and don't switch.",
         "obedience", 0.15),
    Task("sleeve_tight_choke", "Tightest grip",
         "Tightest sleeve, squeezed hard — that's how she grips a real cock, not your hand.",
         "sensation", 0.30),
    Task("sleeve_roughest_endure", "Roughest one only",
         "Your roughest texture tonight — no smooth one. Take what he'd give her.",
         "endurance", 0.35),
    Task("sleeve_swap_on_edge", "Swap each edge",
         "Switch to a different texture before every restart — never the same one twice.",
         "edging", 0.45),
    Task("sleeve_finish_in_her", "Finish in her",
         "At her creampie, you may finish — but only buried in the tightest sleeve.",
         "breeding", 0.55, grounded=True,
         done_line="That sleeve's the closest you'll ever get to being inside her."),
    # synced stroker (app-drivable; honor-system now, fully automatic once wired)
    Task("drive_hands_off", "Hands off the controls",
         "Let it drive you — hands on your thighs, ride exactly what it gives you.",
         "obedience", 0.25),
    Task("drive_his_pace_screen", "His pace on screen",
         "It paces you to his hips — when he speeds up in her, you speed up.",
         "pacing", 0.40, grounded=True),
    Task("drive_ride_whatever", "Ride whatever it gives",
         "Take whatever pattern it picks — tease, cruel, gentle. You don't get to know.",
         "submission", 0.45),
    Task("drive_milk_on_grant", "Milked on a grant",
         "You earned it — set it to milking and let the machine finish you. Stay still.",
         "reward", 0.50),
    Task("drive_cruel_denial", "It eases off",
         "Near the edge it crawls on purpose — sit in it, don't override, let it deny you.",
         "denial", 0.55),
    Task("drive_locked_pattern", "Locked to his rhythm",
         "It loops his rhythm the whole scene — you don't stop until she's done.",
         "endurance", 0.65, grounded=True,
         done_line="His stamina decides when you're allowed to stop, not you."),
    Task("drive_overdrive_milk", "Don't cum while it milks",
         "It's milking you and won't slow — hold out and don't finish until she does.",
         "denial", 0.75, grounded=True,
         done_line="The machine wants you to cum. He decides if you're allowed."),
    # vibrator / wand (no overstim — his limit)
    Task("wand_tip_only_tease", "Tip on the wand",
         "Just the tip, lowest setting, one minute — barely there, no finishing.",
         "tease", 0.20),
    Task("wand_dont_cum_on", "Don't cum while it hums",
         "Wand on, medium — your only job is to not cum while it runs the scene.",
         "denial", 0.45, grounded=True),
    Task("wand_edge_and_kill", "Vibe to the edge",
         "Wand to the very edge, then OFF — drop it, hands away, let the buzz fade.",
         "denial", 0.55),
    Task("wand_her_proxy", "Her wand, her pleasure",
         "Hold the wand where she would and chase HER orgasm — finish when she does.",
         "feminization", 0.60, grounded=True, requires=("be_her",),
         done_line="You don't get his pleasure — you get hers, secondhand."),
    # restraints / cuffs (quick-release only — never inescapable when solo)
    Task("cuffs_one_hand_watch", "One hand cuffed",
         "Quick-release cuff your off-hand to the chair — watch one-handed, slowed down.",
         "restraint", 0.35, grounded=True),
    Task("cuffs_hands_away_denial", "Cuffed away from yourself",
         "Both wrists cuffed (release in reach) — sit through the creampie unable to touch.",
         "denial", 0.55, grounded=True,
         done_line="Cuffed in the corner while a real man finishes inside her."),
    Task("cuffs_locked_for_scene", "Locked for the scene",
         "Cuff yourself, release within reach — don't free yourself until the scene ends.",
         "endurance", 0.65, grounded=True,
         done_line="Helpless in the cheap seats. He's the only one who gets to move in her."),
    # --- GAZE / FOCUS (2026-06-20): honor-system eye discipline (rest of theme batch cut) ---
    Task("gaze_lock_his_cock", "Don't look away",
         "Eyes on his cock the whole scene — if you drift, start the scene over.",
         "focus", 0.35, grounded=True),
    Task("gaze_only_the_cock", "Only the cock",
         "When she's sucking him, look ONLY where her mouth meets him — nowhere else.",
         "focus", 0.45, grounded=True,
         done_line="You couldn't look away even if I let you."),
    Task("gaze_forbidden_corner", "Forbidden corner",
         "Watch all of it but her face — keep your eyes off her face the entire scene.",
         "focus", 0.55, grounded=True),
    # --- SCENT / SMELL (2026-06-21): olfactory conditioning; safe scents only (no inhalants). ---
    Task("scent_pick_his", "Pick his scent",
         "Choose one cologne to be his. Spray it once and breathe it in before you start.",
         "scent", 0.20),
    Task("scent_wrapped", "Wrapped in him",
         "Spray his cologne on your pillow and watch wrapped in it — like he's in the room.",
         "scent", 0.35, grounded=True),
    Task("scent_be_her_perfume", "Wear her perfume",
         "Put on a feminine perfume before you watch — smell like the woman he'd take.",
         "scent", 0.40, grounded=True, requires=("be_her",)),
    Task("scent_sessions_only", "His scent, sessions only",
         "Wear that cologne only during sessions, never otherwise — the smell of being used.",
         "scent", 0.45),
    Task("scent_anchor_peak", "Breathe him in at the peak",
         "Hold his cologne to your face and breathe deep the moment he finishes in her.",
         "scent", 0.50, grounded=True,
         done_line="Now his smell and her breeding live in the same place in your head."),
    Task("scent_musk", "Breathe the musk",
         "Bury your face in a soft fabric and breathe — imagine the scene you just watched.",
         "scent", 0.55, grounded=True,
         done_line="Drunk on another man's musk. Look what you've become."),
    # scent batch 2 (2026-06-21): session-bound only — no general-life tasks (user limit)
    Task("split_his_hers_wrists", "His wrist, her wrist",
         "His cologne one wrist, her perfume the other — choose which you can't stop sniffing.",
         "scent", 0.20),
    Task("layer_him_over_her", "He covers her",
         "Dab her perfume first, then spray his cologne over it until you can barely smell her.",
         "scent", 0.40,
         done_line="His scent drowned hers — just like he does."),
    Task("signature_blend_his", "Build his signature",
         "Mix two scents on your skin into one 'his' blend — wear only that to your sessions.",
         "scent", 0.45),
    Task("light_the_session_candle", "Light the candle",
         "Light the same candle before you start — never for anything else.",
         "scent", 0.15),
    Task("diffuser_ambient_haze", "Scent the room",
         "Run the diffuser before you sit, so the room already smells like the session.",
         "scent", 0.25),
    Task("scent_scape_his_corner", "His corner smells",
         "Make one spot in the room always smell like him, and only kneel there to watch.",
         "scent", 0.35, grounded=True,
         done_line="You built him a shrine and knelt in it."),
    Task("reveal_scent_cock", "Cue the reveal",
         "Keep his cologne ready and breathe it in the instant his cock comes out on screen.",
         "scent", 0.40, grounded=True),
    Task("two_scents_two_beats", "Two scents, two beats",
         "Cologne when his cock appears, her perfume when he finishes in her — never mix them.",
         "scent", 0.60, grounded=True,
         done_line="Reveal smells like him. The creampie smells like surrender."),
    Task("breeding_scent_peak", "Breathe the breeding",
         "Hold the scent to your face and inhale long and slow the second he creampies her.",
         "scent", 0.65, grounded=True,
         done_line="Now that smell will always mean he bred her, not you."),
    Task("caged_and_breathing_him", "Caged, smelling him",
         "Locked and not allowed to touch — sit with his scent on your face and let it build.",
         "scent", 0.55,
         done_line="His smell, your cage, and absolutely no permission."),
    Task("first_floral_spritz", "Your first floral",
         "Put on a soft floral perfume and wear it just for yourself — feel how it makes you her.",
         "scent", 0.35, requires=("be_her",)),
    Task("floral_only_when_serving", "Floral means service",
         "The floral only goes on when you're being her mouth for him — let it pull you in.",
         "scent", 0.60, grounded=True, requires=("be_her",),
         done_line="The flowers come out, and so does the girl who services bulls."),
    Task("worship_the_musk", "Worship his musk",
         "Skip the clean cologne — find the muskiest 'his' smell and breathe it like a privilege.",
         "scent", 0.55,
         done_line="Real men sweat. You get to be grateful for it."),
    Task("scent_triggered_drop", "Three breaths down",
         "Close your eyes, take three slow breaths of his scent, sink deeper with each one.",
         "scent", 0.45),
    Task("scent_bound_mantra", "Smell it, say it",
         "Whisper your line every time you breathe him in, until the smell says it for you.",
         "scent", 0.50,
         done_line="Now you can't smell him without the words running on their own."),
    # heel worship — the shared fetish object; Wave-0 catalog seed.
    # Solo, in-session, no opt-in gate so it seeds the per-woman heel flavor once readiness allows.
    Task("heel_worship", "Worship her heels",
         "Eyes on her heels on screen — trace every inch out loud, thank them for the privilege.",
         "heels", 0.35,
         done_line="Kneeling for a pair of shoes. That's about your level."),
)


@dataclass(frozen=True, slots=True)
class Assignment:
    task: Task
    clip_moment_id: int | None = None # a clip to perform to (grounded tasks; none here)


class TaskService:
    def __init__(
        self,
        memory: MemoryRepository,
        learner: InsecurityLearner,
        *,
        retrieval=None, # severed: no clip grounding here
        rng: Random | None = None,
    ) -> None:
        self._memory = memory
        self._retrieval = retrieval
        self._learner = learner
        self._rng = rng or Random()

    def available(self, *, be_her: bool = False, chastity_on: bool = False) -> list[Task]:
        """Tasks suited to his current readiness (escalation level + margin) and opt-ins."""
        ceiling = self._learner.escalation_level() + _READINESS_MARGIN
        out = []
        for t in TASKS:
            if t.difficulty > ceiling: # readiness-gated — don't push past capacity
                continue
            if "be_her" in t.requires and not be_her:
                continue
            if "chastity" in t.requires and not chastity_on:
                continue
            out.append(t)
        return out

    def assign(self, *, be_her: bool = False, chastity_on: bool = False) -> Assignment | None:
        avail = self.available(be_her=be_her, chastity_on=chastity_on)
        if not avail:
            return None
        task = self._rng.choice(avail)
        clip = self._ground(task)
        self._memory.bump(signals.TASKS_ASSIGNED)
        self._memory.upsert("tasks.current", task.id, weight=0.0)
        log.info("task assigned: %s (grounded=%s, clip=%s)", task.id, task.grounded, clip)
        return Assignment(task=task, clip_moment_id=clip)

    def _ground(self, task: Task) -> int | None:
        if not task.grounded or self._retrieval is None:
            return None
        hits = (self._retrieval.find(tags=[("subject", "bull")], limit=1, level="peak")
                or self._retrieval.find(tags=[("subject", "bull")], limit=1))
        return hits[0][0].id if hits else None

    def complete(self, task_id: str) -> dict:
        """Manual done-button (honour). Logs the completion + notes the category as landing; returns
        a reward verdict (the live loop delivers the actual PEAK reward)."""
        task = self._by_id(task_id)
        if task is None:
            return {"ok": False, "reward": False, "line": ""}
        self._memory.bump(signals.TASKS_DONE)
        self._learner.note("task", task.category)
        log.info("task done: %s", task_id)
        return {"ok": True, "reward": True, "line": task.done_line or "Good. You did as you were told."}

    def skip(self, task_id: str) -> dict:
        self._memory.bump(signals.TASKS_SKIPPED)
        log.info("task skipped: %s", task_id)
        return {"ok": True, "reward": False, "line": "Skipped — noted."}

    @staticmethod
    def _by_id(task_id: str) -> Task | None:
        return next((t for t in TASKS if t.id == task_id), None)

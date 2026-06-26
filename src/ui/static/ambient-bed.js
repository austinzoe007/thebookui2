/* StudBed — the LAYERED LIVE ambient engine.
 *
 * One continuous, multi-layered adaptive mix — NOT a clip picked per tier. Best-practice game-audio
 * VERTICAL LAYERING: N layers run simultaneously + continuously, and their GAINS ride his live
 * arousal (more layers stack as he heats up) — never a clip-swap, never a fade-in. Each layer is a
 * GRANULAR cloud (Tone.GrainPlayer over a bed buffer) so it's a seam-free, endless texture. The whole
 * bus DUCKS under the guide voice (sidechain-style, keyed off the voice element's play/stop). Browser
 * Web Audio, ZERO GPU. Sources today = pre-baked beds + clips-derived DIEGETIC stems (moans/slaps,
 * HTDemucs-separated; Phase 2). Live-gen layers + the learner-picked PALETTE (Phase 3) plug in later.
 *
 * Public API (global `StudBed`): start() / setArousal(a) / stop() / active().
 * Never throws — any audio failure leaves the session untouched (the mix is decorative).
 */
window.StudBed = (function () {
  // each LAYER = a role + its source bed (served by /live/music/play) + grain size + the AROUSAL
  // window its gain fades in over. drone is the always-on floor; tension/rhythmic/peak STACK in as
  // arousal climbs (vertical layering). Beds are placeholders until the learner picks the palette.
  // music beds form the FOUNDATION (drone/tension); the clips DIEGETIC sounds own the climb —
  // moans + dirty-talk fade in mid, the pounding (her getting railed) is the rhythmic core, slaps accent.
  // dirty-talk (from the transcripts) is granulated into a murmur so it never competes with the voice.
  const LAYERS = [
    {role: 'drone',     bed: 'bed-warm-dream',     grain: 0.28, from: 0.0,  to: 0.0,  max: 0.72},
    {role: 'tension',   bed: 'bed-sinister-swell', grain: 0.22, from: 0.18, to: 0.55, max: 0.60},
    {role: 'moans',     bed: 'diegetic-moans',     grain: 0.14, from: 0.35, to: 0.70, max: 0.58},
    {role: 'dirtytalk', bed: 'diegetic-dirtytalk', grain: 0.18, from: 0.40, to: 0.80, max: 0.50},
    {role: 'pounding',  bed: 'diegetic-pounding',  grain: 0.12, from: 0.50, to: 0.90, max: 0.68},
    {role: 'slaps',     bed: 'diegetic-slaps',     grain: 0.10, from: 0.70, to: 1.0,  max: 0.45},
  ];
  const BASE_LEVEL = 0.55;   // overall background level (sits UNDER the voice)
  const DUCK = 0.4;          // multiply the bus by this while the voice speaks (sidechain duck)
  const RAMP = 1.2;          // arousal gain-ramp seconds (smooth, click-free)
  const REVERB_WET = 0.28;   // shared-space reverb — soundscape cohesion: glues the layers into ONE bed

  // bed buffers come from the catalog route; diegetic-* stems from their own (uncatalogued) route
  const url = (id) => (id.indexOf('diegetic-') === 0 ? '/live/diegetic?id=' : '/live/music/play?id=')
    + encodeURIComponent(id);
  const clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);

  // vertical layering: this layer's target gain for arousal a (drone = always on; others fade in)
  function layerGain(L, a) {
    if (L.to <= L.from) return L.max;
    return L.max * clamp01((a - L.from) / (L.to - L.from));
  }

  let arousal = 0.0;
  let started = false;
  let master = null;          // the mix bus (Tone.Gain), ducked under the voice -> shared reverb -> out
  let reverb = null;          // one shared reverb space — every layer sits in it (cohesion)
  let layers = [];            // [{L, player, gain}]
  let voice = null;

  function applyArousal() {
    for (const ly of layers) ly.gain.gain.rampTo(layerGain(ly.L, arousal), RAMP);
  }
  function duck(speaking) {    // sidechain-style: dip the bus fast when the voice starts, ease back slow
    if (master) master.gain.rampTo(BASE_LEVEL * (speaking ? DUCK : 1.0), speaking ? 0.15 : 0.8);
  }

  return {
    // the toggle's change IS the user gesture that unlocks Web-Audio. Builds the graph, loads every
    // bed buffer, then rolls ALL layers at once (continuous), and hooks the voice-duck.
    start: async function () {
      try {
        if (started || typeof Tone === 'undefined') return;
        await Tone.start();
        reverb = new Tone.Freeverb({roomSize: 0.85, dampening: 2600});
        reverb.wet.value = REVERB_WET;          // shared space — the layers cohere into one bed
        reverb.toDestination();
        master = new Tone.Gain(BASE_LEVEL).connect(reverb);
        layers = LAYERS.map((L) => {
          const gain = new Tone.Gain(layerGain(L, arousal)).connect(master);
          const player = new Tone.GrainPlayer({
            url: url(L.bed), loop: true, grainSize: L.grain, overlap: L.grain * 0.5,
          });
          player.connect(gain);
          return {L, player, gain};
        });
        await Tone.loaded();                  // all bed buffers in, then start every layer together
        layers.forEach((ly) => { try { ly.player.start(); } catch (e) { /* skip a bad layer */ } });
        started = true;
        voice = document.getElementById('guide-voice');   // duck under the spoken line
        if (voice) {
          voice.addEventListener('play', () => duck(true));
          voice.addEventListener('ended', () => duck(false));
          voice.addEventListener('pause', () => duck(false));
        }
      } catch (e) { /* audio failure must never disturb the session */ }
    },

    setArousal: function (a) {
      arousal = clamp01(typeof a === 'number' ? a : 0);
      applyArousal();
    },

    stop: function () {
      try {
        layers.forEach((ly) => {
          try { ly.player.stop(); ly.player.dispose(); ly.gain.dispose(); } catch (e) { /* gone */ }
        });
        if (master) master.dispose();
        if (reverb) reverb.dispose();
      } catch (e) { /* never let teardown throw */ }
      layers = [];
      master = null;
      reverb = null;
      started = false;
    },

    active: function () { return started; },
  };
})();

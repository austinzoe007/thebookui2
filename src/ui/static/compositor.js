/* compositor.js — the amplification compositor's CLIENT renderer.
 *
 * A PixiJS GPU overlay composited ON TOP of the live stage. It reads the layer-state payload
 * and renders the GPU layers — image / grid /
 * flood — as additive sprites: the sub-second bursts the legacy DOM stage can't do smoothly. Clip /
 * text / blur layers stay with the existing DOM stage for now.
 *
 * polish: a flood loads a decode-ahead POOL of textures and CUTS its grid cells to random pool
 * textures every rate_ms (the sub-second flood, not a static grid); a sensory-INTENSITY dial
 * scales the cut rate (localStorage). Authoritative-STATE: render(layers) reconciles to the payload;
 * a missed beat just leaves the last stack up. testFlood() proves the pipeline with no server content.
 */
window.StudComp = (function () {
  "use strict";
  const GPU_KINDS = new Set(["grid", "image"]);   // what the GPU overlay renders; rest -> DOM stage
  let app = null, host = null, booting = null;
  let intensity = 1;                              // sensory dial: scales the cut rate (0.2..2)
  const live = new Map();                         // layer id -> { node, sprites, pool, rate, lastCut, expiresAt }

  function _loadIntensity() {
    try { const v = parseFloat(localStorage.getItem("studcomp.intensity")); if (v) intensity = v; }
    catch (e) { /* no storage */ }
  }
  function setIntensity(v) {
    intensity = Math.max(0.2, Math.min(2, parseFloat(v) || 1));
    try { localStorage.setItem("studcomp.intensity", intensity); } catch (e) { /* ignore */ }
  }

  async function boot(hostEl) {
    if (app || !hostEl) return app;
    if (typeof PIXI === "undefined") { console.warn; return null; }
    if (booting) return booting;
    host = hostEl;
    _loadIntensity();
    booting = (async () => {
      const a = new PIXI.Application();
      await a.init({ resizeTo: hostEl, backgroundAlpha: 0, antialias: true });
      a.canvas.style.cssText =
        "position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:6";
      hostEl.appendChild(a.canvas);
      a.ticker.add(tick);
      app = a;
      return a;
    })();
    return booting;
  }

  // one ticker drives both lifetime expiry (reap) and the flood cut (sub-second swap).
  function tick() {
    const now = performance.now();
    for (const [id, e] of live) {
      if (e.expiresAt && now >= e.expiresAt) { remove(id); continue; }
      if (e.pool && e.pool.length && e.sprites && now - e.lastCut >= e.rate / intensity) {
        e.lastCut = now;
        cut(e);
      }
    }
  }

  function cut(e) {
    for (const s of e.sprites) s.texture = e.pool[(Math.random() * e.pool.length) | 0];
  }

  function remove(id) {
    const e = live.get(id);
    if (!e) return;
    live.delete(id);
    if (e.node && e.node.parent) e.node.parent.removeChild(e.node);
    if (e.node && e.node.destroy) e.node.destroy({ children: true });
  }

  function _urls(content) {
    return Array.isArray(content) ? content : (content ? [content] : []);
  }

  // render one GPU layer (image/grid/flood): a grid of cells + a decode-ahead pool the ticker cuts.
  async function renderGpuLayer(layer) {
    if (!app) return;
    const urls = _urls(layer.content);
    if (!urls.length) return;
    remove(layer.id);
    const cont = new PIXI.Container();
    cont.alpha = layer.opacity != null ? layer.opacity : 1;
    app.stage.addChild(cont);
    const blend = layer.blend === "additive" ? "add" : (layer.blend || "normal");
    const meta = layer.meta || {};
    const density = Math.max(1, meta.density || urls.length);
    const e = { node: cont, sprites: [], pool: [], density, rate: meta.rate_ms || 350,
                lastCut: performance.now(),
                expiresAt: layer.lifetime_ms ? performance.now() + layer.lifetime_ms : 0 };
    live.set(layer.id, e);
    const W = app.screen.width, H = app.screen.height;
    const cols = Math.max(1, Math.ceil(Math.sqrt(density))), rows = Math.max(1, Math.ceil(density / cols));
    const cw = W / cols, ch = H / rows;
    for (let i = 0; i < density; i++) {
      const s = new PIXI.Sprite();
      s.blendMode = blend; s.width = cw; s.height = ch;
      s.x = (i % cols) * cw; s.y = Math.floor(i / cols) * ch;
      cont.addChild(s); e.sprites.push(s);
    }
    for (const item of urls) {                     // decode-ahead the whole pool, assign as they land
      const url = (typeof item === "number") ? ("/moment/" + item + "/keyframe") : item;
      try {
        const tex = await PIXI.Assets.load(url);
        if (!live.has(layer.id)) return;           // removed while loading
        e.pool.push(tex);
        if (e.pool.length === 1) cut(e);           // show something as soon as the first arrives
      } catch (err) { /* skip a bad asset */ }
    }
  }

  // reconcile the GPU overlay to the payload's layer stack (only the GPU kinds; DOM handles the rest).
  function render(layers) {
    if (!app || !Array.isArray(layers)) return;
    const seen = new Set();
    for (const ly of layers) {
      if (!GPU_KINDS.has(ly.kind)) continue;
      seen.add(ly.id);
      const cur = live.get(ly.id);
      const dens = (ly.meta && ly.meta.density) || _urls(ly.content).length;
      if (!cur || cur.density !== dens) renderGpuLayer(ly);   // (re)build on first show / escalation step
    }
    for (const id of [...live.keys()]) if (!seen.has(id) && id !== "flood-test") remove(id);
  }

  // DEV: prove the GPU pipeline (additive + lifetime) WITHOUT server content (Graphics, no load).
  function testFlood() {
    if (!app) { console.warn; return; }
    remove("flood-test");
    const cont = new PIXI.Container();
    app.stage.addChild(cont);
    live.set("flood-test", { node: cont, expiresAt: performance.now() + 2500 });
    const W = app.screen.width, H = app.screen.height;
    const cols = 4, rows = 3, cw = W / cols, ch = H / rows;
    const palette = [0xff2266, 0x22ccff, 0xffee33];
    for (let i = 0; i < cols * rows; i++) {
      const g = new PIXI.Graphics();
      g.rect(0, 0, cw, ch).fill({ color: palette[i % 3], alpha: 0.5 });
      g.blendMode = "add";
      g.x = (i % cols) * cw; g.y = Math.floor(i / cols) * ch;
      cont.addChild(g);
    }
  }

  return { boot, render, testFlood, setIntensity };
})();

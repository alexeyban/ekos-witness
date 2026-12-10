// Screen-recording scenes: screenshots under a moving camera, overlays that follow the camera (ov)
// and stickers in screen space (hud). Q = the "Ask your data" question box on Superset's page.
window.Scr = (function () {
  const st = E.$("#stage");
  const cam = E.el("div", "", null, st); cam.id = "cam";
  const shotsLayer = E.el("div", "", null, cam);
  const ov = E.el("div", "", null, cam); ov.id = "ov";
  const hud = E.el("div", "", null, st); hud.id = "hud";
  const Q = [300, 272, 1600, 306];          // question text area in the input
  function typeQuestion(text, tClick, tType, cps = 30) {
    E.cursor(hud, [{ t: tClick - 1.2, x: 1150, y: 700 }, { t: tClick, x: 0, y: 0, click: true, d: 1.0, ...pos(tClick) }, { t: tType + text.length / cps + 1.2, x: 0, y: 0, hide: tType + text.length / cps + 1.3, ...pos(tClick) }]);
    const box = E.el("div", "typer", "", ov);
    Object.assign(box.style, { left: Q[0] + "px", top: Q[1] + "px", width: Q[2] - Q[0] + "px", height: Q[3] - Q[1] + "px", paddingLeft: "6px", paddingTop: "4px" });
    E.typeText(box, text, tType, cps);
    E.add(t => { box.style.visibility = t < tType + text.length / cps + 2.5 ? "visible" : "hidden"; });
    const kEnd = tType + text.length / cps + .25;
    return kEnd;
  }
  let camKeys = [];
  function pos(t) { const r = camAt(t); const p = E.toScreen([Q[0] + 60, Q[1] + 10, Q[0] + 60, Q[1] + 10], r); return { x: p[0], y: p[1] }; }
  function camAt(t) { let r = null; for (const k of camKeys) if (k.t <= t) r = k.r; return r; }
  function camera(keys) { camKeys = keys; E.camera(cam, keys); }
  // sticker next to a layer rect, in screen space, using the camera framing active at tIn
  function note(r, html, tIn, tOut, o = {}) {
    const s = E.toScreen(r, camAt(tIn + .01) ?? null);
    const side = o.side || "below", gap = o.gap ?? 26;
    let x = s[0] + (o.dx || 0), y = s[3] + gap + (o.dy || 0), anchor;
    if (side === "above") { y = s[1] - gap + (o.dy || 0); anchor = "above"; }
    if (side === "right") { x = s[2] + gap + (o.dx || 0); y = (s[1] + s[3]) / 2 + (o.dy || 0); anchor = "right"; }
    if (side === "left") { x = s[0] - gap + (o.dx || 0); y = (s[1] + s[3]) / 2 + (o.dy || 0); anchor = "left"; }
    const k = E.sticker(hud, html, x, y, tIn, tOut, { ...o, anchor: null });
    if (anchor === "above") k.style.translate = "0 -100%";
    if (anchor === "right") k.style.translate = "0 -50%";
    if (anchor === "left") k.style.translate = "-100% -50%";
    return k;
  }
  return { st, cam, shotsLayer, ov, hud, Q, typeQuestion, camera, camAt, note,
    shots: list => E.shots(shotsLayer, list),
    spot: (r, a, b, o) => E.spotlight(ov, r, a, b, o), ring: (r, a, b, c) => E.ring(ov, r, a, b, c) };
})();

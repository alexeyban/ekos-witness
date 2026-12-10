// Deterministic animation engine: every frame is render(t), a pure function of scene time t (s).
// Scene time 0 = segment start; narration starts at SCENE.head. Cues come from Whisper word times.
(function () {
  const S = window.SCENE || { words: [], head: 0.6, total: 30, narration: "" };
  // Whisper's spellings of cue words → the word as written; from the brand layers (aliases.json), injected by render.py
  const ALIAS = (window.BRAND && window.BRAND.aliases) || { sequel: "sql", sequels: "sql" };
  const norm = w => { const x = w.toLowerCase().replace(/[^a-z0-9]/g, ""); return ALIAS[x] || x; };
  const words = (S.words || []).map(w => ({ w: norm(w.word), t: w.start + S.head, e: w.end + S.head })).filter(w => w.w);
  const missing = [];
  function cue(phrase, o = {}) {
    const p = phrase.split(/[\s-]+/).map(norm).filter(Boolean);
    const after = o.after || 0;
    for (let i = 0; i < words.length; i++) {
      if (words[i].t < after) continue;
      let ok = true;
      for (let j = 0; j < p.length; j++) {
        const w = words[i + j];
        if (!w || !(w.w === p[j] || (p[j].length > 3 && w.w.startsWith(p[j])) || (w.w.length > 3 && p[j].startsWith(w.w)))) { ok = false; break; }
      }
      if (ok) return (o.end ? words[i + p.length - 1].e : words[i].t) + (o.d || 0);
    }
    const txt = (S.narration || "").toLowerCase();
    const idx = txt.indexOf(phrase.toLowerCase());
    const speech = S.total - S.head - 0.9;
    const est = idx >= 0 ? S.head + speech * idx / txt.length : (o.fallback ?? after);
    missing.push(phrase + (idx >= 0 ? " (estimated)" : " (NOT FOUND)"));
    return est + (o.d || 0);
  }
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const ease = {
    lin: x => x,
    out: x => 1 - Math.pow(1 - x, 3),
    inOut: x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2,
    back: x => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
    elastic: x => x === 0 ? 0 : x === 1 ? 1 : Math.pow(2, -10 * x) * Math.sin((x * 10 - .75) * (2 * Math.PI) / 3) + 1,
  };
  const prog = (t, t0, d = .5, e = ease.out) => e(clamp((t - t0) / d));
  const lerp = (a, b, p) => a + (b - a) * p;
  const tracks = [];
  const add = f => (tracks.push(f), f);
  const $ = (s, r = document) => r.querySelector(s);
  function el(tag, cls, html, parent) {
    const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html;
    (parent || document.body).appendChild(e); return e;
  }
  function show(e, tIn, tOut = 1e9, o = {}) {
    const kind = o.kind || "pop", d = o.d || .55, rot = o.rot || 0, base = e.style.transform || "";
    const wob = o.wobble ?? 0;
    add(t => {
      let a = prog(t, tIn, d, ease.out), out = 1 - prog(t, tOut, .35, ease.inOut);
      let tr = "";
      const pb = prog(t, tIn, d, ease.back);
      if (kind === "pop") tr = `scale(${lerp(.3, 1, pb)})`;
      if (kind === "zoom") tr = `scale(${lerp(1.6, 1, a)})`;
      if (kind === "up") tr = `translateY(${lerp(60, 0, pb)}px)`;
      if (kind === "down") tr = `translateY(${lerp(-60, 0, pb)}px)`;
      if (kind === "left") tr = `translateX(${lerp(-120, 0, pb)}px)`;
      if (kind === "right") tr = `translateX(${lerp(120, 0, pb)}px)`;
      const w = wob ? Math.sin((t - tIn) * 2.4) * wob : 0;
      e.style.opacity = Math.min(a, out);
      e.style.transform = `${base} ${tr} rotate(${rot + w}deg)`;
      e.style.visibility = (t < tIn || out <= 0) ? "hidden" : "visible";
    });
    return e;
  }
  function typeText(e, text, t0, cps = 22, caret = true) {
    add(t => {
      const n = Math.floor(clamp((t - t0) * cps, 0, text.length));
      const blink = caret && (n < text.length || Math.floor(t * 2) % 2 === 0) && t >= t0 - .6;
      e.innerHTML = text.slice(0, n).replace(/&/g, "&amp;").replace(/</g, "&lt;") + (blink ? '<span class="caret">|</span>' : "");
    });
  }
  function count(e, to, t0, d = 1.6, fmt = v => Math.round(v).toLocaleString("en-US"), from = 0) {
    add(t => { e.textContent = fmt(lerp(from, to, prog(t, t0, d, ease.out))); });
  }
  function draw(path, t0, d = .8) {
    const L = path.getTotalLength(); path.style.strokeDasharray = L;
    add(t => { path.style.strokeDashoffset = L * (1 - prog(t, t0, d, ease.inOut)); });
  }
  function view(r, W = 1920, H = 1080) {
      if (!r) return { s: 1, x: 0, y: 0 };
      const [x1, y1, x2, y2] = r, w = x2 - x1, h = y2 - y1;
      const s = Math.max(1, Math.min(W / w, H / h, 2.6));
      const cx = (x1 + x2) / 2, cy = (y1 + y2) / 2;
      let x = W / 2 - cx * s, y = H / 2 - cy * s;
      x = Math.min(0, Math.max(W - W * s, x)); y = Math.min(0, Math.max(H - H * s, y));
      return { s, x, y };
  }
  // where layer rect r lands on screen when the camera frames cam
  const toScreen = (r, cam) => { const v = view(cam); return [r[0] * v.s + v.x, r[1] * v.s + v.y, r[2] * v.s + v.x, r[3] * v.s + v.y]; };
  function camera(layer, keys, W = 1920, H = 1080) {
    const view_unused = r => {
      if (!r) return { s: 1, x: 0, y: 0 };
      const [x1, y1, x2, y2] = r, w = x2 - x1, h = y2 - y1;
      const s = Math.max(1, Math.min(W / w, H / h, 2.6));
      const cx = (x1 + x2) / 2, cy = (y1 + y2) / 2;
      let x = W / 2 - cx * s, y = H / 2 - cy * s;
      x = Math.min(0, Math.max(W - W * s, x)); y = Math.min(0, Math.max(H - H * s, y));
      return { s, x, y };
    };
    const vs = keys.map(k => ({ ...k, v: view(k.r) }));
    add(t => {
      let cur = vs[0].v;
      for (let i = 1; i < vs.length; i++) {
        const p = prog(t, vs[i].t, vs[i].d || 1.1, ease.inOut);
        if (p <= 0) break;
        const a = cur, b = vs[i].v;
        const s = Math.exp(lerp(Math.log(a.s), Math.log(b.s), p));
        cur = { s, x: lerp(a.x, b.x, p), y: lerp(a.y, b.y, p) };
      }
      layer.style.transform = `translate(${cur.x}px,${cur.y}px) scale(${cur.s})`;
    });
  }
  function spotlight(parent, r, tIn, tOut, o = {}) {
    const s = el("div", "spot", null, parent);
    const pad = o.pad ?? 14;
    Object.assign(s.style, { left: r[0] - pad + "px", top: r[1] - pad + "px", width: r[2] - r[0] + 2 * pad + "px", height: r[3] - r[1] + 2 * pad + "px" });
    if (o.color) s.style.borderColor = o.color;
    add(t => {
      const a = prog(t, tIn, .5) * (1 - prog(t, tOut, .4));
      s.style.opacity = a;
      s.style.boxShadow = `0 0 0 4000px rgba(10,16,40,${(o.dim ?? .55) * a}), 0 0 ${30 + 10 * Math.sin(t * 4)}px 6px ${o.color || "#ffd166"}`;
      s.style.visibility = a <= 0 ? "hidden" : "visible";
    });
    return s;
  }
  function ring(parent, r, tIn, tOut, color = "#ff6b6b") {
    const s = el("div", "ring", null, parent);
    const pad = 10;
    Object.assign(s.style, { left: r[0] - pad + "px", top: r[1] - pad + "px", width: r[2] - r[0] + 2 * pad + "px", height: r[3] - r[1] + 2 * pad + "px", borderColor: color });
    show(s, tIn, tOut, { kind: "zoom", d: .45 });
    return s;
  }
  function cursor(parent, pts) {
    const c = el("div", "cursor", `<svg width="44" height="54" viewBox="0 0 22 27"><path d="M2 2 L2 22 L7.5 17 L11 25 L14.5 23.5 L11 15.8 L18.5 15.8 Z" fill="#fff" stroke="#1b2450" stroke-width="1.6" stroke-linejoin="round"/></svg>`, parent);
    const rip = el("div", "ripple", null, parent);
    add(t => {
      let x = pts[0].x, y = pts[0].y, vis = t >= pts[0].t - .3 && t < (pts.at(-1).hide ?? 1e9);
      for (let i = 1; i < pts.length; i++) {
        const p = prog(t, pts[i].t - (pts[i].d || .9), pts[i].d || .9, ease.inOut);
        x = lerp(x, pts[i].x, p); y = lerp(y, pts[i].y, p);
      }
      c.style.transform = `translate(${x}px,${y}px)`; c.style.opacity = vis ? 1 : 0;
      rip.style.opacity = 0;
      for (const p of pts) if (p.click && t >= p.t && t < p.t + .6) {
        const q = (t - p.t) / .6;
        Object.assign(rip.style, { left: p.x - 40 + "px", top: p.y - 40 + "px", opacity: 1 - q, transform: `scale(${.2 + q})` });
        c.style.transform += ` scale(${1 - .15 * Math.sin(q * Math.PI)})`;
      }
    });
    return c;
  }
  function confetti(parent, x, y, t0, n = 70) {
    const cols = ["#ffd166", "#5ee6c0", "#ff6b6b", "#6ab7ff", "#b49bff", "#ffffff"];
    let seed = Math.floor(x * 7 + y * 13 + t0 * 101) % 2147483646 + 1;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const ps = [];
    for (let i = 0; i < n; i++) {
      const p = el("div", "conf", null, parent);
      p.style.background = cols[i % cols.length];
      const a = rnd() * Math.PI * 2, v = 380 + rnd() * 700;
      ps.push({ p, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 500, r: rnd() * 720, w: 8 + rnd() * 10 });
    }
    add(t => {
      const dt = t - t0;
      for (const q of ps) {
        if (dt < 0 || dt > 2.6) { q.p.style.opacity = 0; continue; }
        const px = x + q.vx * dt * .8, py = y + q.vy * dt + 900 * dt * dt;
        Object.assign(q.p.style, { opacity: 1 - dt / 2.6, width: q.w + "px", height: q.w * .5 + "px",
          transform: `translate(${px}px,${py}px) rotate(${q.r * dt}deg)` });
      }
    });
  }
  function shots(parent, list, d = .6) {
    const imgs = list.map(s => { const i = el("img", "shot", null, parent); i.src = s.src; return i; });
    add(t => {
      imgs.forEach((im, i) => {
        const a = i === 0 ? 1 : prog(t, list[i].t, d, ease.inOut);
        const next = list[i + 1] ? prog(t, list[i + 1].t + d, .01) : 0;
        im.style.opacity = a; im.style.visibility = (a <= 0 || next >= 1) ? "hidden" : "visible";
      });
    });
    return imgs;
  }
  function sticker(parent, html, x, y, tIn, tOut, o = {}) {
    const s = el("div", "sticker " + (o.cls || ""), html, parent);
    Object.assign(s.style, { left: x + "px", top: y + "px" });
    if (o.size) s.style.fontSize = o.size + "px";
    if (o.anchor === "center") s.style.translate = "-50% -50%";
    if (o.anchor === "right") s.style.translate = "-100% 0";
    if (o.anchor === "bottom") s.style.translate = "-50% -100%";
    show(s, tIn, tOut, { kind: o.kind || "pop", rot: o.rot ?? -2, wobble: o.wobble ?? .8, d: o.d });
    return s;
  }
  window.E = { S, cue, view, toScreen, clamp, ease, prog, lerp, add, el, $, show, typeText, count, draw, camera, spotlight, ring, cursor, confetti, shots, sticker, missing,
    render(t) { for (const f of tracks) f(t); } };
  window.render = t => E.render(t);
})();

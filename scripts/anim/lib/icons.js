// Simple, friendly SVG icons (own drawings). I.name(size) → svg string.
window.I = {
  // Mascot: a rounded block with eyes and the brand's label; .eye elements blink via E.add.
  // Colour and label come from brand.json "mascot" (window.BRAND.mascot, injected by render.py).
  mascot: (s = 200, mood = "happy", label) => {
    const m = (window.BRAND && window.BRAND.mascot) || {}, c = m.color || "#5ee6c0", cl = m.color_light || "#7ff0d2";
    const txt = label ?? m.label ?? "";
    return `<svg class="mascot" width="${s}" height="${s}" viewBox="0 0 200 200">
    <ellipse cx="100" cy="186" rx="62" ry="9" fill="rgba(0,0,0,.25)"/>
    <rect x="22" y="26" width="156" height="148" rx="44" fill="${c}" stroke="#fff" stroke-width="7"/>
    <rect x="22" y="26" width="156" height="58" rx="30" fill="${cl}" opacity=".55"/>
    <g class="eyes"><ellipse class="eye" cx="72" cy="92" rx="13" ry="16" fill="#1b2450"/><ellipse class="eye" cx="128" cy="92" rx="13" ry="16" fill="#1b2450"/>
    <circle cx="76" cy="86" r="4.5" fill="#fff"/><circle cx="132" cy="86" r="4.5" fill="#fff"/></g>
    ${mood === "stern" ? `<path d="M74 136 Q100 126 126 136" stroke="#1b2450" stroke-width="8" fill="none" stroke-linecap="round"/><path d="M56 68 L86 76 M144 68 L114 76" stroke="#1b2450" stroke-width="7" stroke-linecap="round"/>`
      : `<path d="M70 128 Q100 156 130 128" stroke="#1b2450" stroke-width="8" fill="none" stroke-linecap="round"/>`}
    <circle cx="50" cy="122" r="10" fill="#ff8fa3" opacity=".7"/><circle cx="150" cy="122" r="10" fill="#ff8fa3" opacity=".7"/>
    ${txt ? `<text x="100" y="58" text-anchor="middle" font-size="24" font-weight="900" fill="#1b2450">${txt}</text>` : ""}</svg>`;
  },
  person: (s = 120, c = "#ffd166") => `<svg width="${s}" height="${s}" viewBox="0 0 120 120"><circle cx="60" cy="38" r="24" fill="${c}" stroke="#fff" stroke-width="5"/><path d="M16 112 Q16 70 60 70 Q104 70 104 112 Z" fill="${c}" stroke="#fff" stroke-width="5"/></svg>`,
  db: (s = 120, c = "#6ab7ff") => `<svg width="${s}" height="${s * 1.1}" viewBox="0 0 120 132"><path d="M12 24 V108 C12 124 108 124 108 108 V24" fill="${c}" stroke="#fff" stroke-width="5"/><ellipse cx="60" cy="24" rx="48" ry="16" fill="#cfe5ff" stroke="#fff" stroke-width="5"/><path d="M12 54 C12 70 108 70 108 54 M12 82 C12 98 108 98 108 82" stroke="#fff" stroke-width="5" fill="none"/></svg>`,
  lock: (s = 100, c = "#ffd166", open = 0) => `<svg width="${s}" height="${s}" viewBox="0 0 100 100"><path class="shackle" d="M28 46 V32 a22 22 0 0 1 44 0 V46" stroke="#fff" stroke-width="10" fill="none" stroke-linecap="round" transform="translate(0 ${-open * 14})"/><rect x="16" y="44" width="68" height="50" rx="14" fill="${c}" stroke="#fff" stroke-width="5"/><circle cx="50" cy="66" r="7" fill="#1b2450"/><rect x="47" y="68" width="6" height="14" rx="3" fill="#1b2450"/></svg>`,
  shield: (s = 100, c = "#5ee6c0") => `<svg width="${s}" height="${s}" viewBox="0 0 100 100"><path d="M50 6 L88 20 V48 C88 72 70 88 50 96 C30 88 12 72 12 48 V20 Z" fill="${c}" stroke="#fff" stroke-width="5"/><path d="M32 50 L45 63 L70 36" stroke="#1b2450" stroke-width="9" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  check: (s = 60, c = "#5ee6c0") => `<svg width="${s}" height="${s}" viewBox="0 0 60 60"><circle cx="30" cy="30" r="26" fill="${c}" stroke="#fff" stroke-width="4"/><path d="M17 31 L26 40 L44 21" stroke="#1b2450" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  cross: (s = 60, c = "#ff6b6b") => `<svg width="${s}" height="${s}" viewBox="0 0 60 60"><circle cx="30" cy="30" r="26" fill="${c}" stroke="#fff" stroke-width="4"/><path d="M20 20 L40 40 M40 20 L20 40" stroke="#fff" stroke-width="7" stroke-linecap="round"/></svg>`,
  cloud: (s = 160, c = "#6ab7ff") => `<svg width="${s}" height="${s * .62}" viewBox="0 0 160 100"><path d="M40 90 a30 30 0 0 1 -4 -60 a40 40 0 0 1 76 -6 a28 28 0 0 1 12 66 Z" fill="${c}" stroke="#fff" stroke-width="5"/></svg>`,
  bird: (s = 160) => `<svg width="${s}" height="${s}" viewBox="0 0 160 160"><path class="wing" d="M70 82 Q30 40 22 70 Q40 96 76 96 Z" fill="#6ab7ff" stroke="#fff" stroke-width="5"/><ellipse cx="86" cy="96" rx="48" ry="40" fill="#ffd166" stroke="#fff" stroke-width="5"/><circle cx="106" cy="84" r="8" fill="#1b2450"/><circle cx="108" cy="82" r="2.5" fill="#fff"/><path d="M128 92 L150 98 L128 106 Z" fill="#ff8a3d" stroke="#fff" stroke-width="4" stroke-linejoin="round"/><path d="M78 136 L72 150 M96 136 L100 150" stroke="#ff8a3d" stroke-width="6" stroke-linecap="round"/></svg>`,
  doc: (s = 100, c = "#fff") => `<svg width="${s}" height="${s * 1.2}" viewBox="0 0 100 120"><path d="M10 6 H66 L90 30 V114 H10 Z" fill="${c}" stroke="#1b2450" stroke-width="5" stroke-linejoin="round"/><path d="M66 6 V30 H90" fill="none" stroke="#1b2450" stroke-width="5"/><path d="M24 50 H76 M24 66 H76 M24 82 H60" stroke="#6ab7ff" stroke-width="7" stroke-linecap="round"/></svg>`,
  chart: (s = 120) => `<svg width="${s}" height="${s}" viewBox="0 0 120 120"><rect x="6" y="6" width="108" height="108" rx="20" fill="#fff" stroke="#1b2450" stroke-width="5"/><rect x="24" y="62" width="16" height="34" rx="4" fill="#6ab7ff"/><rect x="52" y="40" width="16" height="56" rx="4" fill="#5ee6c0"/><rect x="80" y="26" width="16" height="70" rx="4" fill="#ffd166"/></svg>`,
  trash: (s = 100) => `<svg width="${s}" height="${s}" viewBox="0 0 100 100"><rect x="22" y="30" width="56" height="62" rx="10" fill="#ff6b6b" stroke="#fff" stroke-width="5"/><rect x="14" y="18" width="72" height="12" rx="6" fill="#ff6b6b" stroke="#fff" stroke-width="5"/><rect x="40" y="8" width="20" height="12" rx="4" fill="#fff"/><path d="M40 44 V80 M60 44 V80" stroke="#fff" stroke-width="6" stroke-linecap="round"/></svg>`,
  key: (s = 90) => `<svg width="${s}" height="${s}" viewBox="0 0 90 90"><circle cx="28" cy="45" r="18" fill="#ffd166" stroke="#fff" stroke-width="5"/><circle cx="28" cy="45" r="6" fill="#1b2450"/><path d="M44 45 H82 M70 45 V58 M80 45 V54" stroke="#ffd166" stroke-width="9" stroke-linecap="round"/></svg>`,
  book: (s = 100) => `<svg width="${s}" height="${s}" viewBox="0 0 100 100"><path d="M8 20 Q30 10 50 22 Q70 10 92 20 V84 Q70 74 50 86 Q30 74 8 84 Z" fill="#b49bff" stroke="#fff" stroke-width="5" stroke-linejoin="round"/><path d="M50 22 V86" stroke="#fff" stroke-width="5"/></svg>`,
  bubble: (text, w = 560) => `<div style="position:relative;background:#fff;color:#1b2450;border-radius:30px;padding:24px 34px;font-weight:800;font-size:38px;width:${w}px;white-space:normal;box-shadow:0 12px 0 rgba(0,0,0,.18)">${text}<div style="position:absolute;left:46px;bottom:-26px;width:0;height:0;border-left:18px solid transparent;border-right:18px solid transparent;border-top:30px solid #fff"></div></div>`,
};
I.ekos = I.mascot;   // scenes written before the brand split call I.ekos()
// blink every mascot: eyes squash briefly at fixed times
E.add(t => {
  const ph = (t % 3.7);
  const sy = ph < .12 ? .12 : 1;
  document.querySelectorAll(".mascot .eyes").forEach(g => { g.style.transformOrigin = "100px 92px"; g.style.transform = `scaleY(${sy})`; });
});

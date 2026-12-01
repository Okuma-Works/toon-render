// The look library: thirteen materials a reel can be told in, each drawn in code (SVG, no image, no generator).
// A look is a ground (the material), a panel (the surface the words sit on), a type treatment and one way of
// arriving. The house look is the baseline; the other twelve are things a small business owner has in front of him.
// Written from our own material (content/.claude/skills/film-looks, PROVENANCE.md there); nothing here is taken from
// another library of looks. The accent is a parameter (Okuma: ultramarine), so another brand passes its own.
// Used by kit/scenes/look.html: Looks.draw(slug, t, P) -> the frame's SVG. P = { dur, at, text: {kicker, head: [..], sub}, accent }.
(function () {
  const I = window.Ink, W = 1080, H = 1920;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const FONT = { grotesk: ['"Host Grotesk"', 0.5, -0.04], mono: ['"IBM Plex Mono"', 0.6, 0], hand: ["Caveat", 0.4, 0] };
  // one line of type; size is cut down so the longest line fits its box
  function fit(lines, boxW, max, font, caps) {
    const n = Math.max(1, ...lines.map((l) => l.length));
    return Math.min(max, Math.floor(boxW / (n * FONT[font][1] * (caps ? 1.16 : 1))));
  }
  function txt(x, y, s, size, fill, font, o = {}) {
    const [fam, , track] = FONT[font];
    const ls = o.track != null ? o.track : track;
    return `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-family='${fam}' font-weight="${o.weight || (font === "grotesk" ? 500 : font === "hand" ? 600 : 500)}" font-size="${size}" ` +
      `letter-spacing="${(ls * size).toFixed(1)}" fill="${fill}" text-anchor="${o.anchor || "middle"}" ${o.extra || ""}>${esc(o.caps ? String(s).toUpperCase() : s)}</text>`;
  }
  const rule = (x1, y1, x2, y2, stroke, w, extra = "") => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${w}" ${extra}/>`;
  const wob = (x1, y1, x2, y2, seed, amp, n = 6) => I.poly(I.jitter(I.line(x1, y1, x2, y2, n), seed, amp), false);
  const noise = (id, freq, seed, alpha) => `<filter id="${id}" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="${freq}" numOctaves="2" seed="${seed}"/>` +
    `<feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 ${alpha} 0"/></filter>`;
  const rough = (id, scale, seed) => `<filter id="${id}" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves="2" seed="${seed}" result="n"/>` +
    `<feDisplacementMap in="SourceGraphic" in2="n" scale="${scale}" xChannelSelector="R" yChannelSelector="G"/></filter>`;
  const shadow = (id, dy, blur, op) => `<filter id="${id}" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="${dy}" stdDeviation="${blur}" flood-color="#000" flood-opacity="${op}"/></filter>`;

  // the words: kicker above, the head lines, the sub below, inside a box; returns svg and the head's bottom y
  function words(P, box, st, p) {
    const T = P.text || {}, head = (T.head || []).slice(0, 3), o = [];
    const size = fit(head.length ? head : [""], box.w, st.max || 150, st.font, st.caps);
    const lh = size * (st.lh || 1.1), small = Math.round(Math.max(40, size * 0.36));
    const blockH = head.length * lh + (T.kicker ? small * 1.9 : 0) + (T.sub ? small * 1.9 : 0);
    let y = box.y + (box.h - blockH) / 2 + (T.kicker ? small * 1.9 : 0) + size * 0.82;
    const ax = st.anchor === "start" ? box.x : box.x + box.w / 2, an = st.anchor || "middle";
    if (T.kicker) o.push(txt(ax, y - size * 0.82 - small * 0.75, T.kicker, small, st.soft, st.small || st.font, { anchor: an, caps: st.kcaps, track: st.ktrack }));
    head.forEach((ln, i) => {
      const q = st.stagger ? I.clamp01(p * head.length - i) : p;
      if (q <= 0) return;
      const yy = y + i * lh;
      let inner = txt(ax, yy, ln, size, st.ink, st.font, { anchor: an, caps: st.caps, weight: st.weight, extra: st.textExtra || "" });
      if (st.enter === "write") {
        const id = `${P.id}-wr${i}`, x0 = an === "start" ? box.x - 20 : box.x - 20;
        o.push(`<clipPath id="${id}"><rect x="${x0}" y="${(yy - size).toFixed(0)}" width="${((box.w + 40) * q).toFixed(0)}" height="${(size * 1.4).toFixed(0)}"/></clipPath><g clip-path="url(#${id})">${inner}</g>`);
      } else if (st.enter === "drop") {
        o.push(`<g opacity="${Math.min(1, q * 3).toFixed(3)}" transform="translate(0 ${((1 - I.eases.out(q)) * -46).toFixed(1)})">${inner}</g>`);
      } else o.push(`<g opacity="${Math.min(1, q * 2.5).toFixed(3)}">${inner}</g>`);
    });
    const bottom = y + (head.length - 1) * lh;
    if (T.sub && p > 0.6) o.push(`<g opacity="${I.clamp01((p - 0.6) / 0.4).toFixed(3)}">` + txt(ax, bottom + small * 1.75, T.sub, small, st.soft, st.small || st.font, { anchor: an }) + `</g>`);
    return { svg: o.join(""), bottom, size, small, ax, an };
  }
  const underline = (x, y, w, colour, seed, thick = 12) => `<path d="${wob(x, y, x + w, y - 4, seed, 2.2)}" stroke="${colour}" stroke-width="${thick}" stroke-linecap="round" fill="none"/>`;

  const LOOKS = {
    // 1. the house look: the baseline every other look is measured against
    house(t, P, A) {
      const p = I.prog(t, P.at, 0.35, "out"), k = I.tick(t) * 7;
      const w = words(P, { x: 90, y: 480, w: 900, h: 700 }, { font: "grotesk", ink: I.INK, soft: I.STEEL, max: 168, enter: "slide" }, p);
      return `<rect width="${W}" height="${H}" fill="${I.BLACK}"/>` + I.mark(540 - 51 * 2.4, 250, 2.4) +
        `<g transform="translate(0 ${((1 - p) * 40).toFixed(1)})">${w.svg}</g>` + (p > 0.5 ? underline(540 - 170, w.bottom + 44 + (P.text.sub ? w.small * 2.3 : 0), 340 * I.clamp01((p - 0.5) * 2), A, k) : "") + I.grain(t, `${P.id}-g`);
    },
    // 2. ledger paper: the owner's own books; the point is written on the lines and double-ruled like a total
    ledger(t, P, A) {
      const p = I.prog(t, P.at, 0.9, "inout"), o = [`<rect width="${W}" height="${H}" fill="#F2ECDB"/>`];
      for (let y = 220; y < H; y += 68) o.push(rule(0, y, W, y, "#9DB4D6", 2, 'opacity="0.7"'));
      o.push(rule(150, 0, 150, H, "#C8504A", 3) + rule(162, 0, 162, H, "#C8504A", 1.5) + rule(800, 150, 800, H, "#9DB4D6", 2) + rule(940, 150, 940, H, "#9DB4D6", 2));
      o.push(rule(0, 150, W, 150, "#1C2740", 3));
      [392, 460, 528, 1344, 1412, 1480, 1548].forEach((y, i) => o.push(`<path d="${wob(190, y - 14, 520 + (i * 97) % 220, y - 14, i + 3, 1.5)}" stroke="#1C2740" stroke-width="3" opacity="0.2" fill="none"/>` +
        `<path d="${wob(826, y - 14, 916, y - 14, i + 40, 1.2)}" stroke="#1C2740" stroke-width="3" opacity="0.2" fill="none"/>`));
      const w = words(P, { x: 196, y: 600, w: 780, h: 620 }, { font: "grotesk", small: "mono", ink: "#1C2740", soft: "#55607A", max: 132, anchor: "start", enter: "write", stagger: true, kcaps: true, ktrack: 0.08 }, p);
      o.push(w.svg);
      if (p > 0.85) { const q = I.clamp01((p - 0.85) / 0.15), y = w.bottom + 34 + (P.text.sub ? w.small * 2.3 : 0); o.push(rule(196, y, 196 + 560 * q, y, A, 7) + rule(196, y + 16, 196 + 560 * q, y + 16, A, 7)); }
      return o.join("") + `<defs>${noise(`${P.id}-n`, 0.8, 4, 0.05)}</defs><rect width="${W}" height="${H}" filter="url(#${P.id}-n)"/>`;
    },
    // 3. a shop window at dusk: the business from the pavement; the window lights and the words are its lettering
    window(t, P, A) {
      const on = t < P.at ? 0 : t < P.at + 0.5 ? [0.5, 0.1, 0.8, 0.3, 1][Math.min(4, Math.floor((t - P.at) * 10))] : 1, p = I.prog(t, P.at + 0.35, 0.4, "out");
      const o = [`<defs><linearGradient id="${P.id}-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#121631"/><stop offset="0.62" stop-color="#3A2B4E"/><stop offset="1" stop-color="#6B4452"/></linearGradient>` +
        `<linearGradient id="${P.id}-lit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F7D08A"/><stop offset="1" stop-color="#E9A45A"/></linearGradient></defs>`,
        `<rect width="${W}" height="${H}" fill="url(#${P.id}-sky)"/><rect y="1290" width="${W}" height="${H - 1290}" fill="#14131B"/>`,
        `<rect x="60" y="300" width="960" height="1010" fill="#1B1822"/><rect x="60" y="300" width="960" height="92" fill="#262230"/>`];
      for (let i = 0; i < 12; i++) o.push(`<rect x="${60 + i * 80}" y="300" width="40" height="92" fill="#1F1B29"/>`);
      o.push(`<rect x="118" y="440" width="844" height="800" fill="#0F0E14"/><rect x="118" y="440" width="844" height="800" fill="url(#${P.id}-lit)" opacity="${(0.12 + 0.88 * on).toFixed(2)}"/>`);
      o.push(`<g opacity="${(0.1 * on).toFixed(3)}" fill="#fff"><polygon points="170,440 330,440 150,1240 118,1240 118,700"/><polygon points="610,440 690,440 420,1240 340,1240"/></g>`);
      o.push(`<rect x="118" y="440" width="844" height="800" fill="none" stroke="#15131A" stroke-width="18"/>` + rule(118, 520, 962, 520, "#15131A", 8) + `<rect x="60" y="1240" width="960" height="70" fill="#262230"/>`);
      o.push(`<ellipse cx="540" cy="1360" rx="470" ry="46" fill="#F3B868" opacity="${(0.16 * on).toFixed(3)}"/>`);
      const w = words(P, { x: 160, y: 560, w: 760, h: 640 }, { font: "grotesk", ink: "#1D1620", soft: "#4A3524", max: 138, weight: 600, enter: "fade" }, p * on);
      o.push(w.svg);
      if (p > 0.4) o.push(`<rect x="${(540 - 150).toFixed(0)}" y="${(w.bottom + 40 + (P.text.sub ? w.small * 2.2 : 0)).toFixed(0)}" width="${(300 * I.clamp01((p - 0.4) / 0.6)).toFixed(0)}" height="12" rx="6" fill="${A}"/>`);
      return o.join("") + I.grain(t, `${P.id}-g`);
    },
    // 4. a wall of sticky notes: everything he still has to do; the point is the one note slapped on top
    notes(t, P, A) {
      const s = t < P.at ? 0 : I.spring((t - P.at) * 1.5, 2.1, 6), o = [`<defs>${shadow(`${P.id}-sh`, 10, 12, 0.28)}</defs><rect width="${W}" height="${H}" fill="#D8D0C2"/>`];
      const small = [[70, 200, 300, "#F3A7B5", -7], [690, 150, 320, "#B9DFA8", 5], [-40, 1290, 330, "#F5B36B", 6], [730, 1330, 310, "#F6DE6B", -4], [380, 1500, 300, "#EFC6E6", 3], [330, 90, 280, "#F6DE6B", 2]];
      small.forEach(([x, y, z, c, r], i) => { o.push(`<g transform="translate(${x + z / 2} ${y + z / 2}) rotate(${r})" filter="url(#${P.id}-sh)"><rect x="${-z / 2}" y="${-z / 2}" width="${z}" height="${z}" fill="${c}"/>` +
        [0, 1, 2].map((j) => `<path d="${wob(-z / 2 + 34, -z / 2 + 80 + j * 58, z / 2 - 40 - (j * 53 + i * 31) % 90, -z / 2 + 80 + j * 58, i * 9 + j, 2)}" stroke="#2A2620" stroke-width="5" opacity="0.32" fill="none" stroke-linecap="round"/>`).join("") + `</g>`); });
      if (s > 0) {
        const w = words(P, { x: -310, y: -300, w: 620, h: 600 }, { font: "hand", ink: "#23201A", soft: "#5A5346", max: 190, lh: 0.98, enter: "fade" }, 1);
        o.push(`<g transform="translate(540 830) rotate(${(-3 + (1 - s) * 9).toFixed(2)}) scale(${(0.4 + 0.6 * s).toFixed(3)})" filter="url(#${P.id}-sh)"><rect x="-370" y="-370" width="740" height="740" fill="#F6DE6B"/>` +
          `<rect x="-370" y="-370" width="740" height="92" fill="#000" opacity="0.05"/>${w.svg}<circle cx="0" cy="-330" r="22" fill="${A}"/><circle cx="-6" cy="-336" r="7" fill="#fff" opacity="0.5"/></g>`);
      }
      return o.join("");
    },
    // 5. a receipt printing: the cost, itemised; the paper feeds down and the last line is the total
    receipt(t, P, A) {
      const feed = Math.floor(I.clamp01((t - P.at + 0.9) / 0.9) * 12) / 12, len = 300 + 1000 * feed, p = I.prog(t, P.at, 0.3, "out");
      const o = [`<defs>${shadow(`${P.id}-sh`, 14, 18, 0.5)}<clipPath id="${P.id}-cp"><rect x="230" y="150" width="620" height="${len.toFixed(0)}"/></clipPath></defs>`,
        `<rect width="${W}" height="${H}" fill="#17181C"/><rect x="170" y="110" width="740" height="64" rx="12" fill="#0C0D10"/>`];
      let zig = `M240,150 L840,150 L840,${(150 + len).toFixed(0)}`;
      for (let x = 840; x > 240; x -= 30) zig += ` L${x - 15},${(150 + len + 16).toFixed(0)} L${x - 30},${(150 + len).toFixed(0)}`;
      o.push(`<path d="${zig} Z" fill="#FAF8F2" filter="url(#${P.id}-sh)"/>`);
      const w = words(P, { x: 290, y: 430, w: 500, h: 560 }, { font: "mono", ink: "#1B1B1B", soft: "#4A4A4A", max: 86, lh: 1.25, caps: true, kcaps: true, enter: "fade" }, 1);
      const body = [rule(280, 330, 800, 330, "#1B1B1B", 3, 'stroke-dasharray="14 10"'), w.svg, rule(280, 1090, 800, 1090, "#1B1B1B", 3, 'stroke-dasharray="14 10"')];
      for (let i = 0; i < 26; i++) body.push(`<rect x="${300 + i * 18}" y="1150" width="${3 + ((i * 7) % 3) * 3}" height="90" fill="#1B1B1B"/>`);
      o.push(`<g clip-path="url(#${P.id}-cp)">${body.join("")}</g>`);
      if (feed >= 1) o.push(`<rect x="262" y="${(w.bottom - w.size * 0.86).toFixed(0)}" width="${(556 * p).toFixed(0)}" height="${(w.size * 1.12).toFixed(0)}" fill="${A}" opacity="0.26"/>`);
      return o.join("") + I.grain(t, `${P.id}-g`);
    },
    // 6. a blueprint: the plan before the build; lines draw themselves and the part that matters is filled
    blueprint(t, P, A) {
      const d = I.prog(t, P.at - 0.5, 1.0, "inout"), p = I.prog(t, P.at, 0.4, "out"), o = [`<rect width="${W}" height="${H}" fill="#1F2D46"/>`];
      for (let x = 0; x <= W; x += 60) o.push(rule(x, 0, x, H, "#fff", x % 300 ? 1 : 2, `opacity="${x % 300 ? 0.06 : 0.12}"`));
      for (let y = 0; y <= H; y += 60) o.push(rule(0, y, W, y, "#fff", y % 300 ? 1 : 2, `opacity="${y % 300 ? 0.06 : 0.12}"`));
      const dash = (len) => `stroke-dasharray="${len}" stroke-dashoffset="${(len * (1 - d)).toFixed(0)}"`, L = "#DCE6F5";
      o.push(`<rect x="120" y="420" width="840" height="820" fill="${A}" opacity="${(0.22 * p).toFixed(3)}"/>`);
      o.push(`<rect x="120" y="420" width="840" height="820" fill="none" stroke="${L}" stroke-width="5" ${dash(3320)}/>` +
        `<path d="M120,1240 L120,1420 L620,1420 L620,1240 M620,1330 L960,1330 L960,1240 M300,420 L300,300 L780,300 L780,420" fill="none" stroke="${L}" stroke-width="4" opacity="0.7" ${dash(2400)}/>` +
        `<path d="M120,360 L960,360 M120,345 L120,375 M960,345 L960,375 M1010,420 L1010,1240 M995,420 L1025,420 M995,1240 L1025,1240" fill="none" stroke="${L}" stroke-width="2.5" opacity="${(0.75 * d).toFixed(2)}"/>` +
        `<path d="M520,1240 A100,100 0 0 1 620,1340" fill="none" stroke="${L}" stroke-width="2.5" opacity="${(0.6 * d).toFixed(2)}"/>`);
      const w = words(P, { x: 170, y: 480, w: 740, h: 700 }, { font: "mono", ink: "#F1F5FC", soft: "#B9C6DC", max: 104, lh: 1.2, caps: true, kcaps: true, enter: "write", stagger: true }, p);
      o.push(w.svg + `<rect x="660" y="1560" width="300" height="150" fill="none" stroke="${L}" stroke-width="3" opacity="${(0.7 * d).toFixed(2)}"/>` + rule(660, 1610, 960, 1610, L, 2, `opacity="${(0.7 * d).toFixed(2)}"`));
      return o.join("") + I.grain(t, `${P.id}-g`);
    },
    // 7. a cafe's chalk menu: said the way a small place says its prices, by hand
    chalk(t, P, A) {
      const p = I.prog(t, P.at, 0.8, "inout"), C = "#F3EFE2";
      const o = [`<defs>${rough(`${P.id}-r`, 5, 7)}<radialGradient id="${P.id}-sm"><stop offset="0" stop-color="#fff" stop-opacity="0.07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>`,
        `<rect width="${W}" height="${H}" fill="#7A5633"/><rect x="14" y="14" width="${W - 28}" height="${H - 28}" fill="#5F4126"/><rect x="46" y="46" width="${W - 92}" height="${H - 92}" fill="#1F2523"/>`,
        `<ellipse cx="320" cy="560" rx="420" ry="300" fill="url(#${P.id}-sm)"/><ellipse cx="760" cy="1300" rx="460" ry="340" fill="url(#${P.id}-sm)"/>`];
      const w = words(P, { x: 130, y: 470, w: 820, h: 700 }, { font: "hand", ink: C, soft: "#C9C4B4", max: 210, lh: 0.96, enter: "write", stagger: true }, p);
      o.push(`<g filter="url(#${P.id}-r)">` + `<path d="M330,400 q105,-50 210,0 q105,50 210,0" fill="none" stroke="${C}" stroke-width="6" opacity="0.8"/>` + w.svg +
        (p > 0.8 ? `<path d="${wob(540 - 230, w.bottom + 40, 540 - 230 + 460 * I.clamp01((p - 0.8) / 0.2), w.bottom + 34, 5, 5, 8)}" stroke="${A}" stroke-width="13" stroke-linecap="round" fill="none"/>` : "") +
        [0, 1, 2].map((i) => `<path d="${wob(170, 1420 + i * 84, 560 - i * 60, 1420 + i * 84, i, 3)}" stroke="${C}" stroke-width="7" opacity="0.28" fill="none" stroke-linecap="round"/><circle cx="${880}" cy="${1420 + i * 84}" r="9" fill="${C}" opacity="0.28"/>`).join("") + `</g>`);
      return o.join("");
    },
    // 8. a cut-paper stage: a small world in layers; the point rises on a paper banner
    paper(t, P, A) {
      const s = t < P.at - 0.3 ? 0 : I.eases.back(I.clamp01((t - P.at + 0.3) / 0.5)), drift = Math.sin(t * 0.5) * 6;
      const o = [`<defs>${shadow(`${P.id}-sh`, 8, 9, 0.22)}</defs><rect width="${W}" height="${H}" fill="#E8DCC8"/>`,
        `<circle cx="800" cy="430" r="150" fill="#FBF3DF" filter="url(#${P.id}-sh)"/>`,
        `<path d="M-40,1300 Q200,1120 440,1260 T900,1200 L1120,1260 L1120,1960 L-40,1960 Z" fill="#D9B98F" filter="url(#${P.id}-sh)" transform="translate(${(drift * 0.4).toFixed(1)} 0)"/>`];
      if (s > 0) {
        const w = words(P, { x: 150, y: 620, w: 780, h: 420 }, { font: "grotesk", ink: "#2B2622", soft: "#6B5F52", max: 124, weight: 600, enter: "fade" }, 1);
        o.push(`<g transform="translate(0 ${((1 - s) * 620).toFixed(1)})"><rect x="250" y="1040" width="22" height="520" fill="#6B5A4E"/><rect x="808" y="1040" width="22" height="520" fill="#6B5A4E"/>` +
          `<g filter="url(#${P.id}-sh)"><rect x="100" y="590" width="880" height="480" rx="10" fill="#FBF6EA"/><polygon points="920,590 980,590 980,650" fill="${A}"/></g>${w.svg}</g>`);
      }
      o.push(`<path d="M-40,1480 Q260,1330 520,1450 T1120,1400 L1120,1960 L-40,1960 Z" fill="#C58F62" filter="url(#${P.id}-sh)" transform="translate(${(-drift * 0.7).toFixed(1)} 0)"/>` +
        `<path d="M-40,1660 Q300,1540 620,1640 T1120,1600 L1120,1960 L-40,1960 Z" fill="#6B5A4E" filter="url(#${P.id}-sh)" transform="translate(${drift.toFixed(1)} 0)"/>`);
      return o.join("");
    },
    // 9. rubber stamps on kraft paper: decided, done, dated; it lands once and stays
    stamp(t, P, A) {
      const d = t - P.at, on = d >= 0, sc = on ? 1 + 0.9 * Math.pow(1 - I.clamp01(d / 0.16), 2) : 1, rot = -6 + (on ? 2.5 * Math.exp(-d * 9) * Math.cos(d * 34) : 0), K = "#3A2A20";
      const o = [`<defs>${noise(`${P.id}-n`, 0.9, 11, 0.16)}${rough(`${P.id}-r`, 7, 3)}</defs><rect width="${W}" height="${H}" fill="#C8A671"/><rect width="${W}" height="${H}" filter="url(#${P.id}-n)"/>`,
        rule(90, 300, 990, 300, K, 3, 'opacity="0.35"') + rule(90, 1500, 990, 1500, K, 3, 'opacity="0.35"')];
      if (P.text.kicker) o.push(txt(540, 262, P.text.kicker, 46, K, "mono", { caps: true, track: 0.1, extra: 'opacity="0.7"' }));
      if (on) {
        const w = words({ ...P, text: { head: P.text.head } }, { x: -350, y: -200, w: 700, h: 400 }, { font: "grotesk", ink: K, soft: K, max: 150, weight: 700, caps: true, lh: 1.04, enter: "fade" }, 1);
        o.push(`<g transform="translate(540 860) rotate(${rot.toFixed(2)}) scale(${sc.toFixed(3)})" filter="url(#${P.id}-r)" opacity="0.9"><rect x="-420" y="-270" width="840" height="540" rx="26" fill="none" stroke="${K}" stroke-width="16"/>` +
          `<rect x="-390" y="-240" width="780" height="480" rx="14" fill="none" stroke="${K}" stroke-width="5"/>${w.svg}</g>`);
        const d2 = d - 0.45;
        if (d2 >= 0 && P.text.sub) o.push(`<g transform="translate(770 1290) rotate(11) scale(${(1 + 0.8 * Math.pow(1 - I.clamp01(d2 / 0.14), 2)).toFixed(3)})" filter="url(#${P.id}-r)" opacity="0.92"><circle r="150" fill="none" stroke="${A}" stroke-width="13"/>` +
          `<circle r="122" fill="none" stroke="${A}" stroke-width="4"/>${txt(0, 18, P.text.sub, fit([P.text.sub], 200, 62, "grotesk", true), A, "grotesk", { caps: true, weight: 700 })}</g>`);
      }
      return o.join("");
    },
    // 10. a message thread: the customer asks, the business answers; the answer is the point
    thread(t, P, A) {
      const T = P.text, head = (T.head || []).slice(0, 3), o = [`<rect width="${W}" height="${H}" fill="#0E1014"/><rect width="${W}" height="250" fill="#15181E"/>`,
        `<circle cx="150" cy="150" r="46" fill="#2A2F38"/>` + txt(230, 168, T.kicker || "", 50, I.INK, "grotesk", { anchor: "start" })];
      const bub = (x, y, w, h, fill, s, tail) => `<g transform="translate(${x + (tail > 0 ? w : 0)} ${y + h}) scale(${s.toFixed(3)}) translate(${-(tail > 0 ? w : 0)} ${-h})"><rect width="${w}" height="${h}" rx="44" fill="${fill}"/>` +
        `<path d="M${tail > 0 ? w - 30 : 30},${h - 26} q${tail * 8},30 ${tail * 46},30 q${-tail * 30},-8 ${-tail * 40},-52 Z" fill="${fill}"/>`;
      let y = 420;
      if (T.sub) {
        const s = I.spring((t - (P.at - 1.1)) * 1.6, 2, 6.5), fs = fit([T.sub], 560, 56, "grotesk");
        if (t >= P.at - 1.1) o.push(bub(70, y, Math.min(820, T.sub.length * fs * 0.5 + 110), 150, "#23262D", s, -1) + txt(52, 94, T.sub, fs, I.INK, "grotesk", { anchor: "start" }) + `</g>`);
        y += 210;
      }
      if (t >= P.at - 0.6 && t < P.at) o.push(`<g transform="translate(830 ${y + 60})">` + [0, 1, 2].map((i) => `<circle cx="${i * 44}" cy="${(-10 * Math.max(0, Math.sin((t - i * 0.12) * 14))).toFixed(1)}" r="13" fill="${A}"/>`).join("") + `</g>`);
      const fs = fit(head.length ? head : [""], 640, 92, "grotesk");
      head.forEach((ln, i) => {
        const t0 = P.at + i * 0.32;
        if (t < t0) return;
        const wd = Math.min(820, ln.length * fs * 0.5 + 110), h = fs * 1.9;
        o.push(bub(W - 70 - wd, y, wd, h, A, I.spring((t - t0) * 1.6, 2, 6.5), 1) + txt(wd / 2, h / 2 + fs * 0.34, ln, fs, "#F6F4EF", "grotesk") + `</g>`);
        y += h + 26;
      });
      return o.join("") + I.grain(t, `${P.id}-g`);
    },
    // 11. a hand-drawn town map: where the business sits and how people find it; the route draws to the pin
    map(t, P, A) {
      const d = I.prog(t, P.at - 0.9, 1.0, "inout"), p = I.prog(t, P.at, 0.35, "out"), k = 5, R = "#B9AE98";
      const o = [`<defs>${shadow(`${P.id}-sh`, 6, 8, 0.2)}</defs><rect width="${W}" height="${H}" fill="#EFE6D2"/>`];
      const roads = [[-20, 520, 1100, 610], [-20, 1180, 1100, 1090], [250, -20, 330, 1940], [780, -20, 700, 1940], [-20, 1560, 1100, 1600]];
      roads.forEach(([a, b, c, e], i) => o.push(`<path d="${wob(a, b, c, e, k + i, 7, 9)}" stroke="${R}" stroke-width="54" fill="none" stroke-linecap="round"/><path d="${wob(a, b, c, e, k + i, 7, 9)}" stroke="#F8F2E2" stroke-width="40" fill="none" stroke-linecap="round"/>`));
      [[70, 660, 150, 110], [390, 680, 250, 150], [390, 870, 120, 240], [560, 880, 110, 160], [840, 700, 170, 130], [70, 1260, 160, 220], [390, 1250, 260, 120], [840, 1230, 180, 250], [420, 1420, 200, 90], [60, 300, 170, 150], [840, 280, 170, 220]]
        .forEach(([x, y, w, h], i) => o.push(`<path d="${I.poly(I.jitter(I.rect(x, y, w, h, 2), i + 20, 3), true)}" fill="#E0D5BD" stroke="#A3977F" stroke-width="3"/>`));
      o.push(`<path d="M90,1700 Q300,1630 470,1560 T690,1150 T560,820" fill="none" stroke="${A}" stroke-width="10" stroke-linecap="round" stroke-dasharray="26 20" pathLength="1000" style="stroke-dasharray:${(1000 * d).toFixed(0)} 1000"/>`);
      if (p > 0) o.push(`<g transform="translate(560 800) scale(${I.spring(p * 1.4, 2, 6).toFixed(3)})"><path d="M0,0 C-70,-90 -70,-170 0,-190 C70,-170 70,-90 0,0 Z" fill="${A}"/><circle cy="-118" r="28" fill="#EFE6D2"/></g>`);
      const w = words(P, { x: 150, y: 150, w: 780, h: 330 }, { font: "hand", ink: "#2B2622", soft: "#6B5F52", max: 150, lh: 0.95, enter: "fade" }, p);
      if (p > 0) o.push(`<g filter="url(#${P.id}-sh)" opacity="${p.toFixed(3)}"><rect x="110" y="130" width="860" height="380" rx="12" fill="#FBF6EA" transform="rotate(-1.5 540 320)"/></g>${w.svg}`);
      return o.join("");
    },
    // 12. a desk calendar that flips: time passing, a date, a deadline; the leaf turns and the point is today's page
    calendar(t, P, A) {
      const q = I.clamp01((t - P.at + 0.34) / 0.34), fy = q < 0.5 ? 0 : I.eases.out((q - 0.5) * 2), o = [`<defs>${shadow(`${P.id}-sh`, 16, 20, 0.45)}</defs><rect width="${W}" height="${H}" fill="#33291F"/>`,
        `<rect y="1420" width="${W}" height="500" fill="#2A2119"/><g filter="url(#${P.id}-sh)"><rect x="170" y="1330" width="740" height="130" rx="18" fill="#1F1915"/></g>`];
      const leaf = (sy, body) => `<g transform="translate(0 420) scale(1 ${sy.toFixed(3)}) translate(0 -420)" filter="url(#${P.id}-sh)"><rect x="200" y="420" width="680" height="920" rx="14" fill="#FAF4E6"/><rect x="200" y="420" width="680" height="170" rx="14" fill="${A}"/>` +
        `<rect x="200" y="540" width="680" height="50" fill="${A}"/>${body}</g>`;
      o.push(leaf(1, [0, 1, 2].map((i) => rule(280, 820 + i * 110, 800 - i * 90, 820 + i * 110, "#2B2622", 10, 'opacity="0.13" stroke-linecap="round"')).join("")));
      if (q < 0.5) o.push(leaf(1 - q * 2, ""));
      else {
        o.push(leaf(fy, (P.text.kicker ? txt(540, 530, P.text.kicker, 62, "#F6F4EF", "grotesk", { caps: true, track: 0.06, weight: 600 }) : "") + words({ ...P, text: { head: P.text.head, sub: P.text.sub } }, { x: 250, y: 640, w: 580, h: 640 }, { font: "grotesk", ink: "#2B2622", soft: "#6B5F52", max: 250, weight: 600, lh: 1.02, enter: "fade" }, 1).svg));
      }
      [360, 720].forEach((x) => o.push(`<rect x="${x - 16}" y="360" width="32" height="120" rx="16" fill="none" stroke="#B9B2A4" stroke-width="12"/>`));
      return o.join("") + I.grain(t, `${P.id}-g`);
    },
    // 13. a lit letter-board sign: the announcement at the counter; the letters go up row by row
    board(t, P, A) {
      const head = (P.text.head || []).slice(0, 3), o = [`<defs>${shadow(`${P.id}-sh`, 18, 22, 0.4)}<radialGradient id="${P.id}-lt" cx="0.5" cy="0.1" r="0.9"><stop offset="0" stop-color="#fff" stop-opacity="0.16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>`,
        `<rect width="${W}" height="${H}" fill="#D8D1C7"/><g filter="url(#${P.id}-sh)"><rect x="90" y="330" width="900" height="1080" rx="18" fill="#B58B5A"/></g><rect x="126" y="366" width="828" height="1008" fill="#17181A"/>`];
      for (let y = 366 + 42; y < 1374; y += 42) o.push(rule(126, y, 954, y, "#0D0E10", 4));
      o.push(`<rect x="126" y="366" width="828" height="1008" fill="url(#${P.id}-lt)"/>`);
      const ADV = 0.9, size = Math.min(124, Math.floor(740 / (Math.max(1, ...head.map((l) => l.length)) * ADV))), rows = Math.max(3, Math.round(size * 1.3 / 42)), lh = rows * 42;
      let y = 366 + 42 * Math.round((1008 - head.length * lh) / 2 / 42) + lh - 14, n = 0;
      if (P.text.kicker) o.push(txt(540, y - lh - 8, P.text.kicker, 52, "#F4F1EA", "grotesk", { caps: true, track: 0.12, weight: 600, extra: 'opacity="0.75"' }));
      head.forEach((ln, i) => {
        const up = ln.toUpperCase(), adv = size * ADV, x0 = 540 - (up.length * adv) / 2 + adv / 2;
        up.split("").forEach((ch, j) => { const at = P.at + n * 0.035; n++; if (ch !== " " && t >= at) o.push(txt(x0 + j * adv, y + i * lh, ch, size, "#F4F1EA", "grotesk", { weight: 700, track: 0 })); });
      });
      const end = P.at + n * 0.035;
      if (t >= end) o.push(`<rect x="${(540 - 190).toFixed(0)}" y="${(y + (head.length - 1) * lh + 30).toFixed(0)}" width="${(380 * I.prog(t, end, 0.25, "out")).toFixed(0)}" height="16" rx="3" fill="${A}"/>`);
      if (P.text.sub && t >= end + 0.2) o.push(txt(540, y + (head.length - 1) * lh + 30 + 42 * 2 + 20, P.text.sub, 54, "#F4F1EA", "grotesk", { caps: true, track: 0.1, weight: 600, extra: `opacity="${(0.8 * I.prog(t, end + 0.2, 0.2)).toFixed(2)}"` }));
      return o.join("");
    },
  };

  const NAMES = { house: "House", ledger: "Ledger paper", window: "Shop window at dusk", notes: "Wall of sticky notes", receipt: "Receipt printing", blueprint: "Blueprint",
    chalk: "Chalk menu", paper: "Cut-paper stage", stamp: "Rubber stamps on kraft", thread: "Message thread", map: "Hand-drawn town map", calendar: "Desk calendar", board: "Letter-board sign" };
  window.Looks = {
    list: Object.keys(LOOKS), names: NAMES,
    // the whole frame for one look at scene time t; an unknown look is drawn as the house look, never as nothing
    draw(slug, t, P) { return (LOOKS[slug] || LOOKS.house)(t, { ...P, text: P.text || {} }, P.accent || I.ULTRA); },
  };
})();

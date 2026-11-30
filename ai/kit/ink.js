/* Okuma ink kit (toon-render/ai/kit, the source of truth for AI reels): boiling hand-drawn line, keyed moods, the business-owner rig.
   Everything is a pure function of time t (seconds, scene-local), so any frame renders on its own. */
(function () {
  const INK = "#F1EFEA", BLACK = "#0B0C0F", STEEL = "#A7ABB3", ULTRA = "#3B5BFF", DEEP = "#2236B8";

  function rng(seed) {                                   // mulberry32
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const tick = (t) => Math.floor(t * 12);                 // the line redraws 12 times a second

  function jitter(pts, seed, amp) {
    const r = rng(seed);
    return pts.map(([x, y]) => [x + (r() - 0.5) * 2 * amp, y + (r() - 0.5) * 2 * amp]);
  }
  // Catmull-Rom through the points -> cubic path
  function smooth(pts, closed) {
    const n = pts.length;
    if (n < 2) return "";
    const P = (i) => closed ? pts[(i + n) % n] : pts[Math.max(0, Math.min(n - 1, i))];
    let d = `M${pts[0][0].toFixed(1)},${pts[0][1].toFixed(1)}`;
    const segs = closed ? n : n - 1;
    for (let i = 0; i < segs; i++) {
      const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2);
      const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
      const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
      d += `C${c1[0].toFixed(1)},${c1[1].toFixed(1)} ${c2[0].toFixed(1)},${c2[1].toFixed(1)} ${p2[0].toFixed(1)},${p2[1].toFixed(1)}`;
    }
    return closed ? d + "Z" : d;
  }
  function ellipse(cx, cy, rx, ry, n = 18, a0 = 0, a1 = Math.PI * 2) {
    const out = [], full = Math.abs(a1 - a0 - Math.PI * 2) < 1e-6;
    const m = full ? n : n + 1;
    for (let i = 0; i < m; i++) {
      const a = a0 + (a1 - a0) * (i / n);
      out.push([cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]);
    }
    return out;
  }
  function line(x1, y1, x2, y2, n = 4) {
    const out = [];
    for (let i = 0; i <= n; i++) out.push([x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n]);
    return out;
  }
  function rect(x, y, w, h, per = 4) {                  // sampled along the edges so it can wobble
    const out = [];
    const edge = (ax, ay, bx, by) => { for (let i = 0; i < per; i++) out.push([ax + (bx - ax) * i / per, ay + (by - ay) * i / per]); };
    edge(x, y, x + w, y); edge(x + w, y, x + w, y + h); edge(x + w, y + h, x, y + h); edge(x, y + h, x, y);
    return out;
  }
  // a hand-drawn rectangle: straight-ish sides that still boil (polyline, not smoothed into a blob)
  function poly(pts, closed) {
    let d = `M${pts[0][0].toFixed(1)},${pts[0][1].toFixed(1)}`;
    for (let i = 1; i < pts.length; i++) d += `L${pts[i][0].toFixed(1)},${pts[i][1].toFixed(1)}`;
    return closed ? d + "Z" : d;
  }

  // --- keyed values -------------------------------------------------------------------------------------------
  const eases = {
    linear: (x) => x,
    out: (x) => 1 - Math.pow(1 - x, 3),
    expo: (x) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * x)),
    inout: (x) => (x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2),
    in: (x) => x * x * x,
    back: (x) => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
  };
  // keys: [[t, {param: value}, dur = 0.3, ease = "out"], ...]; each key eases from where the previous one left off
  function keyed(keys, t, base) {
    const v = Object.assign({}, base);
    for (const [kt, val, dur = 0.3, ez = "out"] of keys) {
      if (t < kt) break;
      const k = eases[ez](Math.min(1, (t - kt) / Math.max(1e-3, dur)));
      for (const p in val) v[p] = (v[p] ?? 0) + (val[p] - (v[p] ?? 0)) * k;
    }
    return v;
  }
  // a damped spring 0 -> 1 (closed form, so any frame stands alone)
  function spring(t, freq = 1.8, damp = 6) {
    if (t <= 0) return 0;
    return 1 - Math.exp(-damp * t) * Math.cos(freq * Math.PI * 2 * t);
  }
  // a "take": anticipation squash before a mood change, overshoot after, settle
  function take(t, at) {
    const d = t - at;
    if (d < -0.12 || d > 0.6) return 0;
    if (d < 0) return -0.05 * Math.sin(((d + 0.12) / 0.12) * Math.PI / 2);
    return 0.06 * Math.exp(-d * 7) * Math.cos(d * 16) - 0.05 * Math.exp(-d * 30);
  }
  // a decaying shake: returns [x, y] offset
  function shake(t, at, amp = 14, decay = 9, hz = 22) {
    const d = t - at;
    if (d < 0 || d > 1.2) return [0, 0];
    const e = amp * Math.exp(-d * decay);
    return [e * Math.sin(d * hz * 6.283), e * 0.7 * Math.cos(d * hz * 5.1 + 1.3)];
  }

  const MOODS = {
    neutral:   { brow: 0,    worry: 0,   smile: 0.15, open: 0,    wave: 0, eyeClose: 0, eyeWide: 1,   sweat: 0, hair: 0 },
    stressed:  { brow: 0.1,  worry: 1,   smile: -0.5, open: 0.15, wave: 1, eyeClose: 0, eyeWide: 1.15, sweat: 1, hair: 0.5 },
    buried:    { brow: 0.3,  worry: 1.3, smile: -0.8, open: 0.55, wave: 0.6, eyeClose: 0, eyeWide: 1.45, sweat: 1, hair: 1 },
    relieved:  { brow: 0.2,  worry: 0.2, smile: 0.55, open: 0,    wave: 0, eyeClose: 1, eyeWide: 1,   sweat: 0, hair: 0.2 },
    curious:   { brow: 0.45, worry: -0.2, smile: 0.25, open: 0.12, wave: 0, eyeClose: 0, eyeWide: 1.2, sweat: 0, hair: 0 },
    delighted: { brow: 0.7,  worry: -0.4, smile: 1,   open: 0.75, wave: 0, eyeClose: 1, eyeWide: 1,   sweat: 0, hair: 0.3 },
    asleep:    { brow: -0.1, worry: 0,   smile: 0.05, open: 0.1, wave: 0, eyeClose: 1, eyeWide: 1,   sweat: 0, hair: 0.2, sleep: 1 },
    groggy:    { brow: 0.1,  worry: 0.6, smile: -0.3, open: 0,    wave: 0.3, eyeClose: 0, eyeWide: 0.8, sweat: 0, hair: 0.9, sleep: 0 },
  };

  // --- the owner rig --------------------------------------------------------------------------------------------
  // opts: { seed, moods: [[t, "mood"]...], pose: [[t,{...},dur,ease]...], blinkSeed }
  // pose params: x, y, s (scale), tilt (head deg), lean (body deg), lookX, lookY, aL1, aL2, aR1, aR2 (deg), point (0/1 R hand)
  function owner(opts) {
    const base = Object.assign({ x: 540, y: 1180, s: 1, tilt: 0, lean: 0, lookX: 0, lookY: 0,
      aL1: 8, aL2: 10, aR1: 8, aR2: 10, point: 0, squash: 0 }, opts.base || {});
    const moodKeys = (opts.moods || [[0, "neutral"]]).map(([t, m, d]) => [t, MOODS[m], d || 0.22, "out"]);
    const moodTimes = (opts.moods || []).slice(1).map(([t]) => t);
    const blinkR = rng(opts.blinkSeed || 7);
    const blinks = [];
    for (let b = 1.1 + blinkR() * 1.2; b < 60; b += 2.6 + blinkR() * 0.8) blinks.push(b);

    return function draw(t) {
      const P = keyed(opts.pose || [], t, base);
      const M = keyed(moodKeys, t, MOODS[(opts.moods || [[0, "neutral"]])[0][1]]);
      let sq = P.squash;
      for (const mt of moodTimes) sq += take(t, mt);
      const seed = tick(t) * 131 + (opts.seed || 1) * 977;
      let k = 0;
      const J = (pts, amp = 1.8) => jitter(pts, seed + (k++) * 17, amp);
      const S = (d, w = 7, fill = "none", extra = "") =>
        `<path d="${d}" fill="${fill}" stroke="${INK}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${extra}/>`;
      const out = [];

      // torso (behind the desk; origin = bottom centre)
      const torso = [[-170, 40], [-166, -140], [-128, -200], [-50, -222], [50, -222], [128, -200], [166, -140], [170, 40]];
      out.push(S(smooth(J(torso), false) + "Z", 7, BLACK));
      out.push(S(poly(J([[-50, -222], [0, -160], [50, -222]]), false)));                 // collar
      out.push(S(poly(J([[0, -160], [-16, -140], [0, -40], [16, -140]]), true), 6, INK, `fill-opacity="0.0"`));
      out.push(S(smooth(J([[-26, -222], [-24, -262]]), false)));                         // neck
      out.push(S(smooth(J([[26, -222], [24, -262]]), false)));

      // arms: an outlined tube (ink stroke under a black stroke), hand at the end
      function arm(side, a1, a2, pointing) {
        const sx = side * 138, sy = -180;
        const r1 = (a1 * side) * Math.PI / 180, r2 = ((a1 + a2) * side) * Math.PI / 180;
        const ex = sx + Math.sin(r1) * 118, ey = sy + Math.cos(r1) * 118;
        const hx = ex + Math.sin(r2) * 112, hy = ey + Math.cos(r2) * 112;
        const pts = J([[sx, sy], [ex, ey], [hx, hy]], 1.4);
        const d = poly(pts, false);
        out.push(`<path d="${d}" fill="none" stroke="${INK}" stroke-width="50" stroke-linecap="round" stroke-linejoin="round"/>`);
        out.push(`<path d="${d}" fill="none" stroke="${BLACK}" stroke-width="36" stroke-linecap="round" stroke-linejoin="round"/>`);
        const hp = pts[2];
        out.push(S(smooth(J(ellipse(hp[0], hp[1], 25, 23, 10), 1.2), true), 6, BLACK));
        if (pointing) {
          const fx = hp[0] + Math.sin(r2) * 46, fy = hp[1] + Math.cos(r2) * 46;
          out.push(`<path d="${poly(J([[hp[0], hp[1]], [fx, fy]], 1), false)}" stroke="${INK}" stroke-width="24" stroke-linecap="round"/>`);
          out.push(`<path d="${poly([[hp[0], hp[1]], [fx, fy]], false)}" stroke="${BLACK}" stroke-width="11" stroke-linecap="round"/>`);
        }
      }
      arm(-1, P.aL1, P.aL2, false);
      arm(1, P.aR1, P.aR2, P.point > 0.5);

      // head, tilted round the neck
      const hd = [];
      const hx = 0, hy = -352;
      hd.push(S(smooth(J(ellipse(hx, hy, 94, 104, 20)), true), 7, BLACK));
      // hair tuft: spikes along the crown, wilder when stressed
      const hair = [];
      for (let i = 0; i <= 9; i++) {
        const a = Math.PI * (1.12 + 0.76 * i / 9);
        const r = (i % 2 ? 112 + 14 * M.hair : 100);
        hair.push([hx + Math.cos(a) * r * 0.97, hy + Math.sin(a) * r]);
      }
      hd.push(S(smooth(J(hair, 2), false), 7));
      hd.push(S(smooth(J(ellipse(hx - 94, hy + 8, 14, 22, 8, Math.PI * 0.5, Math.PI * 1.5)), false), 6));   // ears
      hd.push(S(smooth(J(ellipse(hx + 94, hy + 8, 14, 22, 8, -Math.PI * 0.5, Math.PI * 0.5)), false), 6));
      // glasses
      const gy = hy - 4;
      hd.push(S(smooth(J(ellipse(hx - 40, gy, 30, 27, 12), 1.2), true), 6));
      hd.push(S(smooth(J(ellipse(hx + 40, gy, 30, 27, 12), 1.2), true), 6));
      hd.push(S(smooth(J([[hx - 10, gy - 4], [hx + 10, gy - 4]], 1), false), 5));
      // eyes: dots (with blink), or happy arcs when closed
      let blink = 0;
      for (const b of blinks) { const d = t - b; if (d > 0 && d < 0.14) blink = Math.sin(d / 0.14 * Math.PI); }
      for (const side of [-1, 1]) {
        const ex = hx + side * 40 + P.lookX * 8, ey = gy + P.lookY * 6;
        if ((M.sleep || 0) > 0.5) {
          hd.push(S(smooth(J([[ex - 13, ey + 2], [ex, ey + 4], [ex + 13, ey + 2]], 0.8), false), 6));
        } else if (M.eyeClose > 0.5) {
          hd.push(S(smooth(J(ellipse(ex, ey + 6, 13, 10, 6, Math.PI * 1.1, Math.PI * 1.9), 0.8), false), 6));
        } else {
          const r = 7.5 * M.eyeWide;
          const ry = r * (1 - 0.9 * blink);
          hd.push(`<ellipse cx="${ex.toFixed(1)}" cy="${ey.toFixed(1)}" rx="${r.toFixed(1)}" ry="${Math.max(1.2, ry).toFixed(1)}" fill="${INK}"/>`);
        }
      }
      // brows: raise (brow) and worry (inner ends up)
      for (const side of [-1, 1]) {
        const by = gy - 46 - M.brow * 14;
        const inner = [hx + side * 14, by - M.worry * 13], outer = [hx + side * 62, by + M.worry * 7 - M.brow * 2];
        hd.push(S(smooth(J([inner, [(inner[0] + outer[0]) / 2, (inner[1] + outer[1]) / 2 - 3], outer], 1), false), 7));
      }
      // mouth
      const my = hy + 62, mw = 34;
      const sm = M.smile * 20;
      if (M.open > 0.08) {
        const top = [], bot = [];
        for (let i = 0; i <= 6; i++) {
          const u = i / 6, x = hx - mw + 2 * mw * u, bow = Math.sin(u * Math.PI);
          top.push([x, my - sm * (1 - bow) * 0.4 + (M.wave ? Math.sin(u * 12) * 3 * M.wave : 0)]);
          bot.push([x, my + bow * (M.open * 34 + Math.max(0, sm) * 0.6) - sm * (1 - bow) * 0.4]);
        }
        hd.push(S(smooth(J(top.concat(bot.reverse()), 1.2), true), 6, BLACK));
      } else {
        const pts = [];
        for (let i = 0; i <= 6; i++) {
          const u = i / 6, x = hx - mw + 2 * mw * u;
          pts.push([x, my + Math.sin(u * Math.PI) * sm + (M.wave ? Math.sin(u * 14) * 5 * M.wave : 0)]);
        }
        hd.push(S(smooth(J(pts, 1), false), 7));
      }
      // sweat drops, dripping
      if (M.sweat > 0.05) {
        const dy = ((t * 40) % 50);
        const sx = hx + 112, syy = hy - 40 + dy;
        hd.push(`<g opacity="${M.sweat.toFixed(2)}">` + S(smooth(J([[sx, syy - 22], [sx + 10, syy - 2], [sx, syy + 8], [sx - 10, syy - 2]], 1), true), 5, BLACK) + "</g>");
      }
      const head = `<g transform="rotate(${P.tilt.toFixed(2)} 0 -262)">${hd.join("")}</g>`;

      const sx = 1 - sq * 0.6, sy = 1 + sq;
      return `<g transform="translate(${P.x.toFixed(1)} ${P.y.toFixed(1)}) rotate(${P.lean.toFixed(2)}) scale(${(P.s * sx).toFixed(4)} ${(P.s * sy).toFixed(4)})">${out.join("")}${head}</g>`;
    };
  }

  // --- props drawn in the same ink --------------------------------------------------------------------------------
  // a sheet of paper: off-white fill, dark text lines, boiling outline. (x,y) is the centre.
  function paper(t, seed, w, h, opts = {}) {
    const s = tick(t) * 53 + seed * 311;
    const pts = jitter(rect(-w / 2, -h / 2, w, h, 3), s, 1.6);
    let o = `<path d="${poly(pts, true)}" fill="${INK}" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/>`;
    const r = rng(seed * 7 + 3);
    const lines = opts.lines ?? Math.floor(h / 34);
    const top = -h / 2 + (opts.head ? 100 : 34);
    for (let i = 0; i < lines; i++) {
      const y = top + i * 26;
      if (y > h / 2 - 24) break;
      const len = (w - 60) * (0.55 + r() * 0.45);
      o += `<path d="${poly(jitter(line(-w / 2 + 30, y, -w / 2 + 30 + len, y, 3), s + i, 0.9), false)}" stroke="${BLACK}" stroke-width="7" stroke-linecap="round" opacity="0.8"/>`;
    }
    return o;
  }

  // the desk: everything below y is the desk front (captions sit on it)
  function desk(t, y = 1192) {
    const ds = tick(t) * 3 + 77;
    return `<rect x="-40" y="${y}" width="1160" height="${1960 - y}" fill="${BLACK}"/>` +
      `<path d="${poly(jitter(line(-20, y - 2, 1100, y - 2, 10), ds, 1.5), false)}" stroke="${INK}" stroke-width="7" stroke-linecap="round"/>` +
      `<path d="${poly(jitter(line(-20, y + 30, 1100, y + 30, 10), ds + 1, 1.5), false)}" stroke="${STEEL}" stroke-width="4" stroke-linecap="round"/>`;
  }
  // boiling grain, 5%
  function grain(t, id) {
    return `<defs><filter id="${id}" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="${tick(t) % 97}"/><feColorMatrix type="saturate" values="0"/></filter></defs>` +
      `<rect width="1080" height="1920" filter="url(#${id})" opacity="0.05"/>`;
  }
  // the Okuma mark's plates (mark units 0..100), bottom to top; never redesigned, only placed
  const PLATES = [
    [["10,63 46,52 82,63 46,74", "#C9CDD3"], ["10,63 46,74 46,83 10,72", "#8E939B"], ["46,74 82,63 82,72 46,83", "#A7ABB3"]],
    [["10,49 46,38 82,49 46,60", "#C9CDD3"], ["10,49 46,60 46,69 10,58", "#8E939B"], ["46,60 82,49 82,58 46,69", "#A7ABB3"]],
    [["20,33 56,22 92,33 56,44", "#3B5BFF"], ["20,33 56,44 56,53 20,42", "#2236B8"], ["56,44 92,33 92,42 56,53", "#2E4BE0"]],
  ];
  // one plate, drawn with its own top-face centre at (x, y), sc px per mark unit
  function plate(i, x, y, sc, rot = 0) {
    const cx = i === 2 ? 56 : 46, cy = i === 0 ? 63 : i === 1 ? 49 : 33;
    return `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${rot.toFixed(2)}) scale(${sc}) translate(${-cx} ${-cy})">` +
      PLATES[i].map(([p, c]) => `<polygon points="${p}" fill="${c}"/>`).join("") + `</g>`;
  }
  // the whole mark at its own layout, origin = mark (0,0)
  function mark(x, y, sc) {
    return `<g transform="translate(${x} ${y}) scale(${sc})">` +
      PLATES.flat().map(([p, c]) => `<polygon points="${p}" fill="${c}"/>`).join("") + `</g>`;
  }
  // a scene's clock: one paused timeline whose only tween calls draw(t) with scene time
  function scene(id, dur, draw) {
    const clock = { t: 0 };
    const tl = gsap.timeline({ paused: true });
    tl.to(clock, { t: dur, duration: dur, ease: "none", onUpdate: () => draw(clock.t) }, 0);
    draw(0);
    window.__timelines[id] = tl;
    return tl;
  }
  const clamp01 = (x) => Math.max(0, Math.min(1, x));
  // progress of a move: 0 before t0, eased 0..1 over dur
  const prog = (t, t0, dur, ez = "out") => eases[ez](clamp01((t - t0) / dur));
  const F = `font-family="Host Grotesk" font-weight="500"`;
  // SVG text with the brand tracking (-4%)
  function text(x, y, s, size, fill = INK, anchor = "start", extra = "") {
    return `<text x="${x}" y="${y}" ${F} font-size="${size}" letter-spacing="${(-0.04 * size).toFixed(1)}" fill="${fill}" text-anchor="${anchor}" ${extra}>${s}</text>`;
  }

  // a browser window holding a small business homepage; tag = the label plate on top
  // o: { url, head: [line1, line2], button, dated } (dated = a tired old site: grey block, "© 2019" footer)
  function browser(t, x, y, s, tag, tagW = 300, o2 = {}) {
    const k = tick(t) * 5 + 8;
    const url = o2.url || "yourbusiness.com", head = o2.head || ["Your business,", "online."], button = o2.button || "Book now";
    let o = `<path d="${smooth(jitter(rect(-380, -270, 760, 540, 6), k, 1.6), true)}" fill="${BLACK}" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/>`;
    o += `<path d="${poly(jitter(line(-380, -200, 380, -200, 6), k + 1, 1.2), false)}" stroke="${INK}" stroke-width="5"/>`;
    for (const cx of [-340, -308, -276]) o += `<circle cx="${cx}" cy="-235" r="9" fill="${INK}"/>`;
    o += `<path d="${poly(jitter(rect(-230, -256, 470, 42, 3), k + 2, 1), true)}" fill="none" stroke="${STEEL}" stroke-width="4"/>`;
    o += text(-212, -224, url, 28, STEEL);
    head.forEach((h, i) => { o += text(-330, -120 + i * 68, h, o2.dated ? 52 : 64, o2.dated ? STEEL : INK); });
    o += `<path d="${poly(jitter(rect(40, -150, 300, 300, 3), k + 3, 1.4), true)}" fill="${o2.dated ? "#4A4D55" : ULTRA}"/>`;
    o += `<path d="${smooth(jitter([[70, 120], [150, 30], [210, 90], [260, 40], [320, 120]], k + 4, 1.6), false)}" fill="none" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>`;
    o += `<circle cx="270" cy="-80" r="26" fill="${INK}"/>`;
    o += `<path d="${poly(jitter(rect(-330, 40, 240, 64, 3), k + 5, 1), true)}" fill="${o2.dated ? STEEL : INK}"/>`;
    o += text(-210, 84, button, 30, BLACK, "middle");
    o += `<path d="${poly(jitter(line(-330, 170, 330, 170, 5), k + 6, 1), false)}" stroke="${STEEL}" stroke-width="7" stroke-linecap="round"/>`;
    if (o2.dated) o += text(-330, 232, "© 2019", 34, STEEL);
    else o += `<path d="${poly(jitter(line(-330, 210, 120, 210, 4), k + 7, 1), false)}" stroke="${STEEL}" stroke-width="7" stroke-linecap="round"/>`;
    if (tag) {                                             // the tag on an ultramarine plate
      o += `<g transform="translate(170 -292) rotate(-4)"><rect x="${-tagW / 2}" y="-44" width="${tagW}" height="88" fill="${DEEP}" transform="translate(0 10)"/><rect x="${-tagW / 2}" y="-44" width="${tagW}" height="88" fill="${ULTRA}"/>`;
      o += text(0, 16, tag, 46, INK, "middle") + `</g>`;
    }
    return `<g transform="translate(${x} ${y}) scale(${s})">${o}</g>`;
  }



  // a smartphone (centre x,y): label lines on the screen, ring arcs while it buzzes
  function phone(t, x, y, rot, buzz, lines = ["Incoming", "call"], seed = 4) {
    const s = tick(t) * 7 + seed;
    let o = `<path d="${smooth(jitter(rect(-120, -230, 240, 460, 5), s, 1.6), true)}" fill="${BLACK}" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/>`;
    lines.forEach((l, i) => { o += text(0, -120 + i * 42, l, 36, INK, "middle"); });
    o += `<path d="${smooth(jitter(ellipse(0, 10, 50, 50, 12), s + 3, 1.4), true)}" fill="none" stroke="${INK}" stroke-width="6"/>`;
    o += `<path d="${smooth(jitter(ellipse(-60, 150, 32, 32, 10), s + 5, 1.2), true)}" fill="${INK}"/>`;
    o += `<path d="${smooth(jitter(ellipse(60, 150, 32, 32, 10), s + 6, 1.2), true)}" fill="none" stroke="${INK}" stroke-width="6"/>`;
    if (buzz > 0) for (const side of [-1, 1]) for (const r of [170, 215]) {
      const a0 = side > 0 ? -0.5 : Math.PI - 0.5, pts = ellipse(0, -40, r, r * 1.05, 6, a0, a0 + 1.0);
      o += `<path d="${smooth(jitter(pts, s + r + side, 2), false)}" fill="none" stroke="${INK}" stroke-width="7" stroke-linecap="round" opacity="${buzz}"/>`;
    }
    return `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${rot.toFixed(2)})">${o}</g>`;
  }
  // a chat bubble (top-left at 0,0 in its own group): mine = ultramarine on the right, theirs = off-white on the left
  function bubble(t, lines, mine, seed = 1, w = 560, fill = null) {
    const k = tick(t) * 5 + seed, h = 34 + lines.length * 52, f = fill || (mine ? ULTRA : INK), ink = f === INK ? BLACK : INK;
    let o = `<path d="${poly(jitter(rect(0, 0, w, h, 4), k, 1.2), true)}" fill="${f}" stroke="${f}" stroke-width="5" stroke-linejoin="round"/>`;
    o += `<path d="M${mine ? w - 40 : 40},${h - 2} L${mine ? w - 14 : 14},${h + 26} L${mine ? w - 80 : 80},${h - 2} Z" fill="${f}"/>`;
    lines.forEach((l, i) => { o += text(28, 62 + i * 52, l, 42, ink); });
    return o;
  }
  // small upright icons that stand on a plate or a desk; bottom centre at (0,0)
  function glyph(t, kind, seed = 0) {
    const k = tick(t) * 5 + seed * 19;
    const box = (x, y, w, h) => `<path d="${poly(jitter(rect(x, y, w, h, 3), k, 1.3), true)}" fill="${BLACK}" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>`;
    if (kind === "browser") return box(-90, -130, 180, 130) + `<path d="${poly(jitter(line(-90, -100, 90, -100, 3), k + 1, 1), false)}" stroke="${INK}" stroke-width="5"/><rect x="-70" y="-84" width="64" height="62" fill="${ULTRA}"/><path d="M8,-76 H70 M8,-54 H56 M8,-32 H64" stroke="${STEEL}" stroke-width="7" stroke-linecap="round"/>`;
    if (kind === "reel") return box(-44, -170, 88, 156) + `<path d="M-14,-116 L22,-92 L-14,-68 Z" fill="${INK}"/>`;
    if (kind === "chat") return box(-90, -140, 180, 110) + `<path d="M-50,-32 L-62,-6 L-24,-32 Z" fill="${INK}"/><circle cx="-40" cy="-85" r="10" fill="${INK}"/><circle cx="0" cy="-85" r="10" fill="${ULTRA}"/><circle cx="40" cy="-85" r="10" fill="${INK}"/>`;
    if (kind === "ad") return box(-80, -150, 160, 150) + `<rect x="-62" y="-132" width="124" height="70" fill="${ULTRA}"/><path d="M-62,-42 H40 M-62,-18 H10" stroke="${STEEL}" stroke-width="8" stroke-linecap="round"/>`;
    let o = box(-80, -140, 160, 140) + `<path d="${poly(jitter(line(-80, -108, 80, -108, 3), k + 2, 1), false)}" stroke="${INK}" stroke-width="5"/>`;
    for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++)
      o += `<rect x="${-62 + c * 34}" y="${-94 + r * 30}" width="20" height="18" fill="${r === 1 && c === 2 ? ULTRA : STEEL}"/>`;
    return o;                                              // calendar
  }

  window.Ink = { INK, BLACK, STEEL, ULTRA, DEEP, rng, tick, jitter, smooth, ellipse, line, rect, poly, keyed, eases,
    spring, take, shake, owner, paper, MOODS, desk, grain, plate, mark, scene, clamp01, prog, text, F, browser, phone, bubble, glyph };
})();

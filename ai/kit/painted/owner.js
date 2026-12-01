// owner.js: our own figure, painted. The business owner of the Okuma reels (round glasses, spiky hair, a suit and a
// tie in the one accent), drawn with the brush engine's paint() and inkLine(). Ours: written 2026-12-01 from the
// proportions of the inked owner in ai/kit/ink.js; nothing here comes from another kit's character.
//
//   owner(x, y, s, o)   feet of the torso at (x, y), s = scale (1 = about 600 px tall), o:
//     asleep   0..1   head down on the desk, eyes shut
//     worry    0..1   brows up in the middle, mouth turned down
//     smile    0..1
//     look     -1..1  where the eyes point
//     armL, armR      hand positions relative to the shoulder, in the figure's units: [dx, dy]
//     key             a word that keeps this figure's boil apart from another's
const OWN = { suit: '#2F3C7A', suitDk: '#1F2550', skin: '#F2D3B8', skinDk: '#D9A98A', shirt: '#FFF5E2', hair: '#2B2233', accent: '#3B5BFF' };

function owner(x, y, s = 1, o = {}) {
  const a = clamp(o.asleep || 0), worry = clamp(o.worry || 0), smile = clamp(o.smile || 0), look = o.look || 0, key = o.key || 'owner';
  push(); translate(x, y); scale(s);
  // arms behind the body: one tapered ribbon each, shoulder to hand
  const arm = (side, hand) => {
    const sx = side * 138, sy = -180, hx = sx + hand[0], hy = sy + hand[1];
    boilSeed(key + 'arm' + side);
    paint(ribbon(through([[sx, sy], [(sx + hx) / 2 + side * 34, (sy + hy) / 2 + 26], [hx, hy]]), 44, 34), { wash: OWN.suit, ink: PAL.ink, sw: 1.3, curv: .4 });
    paint(ellPts(hx, hy, 30, 26, 14, 1.5), { wash: OWN.skin, ink: PAL.ink, sw: 1.1 });
  };
  arm(-1, o.armL || [-30, 170]);
  arm(1, o.armR || [30, 170]);
  // the suit: one outline
  boilSeed(key + 'torso');
  paint([[-170, 40], [-166, -140], [-128, -200], [-50, -222], [50, -222], [128, -200], [166, -140], [170, 40]].map(([px, py]) => [px + jit(1.5), py + jit(1.5)]),
        { wash: OWN.suit, ink: PAL.ink, sw: 1.5, curv: .25, hatch: { d: 26, a: .9, o: { rand: .5 }, b: 'HB', c: OWN.suitDk, w: .7 } });
  paint([[-34, -222], [0, -150], [34, -222]], { wash: OWN.shirt, ink: PAL.ink, sw: 1 });
  paint([[-14, -200], [0, -214], [14, -200], [10, -120], [0, -100], [-10, -120]], { wash: OWN.accent, ink: PAL.ink, sw: 1 });     // the tie: the one accent
  // the head: nods down and tilts when he sleeps
  push(); translate(0, -262 + a * 150); rotate(a * .55); translate(a * 60, 0);
  boilSeed(key + 'head');
  paint(ellPts(-98, -86, 16, 22, 10, 1), { wash: OWN.skinDk, ink: PAL.ink, sw: 1 });
  paint(ellPts(98, -86, 16, 22, 10, 1), { wash: OWN.skinDk, ink: PAL.ink, sw: 1 });
  paint(ellPts(0, -90, 100, 108, 30, 1.5), { wash: OWN.skin, ink: PAL.ink, sw: 1.5 });
  const hair = [];                                              // spiky hair: one zigzag outline over the crown
  for (let i = 0; i <= 10; i++) { const ang = Math.PI * (1.1 + .8 * i / 10), r = i % 2 ? 132 : 100; hair.push([Math.cos(ang) * r + jit(2), -90 + Math.sin(ang) * r * 1.02 + jit(2)]); }
  for (let i = 10; i >= 0; i--) { const ang = Math.PI * (1.1 + .8 * i / 10); hair.push([Math.cos(ang) * 96, -84 + Math.sin(ang) * 100]); }
  paint(hair, { wash: OWN.hair, ink: PAL.ink, sw: 1.1 });
  boilSeed(key + 'face');
  for (const side of [-1, 1]) {
    const ex = side * 40, ey = -94;
    paint(ellPts(ex, ey, 31, 31, 18, .8), { wash: '#FFFDF6', washOp: 150, ink: PAL.ink, sw: 1.5 });                               // glasses
    if (a > .5) inkLine(through([[ex - 15, ey + 2], [ex, ey + 9], [ex + 15, ey + 2]]), 1.3);                                          // shut
    else paint(ellPts(ex + look * 8, ey + 1, 7.5, 7.5 + worry * 2, 10), { wash: PAL.ink, ink: null });
    const by = ey - 46 - worry * 6;
    inkLine([[ex - side * 24, by - worry * 14 * 1], [ex + side * 24, by + worry * 9]], 1.6);                                          // brow
  }
  inkLine([[-9, -94], [9, -94]], 1.4);
  const my = -28, mw = 30, bend = smile * 16 - worry * 14;
  inkLine(through([[-mw, my - bend * .3], [0, my + bend], [mw, my - bend * .3]]), 1.7);
  pop();
  pop();
  boilSeed(key + 'after');
}

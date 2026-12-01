// story.js: the painted story the reel's `painted` scene plays. Ours, written 2026-12-01.
// "The late message": night, the owner asleep at his desk, a message lights his phone; a brush wipe; morning, he
// reads it, too late. Two shots, both pure functions of the time. Times come from the reel (STORY.cues, in scene
// seconds): ping (the message arrives), morning (the cut), reply (he picks the phone up).
// The lower third of the frame is always dark (the front of the desk), because the reel's captions sit there in
// light type.
const S = window.STORY || {}, CUE = Object.assign({ ping: 2, morning: 5, reply: 6.2 }, S.cues || {}), SDUR = S.dur || 9;
const DESK = 1120, WX = 250, WY = 250, WW = 580, WH = 520;      // the desk's top edge; the window

function room(t, day) {
  // the wall, the window with its sky, the desk and its dark front
  boilSeed('wall');
  paint(rectPts(-40, -40, W + 80, DESK + 60), { wash: day ? '#F3E3C2' : '#232A4D', ink: null });
  boilSeed('window');
  if (S.wet !== false) paint(rrPts(WX, WY, WW, WH, 26, 3), { fill: day ? PAL.sky : '#0E1230', fillOp: day ? 150 : 210, bleed: .12, tex: .5, ink: null });   // the one watercolour fill
  else paint(rrPts(WX, WY, WW, WH, 26, 3), { wash: day ? PAL.sky : '#0E1230', ink: null });
  if (day) {
    const up = ease(seg(t, CUE.morning, CUE.morning + 2.5));
    glow(WX + 400, WY + 330 - up * 150, 300, '#FFD27A', .8);
    paint(ellPts(WX + 400, WY + 330 - up * 150, 74, 74, 24, 2), { wash: PAL.ochre, ink: null });
  } else {
    paint(ellPts(WX + 400, WY + 150, 62, 62, 24, 2), { wash: PAL.cream, ink: null });
    paint(ellPts(WX + 428, WY + 132, 54, 54, 24, 2), { wash: '#0E1230', ink: null });                 // a crescent
    for (let i = 0; i < 9; i++) { const sx = WX + 50 + hash(i * 3.1) * (WW - 100), sy = WY + 40 + hash(i * 7.7) * (WH - 220), tw = .5 + .5 * wob(t, .4, hash(i));
      paint(starPts(sx, sy, 7 + 5 * tw, .4, 4), { wash: PAL.cream, washOp: 150 + 100 * tw, ink: null }); }
  }
  boilSeed('frame');
  paint(rrPts(WX, WY, WW, WH, 26, 3), { ink: PAL.ink, sw: 2.2 });
  inkLine([[WX + WW / 2, WY + 6], [WX + WW / 2, WY + WH - 6]], 1.8);
  inkLine([[WX + 6, WY + WH / 2], [WX + WW - 6, WY + WH / 2]], 1.8);
  inkLine([[WX - 40, WY + WH + 14], [WX + WW + 40, WY + WH + 14]], 2.4);
}

function desk(day) {
  boilSeed('desk');
  paint(rectPts(-40, DESK, W + 80, 60, 2), { wash: day ? '#8A5A32' : '#4A3526', ink: PAL.ink, sw: 1.6 });
  paint(rectPts(-40, DESK + 58, W + 80, H - DESK, 0), { wash: '#17141F', ink: null });                  // the dark front: the captions read on it
}

function phone(px, py, lit, rot) {
  boilSeed('phone');
  push(); translate(px, py); rotate(rot);
  if (lit > .02) glow(0, -10, 150 + 40 * lit, '#6C86FF', .9 * lit);
  paint(rrPts(-34, -60, 68, 120, 12, 1), { wash: '#17141F', ink: PAL.ink, sw: 1.3 });
  paint(rrPts(-27, -50, 54, 96, 6, 1), { wash: lit > .02 ? OWN.accent : '#2A2733', washOp: 255, ink: null });
  pop();
}

function bubble(bx, by, k) {                                    // the message itself: a small accent bubble that springs up
  if (k <= 0) return;
  boilSeed('bubble');
  push(); translate(bx, by - 90 * easeOut(k)); scale(backOut(k));
  paint([[-70, -40], [70, -40], [70, 30], [-10, 30], [-34, 62], [-30, 30], [-70, 30]], { wash: OWN.accent, ink: PAL.ink, sw: 1.4, curv: .15 });
  for (const dx of [-30, 0, 30]) paint(ellPts(dx, -6, 8, 8, 10), { wash: PAL.cream, ink: null });
  pop();
}

function shotNight(t, lt, dur) {
  room(t, false);
  const lit = t < CUE.ping ? 0 : clamp(.75 + .25 * Math.cos((t - CUE.ping) * 9) * Math.exp(-(t - CUE.ping) * 1.2) + spring(t, CUE.ping, 5, 16) * .3);
  glow(540, DESK - 200, 420, '#3B4A9A', .35);
  owner(500, DESK + 30, 1.05, { asleep: 1, armL: [40, 205], armR: [-60, 215], key: 'n' });
  desk(false);
  phone(820, DESK - 40 + spring(t, CUE.ping, 7, 30) * 8, lit, -.2 + spring(t, CUE.ping, 6, 24) * .12);
  bubble(820, DESK - 150, seg(t, CUE.ping + .1, CUE.ping + .5));
  if (lt > dur - .3) brushWipe((lt - (dur - .3)) / .6, ['#1F2550', OWN.accent]);
}

function shotMorning(t, lt, dur) {
  room(t, true);
  const up = ease(seg(t, CUE.reply - .35, CUE.reply)), wr = ease(seg(t, CUE.reply - .1, CUE.reply + .5));
  owner(500, DESK + 30, 1.05, { asleep: 1 - ease(seg(lt, .25, .9)), worry: wr, look: up * .9, armL: [40, 205], armR: [lerp(-60, 60, up), lerp(215, 40, up)], key: 'm' });
  desk(true);
  phone(lerp(820, 500 + 138 + 62, up), lerp(DESK - 40, DESK + 30 - 180 * 1.05 + 40 * 1.05 - 20, up), .8, lerp(-.2, .1, up));
  if (lt < .3) brushWipe(.5 + lt / .6, ['#1F2550', OWN.accent]);
}

shots([[0, shotNight], [CUE.morning, shotMorning]]);

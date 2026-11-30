# Toon style: hand-inked cartoon cels, drawn in code

Source: the "TOON Guide" prompt (shared free by @treyscalez on X), adapted for Okuma Works 2026-11-30.
The style is fixed. Only the story, cast, sets and palette change per video.

## Rules that never change

- **Drawn in code.** `kit.py` primitives only: no image or video generators, no stock art, no photos.
- **Original cast every story.** Never copy a character from a reference or another channel. Historical figures
  as caricatures are fine. **Never draw a real living person.** Never reuse a cast or set from a previous story.
- **Line:** dip-pen ink 3–5 px at 1080 wide, swelling and tapering, slight wobble. Ink `#170b08`; the finest
  strokes `#4d140a`, slightly see-through. Never thick even sticker outlines, never SVG strokes.
- **Colour:** flat fills, no gradients on characters, palette locked at the top of the scene file (brand: see below).
  Skin gets one darker and one lighter tone.
- **Cast:** caricature, not anatomy. Big lumpy head, small crowded features, one feature you'd know from across a room.
  Vary builds. Age and weight drawn as structure (jowls, folds, bags). Hooded eyes, lilac whites, thick lash line.
- **Texture:** ticks, dots and dash rows. Never long hatching. Real pattern on cloth (plaid, brocade, florals).
- **Hands:** padded fingers, knuckle creases, short dark nail that stops at the fingertip; one hand lit, one in shade.
- **Sets:** in depth layers (sky, back, mid, front) for parallax. Two flat light tones split by hard diagonals.
  Day: pale blue sky, warm light, blue-violet shade. Night: pink/salmon light, cobalt shade, pale moon.
  One sparkle on any lamp, coin or blade. Blur the set behind close-ups.
- **Props:** every noun in the script is drawn. Never a word standing in for a thing.
- **Expressions:** at least neutral, blink, anger, smug/joy and shock per lead. Open mouths fully drawn (lip rim,
  interior, tongue, teeth one by one); the jaw really drops.
- **Finish:** `render.Finish` on every composed frame; captions burned on after it.

## Story and pace (from the guide's structure)

- One true story with a twist. Open mid-moment in present tense. ~3.5 words/s (60 s ≈ 210 words).
- **Every fact checked and saved in `sources/`, or it is cut.** Tell Matteo what couldn't be confirmed.
- Shots cycle close-up → wide → prop insert → reaction; never the same framing twice in a row; a second
  character reacting in at least a quarter of shots. The picture changes about every 2.3 s; something moves in 95%
  of frames. The camera never sits still; location changes use a 4–6 frame zoom/blur whip.
- Captions (brand: see below), lower middle, 1–3 words, timed to the voice; each chunk arrives dim for 3 frames.
  Keep them off faces and hands.
- Sound: the video step muxes with `sfx.mux` (`toon/sfx.py`): the shared CC0 Kenney set in `ai/kit/sfx`, about
  12 LU under the voice, on the natural hits (a swoosh on every location whip, a whoosh as the CTA card arrives, a
  thud on the keyword). Story-specific hits (a box dropping, a door, a coin) go in `render.json` `sfx_cues`; keep them
  sparse. The relay adds the music bed afterwards (`music/mix.py`).

## Okuma brand layer (Matteo, 2026-11-30): `brand.py`

The cel style stays; it moves onto the Okuma stage. Reference build: `scenes/test_wrigley.py` (the warm, classic
look is kept in `scenes/test_wrigley_classic.py` for comparison only).
- **Palette:** studio black grounds and large areas; ultramarine (`brand.ULTRA`) is the one blue (clothes, light,
  shadows); off-white and steel for pale tones; ONE light colour per story from `brand.LIGHTS` (props, lamps,
  windows, the light pool behind the lead); one warm skin with an ultramarine-leaning shade. No red.
- **Night lighting** by default: lit surfaces warm, shadows deep ultramarine, the light colour pooling behind the lead.
- **Ink:** `kit.set_ink(brand.INK, brand.FINE)` (studio black, finest strokes deep ultramarine).
- **Finish:** `Finish(lift=(13, 14, 19), tint=(0.99, 1.0, 1.02))` (blacks to studio black, neutral tone).
- **Captions:** `brand.caption` (Host Grotesk 500, -4% tracking, off-white; `*word*` in ultramarine text #7C90FF).
- **Logo bug** top-left on every frame (`brand.logo_bug`); **end card** `brand.endcard()` after every story.

## Okuma Works rules on top

- Stories about business (attention, speed, giving value first, a founder's turn). Never a current client's
  competitors. Never a client, never a client's story without written OK.
- The last line lands the point and hands over to the Okuma end card (front door: first version in 48 hours,
  before you pay; okumaworks.com). Never promise a phone call-back.
- Voice: ElevenLabs "Matteo v4" only (`tools/vo.py`). Until it exists: captions only, zero credits.
- Nothing posts without Matteo's Approve at the HQ door.

## Gotchas learned

- Paint semi-transparent or clipped shapes inside their bounding box (`Part._paint`); full-canvas masks made the
  first test take 4.5 minutes to draw instead of 18 s.
- A held prop must stay inside every framing the shot list uses; check the contact sheet before rendering.
- Tests never go on the board: okuma-clock's `targets()` treats an empty list as ig+fb, so an approved test posts.

# Sound effects (CC0)

All eight files are CC0 1.0 (public domain dedication, full text in `LICENSE-CC0.txt`): no credit required, free for
commercial use. They come from [Kenney](https://kenney.nl/)'s Interface Sounds, UI Audio, Impact Sounds and Casino
Audio packs, taken unchanged (renamed only) from the copies in
[krisyangdev/motionboard](https://github.com/krisyangdev/motionboard) at commit
`e21ccad14e1ab24a3d2d9de6e816191cd5020bc2`, `skills/motionboard/film/sfx/`, whose `CREDITS.md` records them as CC0.

Levels: `sfx.json` (shared by `ai/build.py` and `toon/sfx.py`) sets each sound's gain so its loudest 400 ms sits at
-34 LUFS, about 12 LU under the voice. Toon defaults: `swoosh` on a location whip, `whoosh` as the CTA card arrives,
`thud` on the keyword (`toon/sfx.py`).

| Here | motionboard file | Length | Default use in `ai/build.py` |
|---|---|---|---|
| `click.ogg` | `click-1.ogg` | 0.01 s | a tap (call: `tap`) |
| `tick.ogg` | `select.ogg` | 0.05 s | a clock mark (clock: `h24`, `h48`) |
| `pop.ogg` | `soft-1.ogg` | 0.18 s | a notification or pick-up (pile `phone` item, call `pick`, clock `work`) |
| `drop.ogg` | `drop.ogg` | 0.19 s | a card or plate landing (pile items, stack items, clock `plan`) |
| `whoosh.ogg` | `swipe.ogg` | 0.60 s | something sliding in or away (pile `punch` and `sweep`) |
| `swoosh.ogg` | `switch.ogg` | 0.30 s | a flip or strike-through (night `tomorrow`, zero `until`) |
| `thud.ogg` | `thud.ogg` | 0.54 s | a stamp or big reveal (pile `stamp` item, zero `nothing`, cta `hit`) |
| `ding.ogg` | `bell.ogg` | 1.48 s | a message arriving (night `ping`) |

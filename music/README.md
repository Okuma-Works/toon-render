# Music beds

Public-domain (CC0) tracks from FreePD.com, taken from the Internet Archive mirror `archive.org/details/freepd`
(FreePD itself closed). `fetch.py` cut 70 s from each, starting where the track is already in full swing, and
normalised them to -18 LUFS. `library.json` lists each bed, its source file and its low-frequency share. Beds heavy
under 150 Hz (over 0.35) were dropped because they play as nothing on a phone speaker.

- `ai/`: modern, light tracks for the AI reels. `toon/`: ragtime and comedy for the old-cartoon toons.
- `mix.py <out.mp4> <id>`: the relay runs it after every render. It picks a bed by kind and reel number, so
  consecutive reels rotate, and ducks it ~13 dB under the voice. The loudness gate then sets the post to -14 LUFS.
- Nobody has listened to these. The tracks were picked by category, tempo and spectrum. To drop one, delete its
  file and its entry in library.json.

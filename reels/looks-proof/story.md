# looks-proof: one frame of every look

Not a reel for posting: a proof. Thirteen `look` scenes, one per look of the library (kit/looks.js), five beats
each on the "Motions" bed, so every look can be seen, checked strictly and measured. The words are from the offer's
claims list or plainly dramatised; nothing here is a script the lab assigned.

    python -P music/beats.py words reels/looks-proof && python -P ai/build.py reels/looks-proof
    gh workflow run render-ai.yml -R Okuma-Works/toon-render --ref <branch> -f reel=looks-proof -f sample=true

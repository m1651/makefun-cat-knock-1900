# The Cat Clearly Did Not Knock Over That Mug

[![make.fun competition](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)
[![make.fun rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/m1651/makefun-cat-knock-1900/rank.svg)](https://make.fun/leaderboard)
[![make.fun reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/m1651/makefun-cat-knock-1900/reward.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)

One square picture of a house cat sitting calmly beside a freshly
knocked-over coffee mug, acting completely innocent.

`main.py` draws the scene with nothing but the Python standard library:
a small scanline rasterizer (polygons, ellipses, capsules, a stroke font)
renders at 2x, box-downsamples for anti-aliasing, and writes a
1024x1024 PNG to `/output/entry.png` with a hand-rolled PNG encoder.
No network, no input files, no third-party packages.

The gag: an orange tabby with huge eyes darting away from the crime,
raised brows, a small "o" mouth, a crooked halo slipping off one ear,
one paw raised to its chest in protest — with a coffee drip falling
from it. Beside it, the teal mug lies on its side still steaming,
coffee pouring into a glossy spill that carries a trail of paw prints
straight back to the cat, whose tail tip is dipped in the puddle.
A crooked picture frame and an empty coffee-ring stain complete the
scene, under a speech bubble that reads "WHO, ME?".

Run it the way the grader does:

    python3 -P -s main.py

It writes `/output/entry.png` (1024x1024, well under 1 MiB) in about
two seconds.

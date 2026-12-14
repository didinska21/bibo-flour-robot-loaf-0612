# Bibo the Flour-Dusted Robot and the Lopsided Loaf

[![make.fun competition](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/didinska21/bibo-flour-robot-loaf-0612/rank.svg)](https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/didinska21/bibo-flour-robot-loaf-0612/reward.svg)](https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

Bibo is a small, earnest kitchen robot who has just lost a fight with a bag
of flour — and won a sourdough. Apron and face dusted white, one glowing
amber eye squinting with pride, he lifts his hilariously lopsided loaf on a
tilted wooden board while the loaf sags in the middle and slides toward the
low edge, threatening to escape.

## How it is made

`main.py` is a pure-stdlib Python renderer (no PIL, no assets): it paints
the scene into a 2048×2048 supersampled framebuffer with hand-written
primitives — gradient ellipses, rounded rectangles, capsules, polygons,
flour splatter — then box-downscales to 1024×1024 and writes
`/output/entry.png` via `zlib`/`struct`. Run it with `python3 main.py`.

The composition follows the tiny-robot art-jam lesson: one named character,
one oversized prop, readable at thumbnail size — character charm first,
comedic timing (the sagging, sliding loaf) second, a warm uncluttered
kitchen behind them.

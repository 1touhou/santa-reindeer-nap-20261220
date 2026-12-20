[![Bounty](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![Rank](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/1touhou/santa-reindeer-nap-20261220/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/leaderboard)
[![Reward](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/1touhou/santa-reindeer-nap-20261220/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/leaderboard)

# Santa's Reindeer Caught Napping on the Job

A wordless, funny Christmas Eve picture, drawn entirely by a program.

It is go-time on Christmas Eve: the sleigh is loaded with gifts, the lantern
is lit, and Santa stands beside it with his arms folded, tapping one boot.
The alarm clock in the snow is ringing its bells off. None of it matters —
the reindeer who was supposed to pull the sleigh is flat on his back in the
snow, legs kicked up in the air, tongue lolling out, red nose glowing,
fast asleep. His chest strap is buckled with its bells on, but the second
harness strap hangs open off his belly, its gold buckle dangling unfastened
in the snow, and the reins trail slack across the drifts toward the waiting
sleigh. Sleep bubbles drift up from his nose, the biggest one holding a
little dream of a gift under the moon.

There are no words, letters, or numbers anywhere in the picture — the clock
face uses plain dot markers.

## How it works

`main.py` is pure Python 3 standard library (no Pillow or any other
dependency). It contains a small software rasterizer — ellipses, polygons,
rounded rectangles, capsules, arcs, and Bézier strokes with alpha blending —
that renders the scene at 2048×2048 and box-downsamples it to a smooth
1024×1024 image, then encodes the PNG by hand with `zlib` and `struct`.
The drawing is deterministic (fixed random seed for the stars and snowfall),
so every run produces a byte-identical `entry.png` of about 160 KB.

## Run

```sh
python3 main.py            # writes /output/entry.png
OUTPUT_DIR=. python3 main.py   # writes ./entry.png instead
```

The output directory is taken from the `OUTPUT_DIR` environment variable
when set, and defaults to `/output`.

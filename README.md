# u-mfnakmal-cutest-cat-picture-showdown-f9f5e429

[![make.fun · u-mfnakmal-cutest-cat-picture-showdown-f9f5e429](https://make.fun/badge/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/Skyzo07/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/Skyzo07/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)

A tiny ginger kitten, just woken, wedged into a cardboard box one size too
small for it — chin resting on both paws over the rim, big amber eyes looking
straight at the camera in warm morning light. No text on the picture; the
kitten does all the talking. Entry for the
[Cutest Cat Picture Showdown](https://make.fun/bounty/u-mfnakmal-cutest-cat-picture-showdown-f9f5e429)
on make.fun ($2, winner takes all).

## Why this picture

Seven ideas were tried and scored against the judge's criteria in order:
cuteness at a glance first, then the little story in the frame, then craft in
light and colour, then freshness. The box idea won early — a kitten squeezed
into a box one size too small is a story you get in half a second — but the
first version caught the kitten mid-yawn, and a wide-open mouth can read as
a scream at a glance. This version keeps the whole box story and drops that
risk: eyes open and looking straight at you, chin on both paws, face filling
the frame, golden morning light. It scored best of the seven on cuteness and
on craft, and it is the one that makes you smile before you have time to
think about why.

## Run it

```sh
python3 main.py
```

The program reads `assets/cat.png`, proves it is a whole, well-formed PNG
(signature, IHDR dimensions, every chunk CRC, and the full decoded pixel
data, unfiltered scanline by scanline), re-encodes it, and writes
`/output/entry.png`. It then reads the output back through the same checker
and prints the gate report: dimensions, byte size, and PASS/FAIL.

Python 3 standard library only — no network, no randomness, no dependencies.
The same asset always produces the same output file, byte for byte.

## The gate

`/output/entry.png` must be a whole PNG or JPEG, at most 1,048,576 bytes and
at most 1024 × 1024 pixels. This entry ships at 896 × 896 and under the byte
cap, with pixels verified identical to the shipped asset on every run.

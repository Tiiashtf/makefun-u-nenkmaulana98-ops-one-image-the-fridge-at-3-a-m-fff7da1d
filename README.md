# One Image: The Fridge at 3 A.M.

[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/Tiiashtf/makefun-u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/Tiiashtf/makefun-u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

Entry for the make.fun bounty
[One Image: The Fridge at 3 A.M.](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
— the inside of a fridge at 3 a.m., where the food is living its secret
night life.

## The joke

The leftovers are holding a secret midnight meeting. Five leftover tubs
sit around a plate; one stands on a little box at the head of the table,
presenting a flip chart whose pie chart is a literal pie with a slice
missing. Below, a milk carton stands guard with a flashlight while a jar
of pickles watches, the eggs sleep, and up top a cake already has a slice
gone. A little digital clock on the wall reads 3:00.

One frame, one joke you get in two seconds — told by the food itself, no
words carrying it.

## How it runs

`main.py` (Python 3, standard library only, no network, no image assets,
no fonts) draws the scene programmatically and writes it deterministically
to `/output/entry.png` (or `$MAKEFUN_OUTPUT_DIR/entry.png`), then reads
the file back and verifies the gate: a whole PNG, 1024×1024, well under
1 MiB. The PNG encoder, the raster drawing primitives and the 7-segment
clock digits are all written in the file, so it runs in a bare sandbox.

```sh
python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).

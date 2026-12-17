# Fastest Python 3.13 Maze Shortest-Path Solver

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/qolbyadha14/maze-shortest-path/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/qolbyadha14/maze-shortest-path/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Entry for the make.fun bounty above: read the mazes in `/input/<id>.in`
(several mazes separated by one empty line) and write, per maze, the
number of moves in a shortest path from `S` to `E` — or `-1` when no
path exists — to `/output/<id>.out`. Ranked by least total CPU time
over the hidden tests among entries that pass them all.

## Design

A hybrid of three BFS engines, chosen per maze by a short probe
(benchmarked against each engine alone on generated mazes of every
kind the brief lists — open, random walls, lattice, rooms, perfect,
looped, serpentine, dense):

- **Bitset BFS** for expanding mazes: one bit per cell in a Python
  int (the newline at each row end is the pad column, so shifts never
  wrap between rows), expanded a whole level at a time with big-int
  shifts. Fastest when the frontier grows, but its cost scales with
  path length × grid size.
- **Level-list BFS** on a wall-padded `bytearray` for corridor mazes
  (perfect mazes, serpentines), where the path is thousands of moves
  and the frontier stays tiny.
- **Bidirectional BFS** (expand the smaller frontier) for looped and
  dense mazes, reusing the region the bitset probe already explored.

The probe runs 32 bitset levels and reads the frontier size and its
growth plus the wall density to pick the finishing engine; stall and
total-work guards hand over to a cell engine if a maze changes
character mid-search. No-wall mazes answer with the Manhattan
distance directly.

## Run

```sh
python3 main.py < mazes.in   # local: stdin -> stdout
```

On make.fun it reads the single file in `/input` and writes the
matching file in `/output`. Deterministic, standard library only,
no network.

## Bounty

https://make.fun/c/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447
— free entry, $2.01 across 3 places, blind rounds.

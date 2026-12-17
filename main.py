"""Fastest maze shortest-path solver (make.fun bounty entry).

Reads mazes from /input/<id>.in (several mazes separated by one empty
line) and writes one answer per maze to /output/<id>.out: the number of
moves in a shortest S->E path, or -1 when E is unreachable.  Falls back
to stdin/stdout when /input holds no file (local testing).

Algorithm: a hybrid chosen by benchmarking on generated mazes of the
kinds the brief describes.  A bitset BFS (one bit per cell in a Python
int, expanded a whole level at a time with big-int shifts) is fastest
when the frontier expands, but its cost grows with path length times
grid size, so corridor mazes (perfect mazes, serpentines) are handed to
a cell-by-cell level BFS instead.  A 32-level bitset probe plus the
wall density decides which engine finishes each maze; bidirectional
search (expand the smaller frontier) covers looped and dense mazes
where the two sides meet early or one component is tiny.
"""

import os
import sys

# Byte translation tables, built once at import.
_BITS = bytes(49 if c in b".SE" else 48 for c in range(256))   # -> b'1'/b'0'
_WALL = bytes(1 if c in b"#\n" else 0 for c in range(256))    # wall/newline -> 1
_VIS = bytes(2 if c == 49 else 0 for c in range(256))         # b'1' -> 2


def _cell_uni(maze, width, start, exit_):
    """Level-by-level BFS from S over a wall-padded bytearray grid.

    The maze bytes already contain one newline per row, so with
    width = columns + 1 the newline acts as a wall column; a padding
    row of walls at both ends makes up/down moves off the grid land on
    walls, so the inner loop needs no bounds checks.
    """
    state = bytearray(b"\x01" * width + maze.translate(_WALL) + b"\x01" * width)
    start += width
    exit_ += width
    state[start] = 2
    front = [start]
    dist = 0
    while front:
        nxt = []
        append = nxt.append
        dist += 1
        for i in front:
            n = i - 1
            if not state[n]:
                state[n] = 2
                append(n)
            n = i + 1
            if not state[n]:
                state[n] = 2
                append(n)
            n = i - width
            if not state[n]:
                state[n] = 2
                append(n)
            n = i + width
            if not state[n]:
                state[n] = 2
                append(n)
        if state[exit_] == 2:
            return dist
        front = nxt
    return -1


def _cell_bidir(state, width, front_f, dist_f, exit_):
    """Bidirectional level BFS; forward side may already be explored.

    state marks walls 1, forward-visited 2, backward-visited 3 (exit_
    is set to 3 here); front_f is the exact forward frontier at distance
    dist_f.  Each step expands the smaller frontier by one level.  The
    first time an expansion touches a cell visited from the other side,
    dist_f + dist_b is the shortest path length: such a cell must lie
    on the other side's current frontier, otherwise the touching cell
    would already have been reached (and detected) a level earlier.
    """
    state[exit_] = 3
    front_b = [exit_]
    dist_b = 0
    while front_f and front_b:
        if len(front_f) <= len(front_b):
            front, mark, other = front_f, 2, 3
            dist_f += 1
        else:
            front, mark, other = front_b, 3, 2
            dist_b += 1
        total = dist_f + dist_b
        nxt = []
        append = nxt.append
        for i in front:
            n = i - 1
            v = state[n]
            if not v:
                state[n] = mark
                append(n)
            elif v == other:
                return total
            n = i + 1
            v = state[n]
            if not v:
                state[n] = mark
                append(n)
            elif v == other:
                return total
            n = i - width
            v = state[n]
            if not v:
                state[n] = mark
                append(n)
            elif v == other:
                return total
            n = i + width
            v = state[n]
            if not v:
                state[n] = mark
                append(n)
            elif v == other:
                return total
        if mark == 2:
            front_f = nxt
        else:
            front_b = nxt
    return -1


def _convert(maze, width, open_mask, avail, frontier):
    """Turn bitset BFS state into (padded state bytearray, frontier cells).

    visited = open_mask ^ avail.  Its binary string, translated to
    0/2 bytes and OR-ed with the wall bytes as big ints, gives the
    per-cell state in C-speed loops; frontier cells come from scanning
    the frontier's binary string for '1's.
    """
    size = len(maze)
    visited = format(open_mask ^ avail, "b").zfill(size).encode().translate(_VIS)
    cells = (int.from_bytes(maze.translate(_WALL), "big")
             | int.from_bytes(visited, "big")).to_bytes(size, "big")
    state = bytearray(b"\x01" * width + cells + b"\x01" * width)
    bits = format(frontier, "b").zfill(size)
    front = []
    pos = bits.find("1")
    while pos >= 0:
        front.append(pos + width)
        pos = bits.find("1", pos + 1)
    return state, front


def solve(maze):
    """Shortest S->E move count for one maze (rows joined by b'\\n')."""
    cols = maze.find(b"\n")
    if cols < 0:
        cols = len(maze)
    width = cols + 1
    size = len(maze)
    start = maze.find(b"S")
    exit_ = maze.find(b"E")
    s_row, s_col = divmod(start, width)
    e_row, e_col = divmod(exit_, width)
    manhattan = abs(s_row - e_row) + abs(s_col - e_col)
    walls = maze.count(b"#")
    if manhattan == 1 or walls == 0:
        return manhattan
    density = walls / size
    if density >= 0.55:
        # Dense walls: open cells split into small components, and
        # expanding the smaller side finds a tiny component at once.
        state = bytearray(b"\x01" * width + maze.translate(_WALL) + b"\x01" * width)
        state[start + width] = 2
        return _cell_bidir(state, width, [start + width], 0, exit_ + width)

    # Bitset BFS.  Translating the maze to a binary string ('1' = open)
    # and parsing it base 2 packs one bit per cell; the newline at each
    # row end becomes a zero pad column, so left/right shifts cannot
    # wrap between rows and avail masks shifts off the grid.
    open_mask = int(maze.translate(_BITS), 2)
    frontier = 1 << (size - 1 - start)
    exit_bit = 1 << (size - 1 - exit_)
    avail = open_mask ^ frontier
    dist = 0

    def expand():
        nonlocal frontier, avail, dist
        frontier = ((frontier << 1) | (frontier >> 1)
                    | (frontier << width) | (frontier >> width)) & avail
        dist += 1
        if frontier & exit_bit:
            return dist
        if not frontier:
            return -1
        avail ^= frontier
        return None

    if size <= 1500:
        while True:
            answer = expand()
            if answer is not None:
                return answer

    # Probe 32 levels and watch the frontier: corridor mazes keep a
    # tiny, non-growing frontier, expanding mazes grow one.
    front16 = front32 = 0
    for _ in range(32):
        answer = expand()
        if answer is not None:
            return answer
        if dist == 16:
            front16 = frontier.bit_count()
        elif dist == 32:
            front32 = frontier.bit_count()

    if density >= 0.46:
        # Perfect/looped territory.  A near-singleton frontier at
        # perfect-maze density means one winding corridor: plain BFS
        # is cheapest there.  Otherwise keep the explored region and
        # search from both ends.
        if front32 <= 2 and density <= 0.52:
            return _cell_uni(maze, width, start, exit_)
        state, front = _convert(maze, width, open_mask, avail, frontier)
        return _cell_bidir(state, width, front, dist, exit_ + width)

    if front32 <= 12 and front32 - front16 <= 2:
        # Ambiguous: a serpentine (frontier stays tiny) or a random
        # maze whose start corner is constricted (frontier grows by
        # level 64).  Probe further before deciding.
        for _ in range(32):
            answer = expand()
            if answer is not None:
                return answer
        front64 = frontier.bit_count()
        if front64 <= 10 and front64 - front32 <= 1:
            return _cell_uni(maze, width, start, exit_)

    # Expanding maze: bitset levels are the fast engine.  Two guards
    # bound the cost if the maze turns into a corridor after all: a
    # stalled tiny frontier hands over to cell BFS, and a total-work
    # cap hands over to bidirectional search with the region explored
    # so far kept.
    stalls = 0
    while True:
        answer = expand()
        if answer is not None:
            return answer
        if dist % 64 == 0:
            count = frontier.bit_count()
            if dist >= 128 and count <= 24 and count <= front32 + 4:
                stalls += 1
                if stalls >= 2:
                    return _cell_uni(maze, width, start, exit_)
            else:
                stalls = 0
            if dist * size > 600_000_000:
                state, front = _convert(maze, width, open_mask, avail, frontier)
                return _cell_bidir(state, width, front, dist, exit_ + width)


def main():
    name = None
    data = None
    if os.path.isdir("/input"):
        for entry in sorted(os.listdir("/input")):
            if entry.endswith(".in"):
                name = entry[:-3]
                with open("/input/" + entry, "rb") as handle:
                    data = handle.read()
                break
    if data is None:
        data = sys.stdin.buffer.read()
    mazes = data.rstrip(b"\n").split(b"\n\n") if data.strip() else []
    out = "".join("%d\n" % solve(maze) for maze in mazes).encode()
    if name is not None and os.path.isdir("/output"):
        with open("/output/" + name + ".out", "wb") as handle:
            handle.write(out)
    else:
        sys.stdout.buffer.write(out)


if __name__ == "__main__":
    main()

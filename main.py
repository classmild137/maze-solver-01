#!/usr/bin/env python3
"""Fastest maze shortest-path solver.

For each maze in the input file, print the number of moves in a shortest
4-directional path from S to E, or -1 when E is unreachable.

Algorithm
---------
Bidirectional breadth-first search, expanding the smaller frontier one
whole level at a time, over a flat padded grid:

* The maze bytes are laid out with stride = width + 1, so each row's
  trailing newline sits in the grid as a wall cell, and one extra wall
  row is padded above and below.  The four neighbours of a cell are then
  always p-1, p+1, p-stride, p+stride with no bounds tests and no
  wrap-around: stepping off any edge lands on a newline or a pad cell.
* Cell values: '.' (46) is unvisited open, 1 marks cells reached from S,
  2 marks cells reached from E, and '#' / newline are walls.  No distance
  arrays are kept.  That is sound because each side's visited set is a
  completed BFS ball: every cell of the other side that touches a cell
  outside that ball must lie on its frontier (a deeper cell would already
  have expanded into its neighbour).  So when expanding side A at depth
  da meets a cell marked 2, that cell is at distance exactly db from E
  and the answer is da + 1 + db; symmetrically for side B.  Expanding
  the smaller frontier also means a start or exit shut in a small pocket
  is exhausted quickly instead of flooding the whole grid.
* Wide-open mazes are the one case where per-cell Python work loses to
  bulk bit operations, so after a short probe phase (depth < 800) the
  search switches to bidirectional bitset dilation -- one bit per cell
  in a Python int, a level expanded with four shifts -- but only when
  both frontiers are already large and the Manhattan distance still to
  cover is long.  Corridors, perfect mazes and pockets keep tiny
  frontiers and never switch, which is exactly where bitset dilation
  (cost per level proportional to grid size) would crawl.  In bitset
  mode a meeting is a frontier intersection: if A's new frontier (depth
  da) shares a cell with B's frontier (depth db) the answer is da + db,
  and an edge-meeting is caught as an intersection one level later with
  the matching total.
* If the probe ends without a switch (long corridor / perfect maze),
  the grid is converted to a list of ints, whose indexing is measurably
  faster than a bytearray's for the remaining per-cell work.

Usage: python3 -P -s main.py [input output]
With no arguments it reads the single .in file in $MAKEFUN_INPUT_DIR
(default /input) and writes the matching .out file in
$MAKEFUN_OUTPUT_DIR (default /output).
"""

import os
import sys


def solve(chunk):
    """Shortest S->E moves for one maze given as bytes, rows joined by LF."""
    nl = chunk.find(b"\n")
    width = len(chunk) if nl < 0 else nl
    stride = width + 1
    s0 = chunk.find(b"S")
    e0 = chunk.find(b"E")
    # Adjacent S/E (many small mazes): one move, no grid needed.  A
    # row-end/next-row-start pair differs by 2 (the LF sits between),
    # so a difference of 1 is always a true horizontal neighbour.
    if abs(s0 - e0) == 1 or abs(s0 - e0) == stride:
        return 1
    # Padded flat grid: wall row, maze rows (each LF-terminated), wall row.
    g = bytearray(b"#" * stride)
    g += chunk
    g += b"\n"
    g += b"#" * stride
    s = s0 + stride
    e = e0 + stride
    g[s] = 1
    g[e] = 2
    fa = [s]
    fb = [e]
    da = 0
    db = 0
    cells = len(g)
    sr, sc = divmod(s, stride)
    er, ec = divmod(e, stride)
    manh = abs(sr - er) + abs(sc - ec)
    thresh = cells // 1600
    if thresh < 90:
        thresh = 90

    # Probe phase on the bytearray: switch to bitsets only for wide-open
    # mazes where both frontiers are large and far from meeting.
    while fa and fb and da + db < 800:
        if (cells >= 40000 and len(fa) > thresh and len(fb) > thresh
                and manh - (da if da > db else db) > 160):
            return _bitset_finish(g, stride, fa, fb, da, db)
        if len(fa) <= len(fb):
            new = []
            ap = new.append
            for p in fa:
                n = p - 1
                v = g[n]
                if v == 46:
                    g[n] = 1
                    ap(n)
                elif v == 2:
                    return da + db + 1
                n = p + 1
                v = g[n]
                if v == 46:
                    g[n] = 1
                    ap(n)
                elif v == 2:
                    return da + db + 1
                n = p - stride
                v = g[n]
                if v == 46:
                    g[n] = 1
                    ap(n)
                elif v == 2:
                    return da + db + 1
                n = p + stride
                v = g[n]
                if v == 46:
                    g[n] = 1
                    ap(n)
                elif v == 2:
                    return da + db + 1
            fa = new
            da += 1
        else:
            new = []
            ap = new.append
            for p in fb:
                n = p - 1
                v = g[n]
                if v == 46:
                    g[n] = 2
                    ap(n)
                elif v == 1:
                    return da + db + 1
                n = p + 1
                v = g[n]
                if v == 46:
                    g[n] = 2
                    ap(n)
                elif v == 1:
                    return da + db + 1
                n = p - stride
                v = g[n]
                if v == 46:
                    g[n] = 2
                    ap(n)
                elif v == 1:
                    return da + db + 1
                n = p + stride
                v = g[n]
                if v == 46:
                    g[n] = 2
                    ap(n)
                elif v == 1:
                    return da + db + 1
            fb = new
            db += 1
    if not fa or not fb:
        return -1

    # Long thin search: a list grid indexes faster than a bytearray.
    g = list(g)
    while fa and fb:
        if len(fa) <= len(fb):
            new = []
            ap = new.append
            for p in fa:
                n = p - 1
                v = g[n]
                if v == 46:
                    g[n] = 1
                    ap(n)
                elif v == 2:
                    return da + db + 1
                n = p + 1
                v = g[n]
                if v == 46:
                    g[n] = 1
                    ap(n)
                elif v == 2:
                    return da + db + 1
                n = p - stride
                v = g[n]
                if v == 46:
                    g[n] = 1
                    ap(n)
                elif v == 2:
                    return da + db + 1
                n = p + stride
                v = g[n]
                if v == 46:
                    g[n] = 1
                    ap(n)
                elif v == 2:
                    return da + db + 1
            fa = new
            da += 1
        else:
            new = []
            ap = new.append
            for p in fb:
                n = p - 1
                v = g[n]
                if v == 46:
                    g[n] = 2
                    ap(n)
                elif v == 1:
                    return da + db + 1
                n = p + 1
                v = g[n]
                if v == 46:
                    g[n] = 2
                    ap(n)
                elif v == 1:
                    return da + db + 1
                n = p - stride
                v = g[n]
                if v == 46:
                    g[n] = 2
                    ap(n)
                elif v == 1:
                    return da + db + 1
                n = p + stride
                v = g[n]
                if v == 46:
                    g[n] = 2
                    ap(n)
                elif v == 1:
                    return da + db + 1
            fb = new
            db += 1
    return -1


def _bitset_finish(g, stride, fa, fb, da, db):
    """Continue the bidirectional search with one bit per cell.

    g holds '.' for unvisited, 1 for A-visited, 2 for B-visited; the two
    frontiers are re-marked 3 and 4 so four masks can be read off with
    bytes.translate + int(..., 2): ua/ub are the cells each side may
    still enter (unvisited plus the other side's cells), fma/fmb are the
    current frontiers.  Bit i of a mask is grid cell i.
    """
    for p in fa:
        g[p] = 3
    for p in fb:
        g[p] = 4
    sys.set_int_max_str_digits(len(g) + 10)

    def mask(vals):
        tab = bytearray(b"0" * 256)
        for v in vals:
            tab[v] = 49  # '1'
        return int(g.translate(bytes(tab))[::-1], 2)

    ua = mask((46, 2, 4))
    ub = mask((46, 1, 3))
    fma = mask((3,))
    fmb = mask((4,))
    while fma and fmb:
        if da <= db:
            fma = ((fma << 1) | (fma >> 1)
                   | (fma << stride) | (fma >> stride)) & ua
            da += 1
            if fma & fmb:
                return da + db
            ua ^= fma
        else:
            fmb = ((fmb << 1) | (fmb >> 1)
                   | (fmb << stride) | (fmb >> stride)) & ub
            db += 1
            if fmb & fma:
                return da + db
            ub ^= fmb
    return -1


def main():
    argv = sys.argv
    if len(argv) > 2:
        in_path, out_path = argv[1], argv[2]
    elif len(argv) > 1:
        in_path, out_path = argv[1], None
    else:
        in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        name = [n for n in os.listdir(in_dir) if n.endswith(".in")][0]
        in_path = os.path.join(in_dir, name)
        out_path = os.path.join(out_dir, name[:-3] + ".out")
    with open(in_path, "rb") as fh:
        data = fh.read()
    if data.endswith(b"\n"):
        data = data[:-1]
    answers = [str(solve(chunk)) for chunk in data.split(b"\n\n")]
    text = "\n".join(answers) + "\n"
    if out_path is None:
        sys.stdout.write(text)
    else:
        with open(out_path, "w") as fh:
            fh.write(text)


if __name__ == "__main__":
    main()

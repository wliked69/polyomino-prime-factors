"""Exact prime-factor maxima for small free polyominoes, Python 3.10+, stdlib.

Boards may have holes. Tile types are free (rotations and reflections allowed).
The global board-count dictionary keeps orientations separate, not tile types.
"""
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
import argparse
import json

S = 32  # stride, with room for the temporary padding used by joins()
D = ((1, 0), (-1, 0), (0, 1), (0, -1))


def norm(points):
    p = tuple(points)
    a, b = min(x for x, _ in p), min(y for _, y in p)
    return tuple(sorted((x-a, y-b) for x, y in p))


@cache
def poses(p):
    return tuple(sorted({
        norm((i*y, j*x) if swap else (i*x, j*y) for x, y in p)
        for i in (-1, 1) for j in (-1, 1) for swap in (False, True)
    }))


def canonical(p):
    return poses(norm(p))[0]


def encode(p):
    return sum(1 << (y*S+x) for x, y in p)


def decode(mask):
    cells = []
    while mask:
        low = mask & -mask
        y, x = divmod(low.bit_length()-1, S)
        cells.append((x, y))
        mask ^= low
    return tuple(cells)


def dims(p):
    return max(x for x, _ in p)+1, max(y for _, y in p)+1


def all_shapes(max_size):
    shapes = {1: [((0, 0),)]}
    for k in range(2, max_size+1):
        new = set()
        for p in shapes[k-1]:
            cells = set(p)
            rim = {(x+a, y+b) for x, y in p for a, b in D} - cells
            for q in rim:
                new.add(canonical((*p, q)))
        shapes[k] = sorted(new)
    return shapes


@cache
def tile_info(p):
    return tuple((encode(q), *dims(q)) for q in poses(p))


def tiling(board, tile):
    """Produce one exact cover by this tile, or None. Board is normalized."""
    if len(board) % len(tile):
        return None
    target = encode(board)
    w, h = dims(board)
    anchors = defaultdict(list)
    for m, tw, th in tile_info(tile):
        for y in range(h-th+1):
            for x in range(w-tw+1):
                z = m << (y*S+x)
                if z & target == z:
                    anchors[z & -z].append(z)

    @cache
    def rec(left):
        if not left:
            return ()
        for z in anchors[left & -left]:
            if z & left == z:
                sub = rec(left ^ z)
                if sub is not None:
                    return (z,) + sub
        return None

    return rec(target)


def prime_catalog(shapes):
    primes = {}
    for k in sorted(shapes):
        if k == 1:
            continue
        small = [t for d, ts in primes.items() if k % d == 0 for t in ts]
        primes[k] = [p for p in shapes[k] if all(tiling(p, t) is None for t in small)]
    return primes


def joins(first, second):
    """All translation-normalized connected joins of these oriented pieces."""
    a, aw, ah = first
    b, bw, bh = second
    assert aw + 2*bw + 1 <= S
    a <<= bh*S+bw
    boundary = (a<<S) | (a>>S) | (a<<1) | (a>>1)
    for v in range(ah+bh+1):  # dy = v-bh
        m = b << (v*S)
        base = min(bh, v)*S
        for u in range(aw+bw+1):  # dx = u-bw
            if not a & m and boundary & m:
                yield (a|m) >> (base+min(bw, u))
            m <<= 1


def board_info(m):
    return (m, *dims(decode(m)))


def multiples(tile, copies):
    orientations = tile_info(tile)
    boards = set()
    for i, a in enumerate(orientations):
        for b in orientations[i:]:
            boards.update(joins(a, b))
    for _ in range(2, copies):
        following = set()
        for m in boards:
            info = board_info(m)
            for tile_pose in orientations:
                following.update(joins(info, tile_pose))
        boards = following
    return boards


def diagram(board, masks=None):
    w, h = dims(board)
    labels = {p:'#' for p in board}
    if masks is not None:
        labels = {p:chr(65+i) for i, m in enumerate(masks) for p in decode(m)}
    return [''.join(labels.get((x,y), '.') for x in range(w)) for y in range(h)]


def solve(n, primes):
    divisors = [d for d in primes if d < n and n % d == 0]
    if not divisors:  # prime area: the sole prime factor is the board itself
        return {'n': n, 'maximum': 1, 'reason': 'prime area'}
    k = max(divisors)
    small = [t for d in divisors if d != k for t in primes[d]]
    counts = Counter()
    for tile in primes[k]:
        counts.update(multiples(tile, n//k))
    hist = Counter(counts.values())
    base_bound = max(1, len(small))  # no largest-size factor; includes prime boards
    best = 0
    winners = set()
    seen = set()
    by_layer = {}
    for h in sorted(hist, reverse=True):
        if h+len(small) < best:
            break
        checked = 0
        top = 0
        for mask, half_count in counts.items():
            if half_count != h or mask in seen:
                continue
            p = canonical(decode(mask))
            orbit = {encode(q) for q in poses(p)}
            assert all(counts[m] == h for m in orbit)
            seen.update(orbit)
            checked += 1
            score = h + sum(tiling(p, t) is not None for t in small)
            top = max(top, score)
            if score > best:
                winners.clear()
                best = score
            if score == best:
                winners.add(p)
        by_layer[h] = {'free_boards': checked, 'best_total': top}
    if best < base_bound:
        raise ValueError(f'zero-largest-factor boards not settled by bound {base_bound}; best {best}')
    results = []
    for p in sorted(winners):
        factors = []
        for d in divisors:
            for tile in primes[d]:
                cover = tiling(p, tile)
                if cover is not None:
                    factors.append({'area': d, 'tile': diagram(tile), 'cover': diagram(p, cover)})
        assert len(factors) == best
        results.append({'board': diagram(p), 'factors': factors})
    return {
        'n': n, 'maximum': best, 'largest_proper_area': k,
        'proper_prime_catalog_counts': {d:len(primes[d]) for d in divisors},
        'max_if_no_largest_factor': base_bound,
        'oriented_candidate_count': len(counts), 'oriented_histogram': dict(sorted(hist.items())),
        # At equality the value is exact, but boards without a size-k factor
        # might attain it too. Do not claim that the witness list is exhaustive.
        'evaluated_layers': by_layer,
        'winning_free_board_count': len(winners) if best > base_bound else None,
        'witness_list_complete': best > base_bound,
        'winners': results,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('sizes', type=int, nargs='*', default=[18])
    ap.add_argument('--out', type=Path, help='write full JSON results, including witness tilings')
    args = ap.parse_args()
    if not args.sizes or any(n < 2 or n > 20 for n in args.sizes):
        ap.error('implemented for 2..20')
    library = all_shapes(max(args.sizes)//2)
    prime = prime_catalog(library)
    out = {}
    for n in args.sizes:
        result = solve(n, prime)
        out[n] = result
        print(json.dumps({k:v for k,v in result.items() if k != 'winners'}), flush=True)
        for r in result.get('winners', [])[:2]:
            print('  ' + '/'.join(r['board']), dict(Counter(t['area'] for t in r['factors'])), flush=True)
    if args.out:
        args.out.write_text(json.dumps(out, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()

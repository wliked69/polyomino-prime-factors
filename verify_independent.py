"""Separate finite verifier for areas 18 and 20; no import from solve.py.

Use rooted fixed-animal generation, contact-edge joins modulo all isometries,
and connected subregions of the *board* rather than placements of given tiles.
Run with Python 3.10+; standard library only.
"""
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
import argparse
import json

W = 24  # every normalized bounding box here has side <= 20
STEPS = ((1, 0), (0, 1), (-1, 0), (0, -1))


def transforms(x, y):
    return ((x,y), (-y,x), (-x,-y), (y,-x),
            (-x,y), (-y,-x), (x,-y), (y,x))


def raw_profiles(points):
    """For every isometry: minima in the original coordinates, and packed shape."""
    out = []
    for p in zip(*(transforms(x,y) for x,y in points)):
        lo = min(x for x,y in p), min(y for x,y in p)
        mask = sum(1 << (x-lo[0]+W*(y-lo[1])) for x,y in p)
        out.append((*lo,mask))
    return out


def key(points):
    return min(v[2] for v in raw_profiles(points))


def cells(code):
    return tuple((i % W, i // W) for i in range(code.bit_length()) if (code >> i) & 1)


def next_to(x, y):
    return ((x+dx,y+dy) for dx,dy in STEPS)


def animals(limit):
    """Redelmeier-style enumeration: bottom-left cell of the bottom row is root.
    Siblings that skipped a frontier site ban it permanently in that subtree.
    """
    library = [set() for _ in range(limit+1)]
    oriented = Counter()

    def grow(piece, frontier, blocked):
        while frontier:
            p = frontier.pop()
            nxt = piece | {p}
            k = len(nxt)
            oriented[k] += 1
            library[k].add(key(nxt))
            if k < limit:
                choices = set(frontier)
                choices.update(q for q in next_to(*p)
                               if (q[1]>0 or (q[1]==0 and q[0]>=0))
                               and q not in blocked and q not in nxt)
                grow(nxt, choices, set(blocked))
            blocked.add(p)

    grow(set(), {(0,0)}, set())
    # Independently check that expanding the orbits recovers all oriented counts.
    for k in range(1, limit+1):
        assert sum(len({m for _,_,m in raw_profiles(cells(p))}) for p in library[k]) == oriented[k]
    return library


def connected_subsets(points, d):
    """All connected d-cell subsets of an explicitly given host, as local indices."""
    index = {p:i for i,p in enumerate(points)}
    adj = [sum(1 << index[q] for q in next_to(*p) if q in index) for p in points]
    layer = {1 << i for i in range(len(points))}
    for _ in range(1, d):
        nxt = set()
        for chosen in layer:
            rest, border = chosen, 0
            while rest:
                b = rest & -rest
                rest -= b
                border |= adj[b.bit_length()-1]
            border &= ~chosen
            while border:
                b = border & -border
                border -= b
                nxt.add(chosen|b)
        layer = nxt
    return layer


@cache
def translation_key(normalized):
    return key(normalized)


def free_subshape(points, chosen):
    part = [points[i] for i in range(len(points)) if chosen >> i & 1]
    x0 = min(x for x,y in part)
    y0 = min(y for x,y in part)
    return translation_key(tuple(sorted((x-x0,y-y0) for x,y in part)))


def factor_types(points, d, only=None, stop_at_one=False):
    """Group connected subregions by congruence, test each group for an exact cover."""
    assert d >= 2 and len(points) % d == 0
    groups = defaultdict(set)
    for s in connected_subsets(points, d):
        code = free_subshape(points, s)
        if only is None or code in only:
            groups[code].add(s)
    good = set()
    full = (1 << len(points))-1
    for code, blocks in groups.items():
        if 2*d == len(points):
            fits = any((full ^ s) in blocks for s in blocks)
        else:
            options = [[b for b in blocks if b >> i & 1] for i in range(len(points))]
            order = sorted(range(len(points)), key=lambda i:len(options[i]))

            @cache
            def cover(left):
                if left == 0:
                    return True
                i = next(i for i in order if left >> i & 1)
                return any((left & b) == b and cover(left ^ b) for b in options[i])

            fits = cover(full)
            cover.cache_clear()
        if fits:
            good.add(code)
            if stop_at_one:
                break
    return good


def catalog(limit):
    library = animals(limit)
    return {k: {p for p in library[k]
                if not any(factor_types(cells(p), d, stop_at_one=True)
                           for d in range(2,k) if k % d == 0)}
            for k in range(2,limit+1)}


def join_key(profiles_and_delta, dx, dy):
    """Canonical union. Apply the same isometry to both tiles AND their displacement."""
    least = None
    for (ma,mb,offx,offy), (u,v) in zip(profiles_and_delta, transforms(dx,dy)):
        x, y = offx+u, offy+v
        ax, bx = (-x,0) if x<0 else (0,x)
        ay, by = (-y,0) if y<0 else (0,y)
        code = (ma << (ax+W*ay)) | (mb << (bx+W*by))
        if least is None or code < least:
            least = code
    return least


def two_copy_catalog(tile):
    a = cells(tile)
    aset = set(a)
    outside = {q for p in a for q in next_to(*p)} - aset
    ap = raw_profiles(a)
    boards = set()
    for variant in {m for _,_,m in ap}:
        b = cells(variant)
        bp = raw_profiles(b)
        data = [(m,n,u-x,v-y) for (x,y,m),(u,v,n) in zip(ap,bp)]
        deltas = {(u-x,v-y) for u,v in outside for x,y in b}
        for dx,dy in deltas:
            if not any((x+dx,y+dy) in aset for x,y in b):
                boards.add(join_key(data, dx, dy))
    return boards


def check_witness(entry, expected_winners, primes):
    actual = set()
    for winner in entry['winners']:
        board = {(x,y) for y,row in enumerate(winner['board']) for x,c in enumerate(row) if c == '#'}
        boardcode = key(board)
        assert len(board) == entry['n'] and boardcode not in actual
        actual.add(boardcode)
        distinct = set()
        for f in winner['factors']:
            parts = defaultdict(set)
            for y,row in enumerate(f['cover']):
                for x,c in enumerate(row):
                    if c != '.':
                        parts[c].add((x,y))
            tile = {(x,y) for y,row in enumerate(f['tile']) for x,c in enumerate(row) if c == '#'}
            code = key(tile)
            assert len(tile) == f['area'] and code in primes[len(tile)] and code not in distinct
            assert set.union(*parts.values()) == board
            assert all(key(part)==code for part in parts.values())
            distinct.add(code)
        assert len(distinct) == entry['maximum']
    assert actual == expected_winners


def verify(n, prime, reference=None):
    assert n in (18,20)
    k = n//2
    incidence = Counter()
    for t in prime[k]:
        incidence.update(two_copy_catalog(t))
    free_hist = Counter(incidence.values())
    # Each board with h large prime factors has at most h+small_cap in total.
    small = [d for d in range(2,k) if n % d == 0]
    small_cap = sum(len(prime[d]) for d in small)
    top = 0
    winners = set()
    checked_layers = {}
    for h in sorted(free_hist, reverse=True):
        if h+small_cap < top:
            break
        layer = [p for p,score in incidence.items() if score == h]
        layer_max = 0
        for p in layer:
            points = cells(p)
            total = h + sum(len(factor_types(points, d, only=prime[d])) for d in small)
            layer_max = max(layer_max, total)
            if total > top:
                winners.clear()
                top = total
            if total == top:
                winners.add(p)
        checked_layers[h] = (len(layer),layer_max)
    assert top > max(1,small_cap)
    if reference:
        assert reference['maximum'] == top
        assert reference['proper_prime_catalog_counts'] == {str(d):len(prime[d]) for d in small+[k]}
        assert reference['evaluated_layers'] == {
            str(h):{'free_boards':v[0],'best_total':v[1]} for h,v in checked_layers.items()}
        check_witness(reference,winners,prime)
    return {
        'n':n, 'maximum':top, 'free_candidates':len(incidence),
        'free_histogram':dict(sorted(free_hist.items())), 'free_layers_checked':checked_layers,
        'winning_free_boards':len(winners),
        'checked_reference_tilings': reference is not None,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sizes', nargs='*', type=int, default=[18,20], choices=None)
    parser.add_argument('--references', nargs='+', type=Path, default=[])
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if not set(args.sizes) <= {18,20}:
        parser.error('choose 18 or 20')
    ref = {}
    for path in args.references:
        ref.update(json.loads(path.read_text(encoding='utf-8')))
    if args.references and not all(str(n) in ref for n in args.sizes):
        parser.error('reference missing a requested size')
    primes = catalog(max(args.sizes)//2)
    print('independent prime counts:', {n:len(s) for n,s in primes.items()}, flush=True)
    results = {}
    for size in args.sizes:
        results[size] = verify(size, primes, ref.get(str(size)))
        print(json.dumps(results[size]), flush=True)
    if args.out:
        args.out.write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')

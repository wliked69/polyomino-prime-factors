"""Independent audit for 21=3*7 and 22=2*11, using only the older ref geometry.
It grows free boards by *contact-coordinate differences*, not a displacement box.
This program neither imports the general solver nor reads its results to find maxima.
"""
from collections import Counter
from pathlib import Path
import argparse
import json
import verify_independent as v


def third(first_two, tile):
    bposes = [(v.cells(m), v.raw_profiles(v.cells(m)))
              for m in {m for _,_,m in v.raw_profiles(v.cells(tile))}]
    out = set()
    for half in first_two:
        a = v.cells(half)
        aset = set(a)
        outside = {q for p in a for q in v.next_to(*p)} - aset
        ap = v.raw_profiles(a)
        for b,bp in bposes:
            data = [(m,n,u-x,w-y) for (x,y,m),(u,w,n) in zip(ap,bp)]
            for dx,dy in {(u-x,w-y) for u,w in outside for x,y in b}:
                if not any((x+dx,y+dy) in aset for x,y in b):
                    out.add(v.join_key(data,dx,dy))
    return out


def audit(n, families):
    d,k = {21:(3,7), 22:(2,11)}[n]  # both factors are distinct ordinary primes
    small,large = families[d],families[k]
    counts = Counter()
    for tile in large:
        boards = v.two_copy_catalog(tile)
        if n == 21:
            boards = third(boards,tile)
        counts.update(boards)
    freq = Counter(counts.values())
    top = 2  # the straight strip has prime factors of the two distinct prime lengths
    witness = v.key(tuple((i,0) for i in range(n)))
    trace = []
    for h in sorted(freq,reverse=True):
        if h+len(small) <= top:
            break
        checked = 0
        for p,s in counts.items():
            if s != h:
                continue
            total = h + len(v.factor_types(v.cells(p),d,only=small))
            checked += 1
            if total > top:
                top,witness = total,p
            # No further board in this whole layer can improve this value.
            if top == h+len(small):
                break
        trace.append([h,checked,top])
    assert len(small) <= top  # also covers the zero-large-factor branch
    pts = v.cells(witness)
    score = {s:len(v.factor_types(pts,s)) for s in (d,k)}
    assert sum(score.values()) == top
    w,h = max(x for x,y in pts)+1,max(y for x,y in pts)+1
    return {'n':n,'maximum':top,'free_candidates':len(counts),
            'large_factor_histogram':dict(sorted(freq.items())), 'layer_audit':trace,
            'witness':[''.join('#' if (x,y) in pts else '.' for x in range(w)) for y in range(h)],
            'witness_by_area':score}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('sizes',nargs='*',type=int,default=[21,22])
    ap.add_argument('--out',type=Path)
    args = ap.parse_args()
    if not set(args.sizes) <= {21,22}:
        ap.error('this independent audit was designed for 21 and 22')
    lib = v.animals(max(7 if n==21 else 11 for n in args.sizes))
    print('free shape library complete',flush=True)
    out = {}
    for size in args.sizes:
        out[size] = audit(size,lib)
        print(json.dumps(out[size]),flush=True)
        if args.out:
            args.out.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')

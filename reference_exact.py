"""Slow, stand-alone mathematical reference. Enumerate bounding boxes, not joins.

For a given shape T, count tilings by inclusion-exclusion over subsets of the
board; there is no exact-cover search and no call to the production solver.
Python 3.10+, standard library. Intended for small independent regressions.
"""
from functools import cache
from itertools import combinations
from math import comb


def shift0(p):
    ax=min(x for x,y in p)
    ay=min(y for x,y in p)
    return tuple(sorted((x-ax,y-ay) for x,y in p))


@cache
def images(tile):
    cur=tile
    variants=set()
    for _ in range(4):
        variants.add(shift0(cur))
        variants.add(shift0(tuple((-x,y) for x,y in cur)))
        cur=tuple((-y,x) for x,y in cur)
    return variants


@cache
def shapes(n):
    answer=set()
    for h in range(1,n+1):
        for w in range(h,n+2-h):
            if w*h<n:
                continue
            allbits=(1<<(w*h))-1
            row=(1<<w)-1
            left=sum(1<<(w*y) for y in range(h))
            right=left<<(w-1)
            for indexes in combinations(range(w*h),n):
                m=sum(1<<i for i in indexes)
                if not (m & row and m & (row<<((h-1)*w)) and m & left and m & right):
                    continue
                seen=m&-m
                while True:
                    grown=(seen | ((seen&~left)>>1) | ((seen&~right)<<1)
                           | (seen>>w) | ((seen<<w)&allbits)) & m
                    if grown==seen:
                        break
                    seen=grown
                if seen==m:
                    coords=tuple((i%w,i//w) for i in indexes)
                    answer.add(min(images(coords)))
    return tuple(sorted(answer))


def exact_cover_count(board,tile):
    n,d=len(board),len(tile)
    if n%d:
        return 0
    if not n:
        return 1
    q=n//d
    index={p:i for i,p in enumerate(board)}
    pset=set()
    for variant in images(tile):
        a,b=variant[0]
        for px,py in board:
            mask=0
            for x,y in variant:
                idx=index.get((px-a+x,py-b+y))
                if idx is None:
                    break
                mask |= 1<<idx
            else:
                pset.add(mask)
    union=0
    for m in pset:
        union |= m
    size=1<<n
    if len(pset)<q or union != size-1:
        return 0
    counts=[0]*size
    for m in pset:
        counts[m]=1
    # Subset zeta transform: counts[u] = number of placements wholly inside u.
    for i in range(n):
        bit=1<<i
        for j in range(0,size,bit*2):
            for m in range(j,j+bit):
                counts[m+bit]+=counts[m]
    value=sum((-1 if (n-u.bit_count())%2 else 1)*comb(a,q)
              for u,a in enumerate(counts) if a>=q)
    if value<0:
        raise ArithmeticError('negative number of exact covers')
    return value


def divisors(n):
    return tuple(d for d in range(2,n) if n%d==0)


@cache
def prime_tiles(d):
    # Check even composite proper factors; no transitive primality assumption needed.
    possible=[t for e in divisors(d) for t in shapes(e)]
    return tuple(t for t in shapes(d) if not any(exact_cover_count(t,q) for q in possible))


def maximum(n):
    if type(n) is not int or n<1:
        raise ValueError('positive integer area required')
    if n==1:
        return 0
    candidates=[t for d in divisors(n) for t in prime_tiles(d)]
    return max(max(1,sum(bool(exact_cover_count(b,t)) for t in candidates)) for b in shapes(n))


if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('sizes',nargs='+',type=int)
    for n in ap.parse_args().sizes:
        print(n, maximum(n),flush=True)

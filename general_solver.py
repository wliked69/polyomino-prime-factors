"""Exact M(n) for any n >= 2; M(1)=0 by convention. No fixed area cutoff.

Space/time grow rapidly. No timeouts, heuristically accepted maxima, fixed-width
integers or pretabulated M values. Returns one attaining board, not all winners.
Stand-alone Python 3.10+ standard library. Bitmaps are local to n.
"""
import argparse
from collections import Counter
from functools import cache
from pathlib import Path
import json
from math import isqrt


def norm(points):
    p=tuple(points)
    x0=min(x for x,_ in p)
    y0=min(y for _,y in p)
    return tuple(sorted((x-x0,y-y0) for x,y in p))


@cache
def poses(t):
    return tuple(sorted({norm((i*y,j*x) if swap else (i*x,j*y) for x,y in t)
                         for swap in (False,True) for i in (-1,1) for j in (-1,1)}))


def canonical(points):
    return poses(norm(points))[0]


def dims(t):
    return max(x for x,_ in t)+1,max(y for _,y in t)+1


def proper_divisors(n):
    ds = set()
    for d in range(2,isqrt(n)+1):
        if n%d == 0:
            ds.update((d,n//d))
    return sorted(ds)


def free_library(kmax, wanted):
    layer = {((0,0),)}
    out = {}
    for d in range(2,kmax+1):
        new = set()
        for j,t in enumerate(layer):
            rim = {q for x,y in t for q in ((x+1,y),(x,y+1),(x-1,y),(x,y-1))}
            for q in rim.difference(t):
                new.add(canonical(t+(q,)))
            if j%2000 == 1999:
                poses.cache_clear()  # bookkeeping only; does not remove shapes
        layer = new
        if d in wanted:
            out[d] = sorted(layer)
        poses.cache_clear()
    return out


class Geometry:
    def __init__(self,n):
        self.n=n
        self.s=2*n+2  # enough for temporarily padded edge-contact checks
        self.row=(1 << self.s)-1
        self.column=sum(1 << (y*self.s) for y in range(n))
        self.inks={}

    def pack(self,t):
        return sum(1 << (y*self.s+x) for x,y in t)

    def unpack(self,m):
        cells=[]
        while m:
            b=m&-m
            y,x=divmod(b.bit_length()-1,self.s)
            cells.append((x,y))
            m-=b
        return tuple(cells)

    def inks_for(self,t):
        if t not in self.inks:
            self.inks[t]=tuple((self.pack(q),*dims(q)) for q in poses(t))
        return self.inks[t]

    def keep(self,m):
        # In every free orbit, there is an orientation with width >= height
        # and top binary row >= bottom row. Never filter by the generating tile.
        k=(m.bit_length()-1)//self.s  # height minus one
        return bool(m & (self.column << k)) and (m & self.row) >= (m >> (k*self.s))

    def join(self,first,second):
        a,aw,ah=first
        b,bw,bh=second
        s=self.s
        assert aw+bw <= self.n and aw+2*bw+1<=s
        a <<= bh*s+bw
        edge=(a<<1)|(a>>1)|(a<<s)|(a>>s)
        for v in range(ah+bh+1):
            m=b << (v*s)
            low_y=min(bh,v)*s
            for u in range(aw+bw+1):
                if not (a&m) and (edge&m):
                    yield (a|m) >> (low_y+min(bw,u))
                m <<= 1

    def multiples(self,t,count):
        assert count>=2
        ink=self.inks_for(t)
        boards=set()
        for i,a in enumerate(ink):
            for b in ink[i:]:
                boards.update(self.join(a,b))
        for _ in range(2,count):
            new=set()
            for m in boards:
                a=(m,*dims(self.unpack(m)))
                for b in ink:
                    new.update(self.join(a,b))
            boards=new
        return boards

    def cover(self,board,t):
        # Iterative exact cover with path reconstruction; no recursion depth cap.
        if len(board)%len(t):
            return None
        target=self.pack(board)
        w,h=dims(board)
        anchors={}
        for z,tw,th in self.inks_for(t):
            for y in range(h-th+1):
                for x in range(w-tw+1):
                    a=z << (y*self.s+x)
                    if a & target == a:
                        anchors.setdefault(a & -a,[]).append(a)
        stack=[target]
        prev={target:None}
        while stack:
            left=stack.pop()
            if not left:
                path=[]
                while prev[left] is not None:
                    parent,step=prev[left]
                    path.append(step)
                    left=parent
                return path
            for a in anchors.get(left & -left,()):
                if left & a == a:
                    nxt=left^a
                    if nxt not in prev:
                        prev[nxt]=(left,a)
                        stack.append(nxt)
        return None

    def primes(self,divs):
        # Every proper divisor >=2 of any d in divs is itself in divs.
        lib=free_library(max(divs),set(divs))
        out={}
        for d in divs:
            smaller=[t for e,ts in out.items() if d%e==0 for t in ts]
            out[d]=[t for t in lib.pop(d) if all(self.cover(t,q) is None for q in smaller)]
        poses.cache_clear()
        return out


def render(board):
    w,h=dims(board)
    points=set(board)
    return [''.join('#' if (x,y) in points else '.' for x in range(w)) for y in range(h)]


def solve(n, *, visit_order=None):
    if type(n) is not int or n<1:
        raise ValueError('positive integer area required')
    if n==1:
        return {'n':1,'maximum':0,'witness_rule':'monomino is the unit, not a prime',
                'strata':[],'exact':True}
    ds=proper_divisors(n)
    if not ds:
        # A prime-area board is automatically prime. A straight strip witnesses 1.
        return {'n':n,'maximum':1,'witness_rule':'1 x n straight strip, itself prime',
                'strata':[],'exact':True}
    geo=Geometry(n)
    prime=geo.primes(ds)
    visit=list(reversed(ds)) if visit_order is None else list(visit_order)
    if sorted(visit)!=ds:
        raise ValueError('visit_order must be a permutation of the proper divisors >= 2')
    strip=norm((x,0) for x in range(n))
    witness=strip
    best=sum(not proper_divisors(d) for d in ds)  # exact score of the strip
    trace=[]
    for j,d in enumerate(visit):
        small=[t for e in visit[j+1:] for t in prime[e]]
        cap=len(small)
        if cap+len(prime[d]) <= best:
            trace.append({'d':d,'all_remaining_bound':cap+len(prime[d]),'incumbent':best})
            break
        counts=Counter()
        for t in prime[d]:
            counts.update(m for m in geo.multiples(t,n//d) if geo.keep(m))
        freq=Counter(counts.values())
        checks=[]
        for h in sorted(freq,reverse=True):
            if h+cap<=best:
                break
            inspected=0
            for m,count in counts.items():
                if count!=h:
                    continue
                b=geo.unpack(m)
                total=h+sum(geo.cover(b,t) is not None for t in small)
                inspected+=1
                if total>best:
                    best,witness=total,canonical(b)
                if best==h+cap:
                    break
            checks.append([h,inspected,best])
        trace.append({'d':d,'copies':n//d,'remaining_cap':cap,
                      'kept_orientation_count':len(counts),'hist_kept':dict(sorted(freq.items())),
                      'checks':checks,'after':best})
        del counts
        if cap<=best:
            break
    cert=[]
    for d in ds:
        for t in prime[d]:
            way=geo.cover(witness,t)
            if way is not None:
                # Coordinates work for arbitrarily many copies (not a letter alphabet).
                cert.append({'area':d,'tile':render(t),
                             'placements':[sorted(geo.unpack(m)) for m in way]})
    # The initial strip has a proper factor at every composite area.
    if len(cert)!=best:
        raise ArithmeticError('reconstructed witness disagrees with extremum')
    poses.cache_clear()
    return {'n':n,'maximum':best,'exact':True,'witness':render(witness),'factors':cert,
            'prime_counts':{d:len(prime[d]) for d in ds},'strata':trace}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('sizes',nargs='+',type=int)
    ap.add_argument('--out',type=Path)
    ap.add_argument('--details',action='store_true',help='also print the search strata and witness outline')
    args=ap.parse_args()
    out={}
    for n in args.sizes:
        r=solve(n)
        out[n]=r
        print(f"M({n}) = {r['maximum']}",flush=True)
        if args.details:
            print(json.dumps({a:b for a,b in r.items() if a!='factors'}),flush=True)
        if args.out:
            args.out.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')

"""Constructive certificates for M(n)=1 iff n is prime or n in {4,9}.

This is not a routine that computes the unknown values larger than one.
All shapes are finite edge-connected sets of square cells; holes are allowed.
Only the Python 3.10+ standard library is required.
"""
from math import isqrt


def isprime(n):
    return n>=2 and all(n%i for i in range(2,isqrt(n)+1))


def level_one(n):
    if type(n) is not int or n<1:
        raise ValueError('positive integer area required')
    return n in (4,9) or isprime(n)


def schedule(p):
    """p-1 signed steps of sizes 3 and p-3, ending at 1 from 0.
    The construction actually needs only p odd, >=5 and coprime to 3.
    Positive steps come first. From step 2 on, positive steps end >=p;
    negative steps always end >=1.
    """
    if type(p) is not int or p<5 or p%6 not in (1,5):
        raise ValueError('odd p >= 5 coprime to 3 required')
    b=p-3
    B=1 if p%3==1 else -1
    A=(1-b*B)//3
    assert 3*A+b*B==1
    gap=p-1-abs(A)-abs(B)
    assert gap>=0 and gap%2==0
    pairs=gap//2
    up=[3]*max(A,0)+[b]*(max(B,0)+pairs)
    down=[-3]*max(-A,0)+[-b]*(max(-B,0)+pairs)
    steps=sorted(up,reverse=True)+down
    assert len(steps)==p-1 and sum(steps)==1
    return steps


def square_witness(p):
    """Two honest monohedral tilings of one p^2-cell board for each prime p>=5.

    Returns a list of bars and a list of branched pieces. Piece 0 is vertical;
    horizontal pieces 1,...,p-1 appear in descending order of their y coordinate.
    """
    if not isprime(p) or p<5:
        raise ValueError('prime p >= 5 required')
    vertical=frozenset((0,y) for y in range(p))
    bars=[vertical]
    holes=[(0,p-1)]
    f=0
    for j,step in enumerate(schedule(p),start=1):
        f+=step
        y=p+1-j
        left=f-p+1 if step>0 else f
        assert j==1 or left>=1
        bars.append(frozenset((x,y) for x in range(left,left+p)))
        holes.append((f,y))
    assert holes[-1]==(1,2)
    branches=[(tile-{holes[i]}) | {holes[i-1]} for i,tile in enumerate(bars)]
    return tuple(bars),tuple(branches)


def _read(rows):
    colors={}
    for y,row in enumerate(rows):
        for x,ch in enumerate(row):
            if ch!='.':
                colors.setdefault(ch,set()).add((x,y))
    return tuple(frozenset(c) for c in colors.values())


def base8():
    return _read(('AABB.','.CCDD')),_read(('AAAB.','.ABBB'))


def glue_multitilings(a,b):
    """Translate b beside a by aligning cells in their extreme columns."""
    a0=set.union(set(),*a[0])
    b0=set.union(set(),*b[0])
    xr,yr=max(a0)
    xl,yl=min(b0)
    dx,dy=xr+1-xl,yr-yl
    return tuple(tuple(u)+tuple(frozenset((x+dx,y+dy) for x,y in part) for part in v)
                 for u,v in zip(a,b,strict=True))


def base27():
    base15=(_read(('AB.','ABC','ABC','DEC','DE.','DE.')),
            _read(('AA.','ABB','CCB','CDD','ED.','EE.')))
    base6=(_read(('AAA','BBB')),_read(('AAB','ABB')))
    return glue_multitilings(glue_multitilings(base15,base6),base6)


def _replicate(pair,k):
    if k==1:
        return pair
    cells=[q for tile in pair[0] for q in tile]
    xl,yl=min(cells)
    xr,yr=max(cells)
    dx,dy=xr-xl+1,yr-yl
    return tuple(tuple(frozenset((x+i*dx,y+i*dy) for x,y in tile)
                       for i in range(k) for tile in side) for side in pair)


def factor_pair_witness(n):
    """If M(n)>1 return TWO distinct prime factors' tilings of one n-cell board.

    Returns None if no such pair exists. O(n) word operations including output
    (standard hash-set cost); does not enumerate boards or use an M(n) table.
    """
    if type(n) is not int or n<1:
        raise ValueError('positive integer area required')
    if n in (1,4,9):
        return None
    p=next((d for d in range(2,isqrt(n)+1) if n%d==0),n)
    if p==n:  # prime
        return None
    rest=n
    while rest%p==0:
        rest//=p
    if rest!=1:
        q=next((d for d in range(2,isqrt(rest)+1) if rest%d==0),rest)
        return tuple(tuple(frozenset((x,0) for x in range(i,i+d))
                           for i in range(0,n,d)) for d in (p,q))
    area=8 if p==2 else 27 if p==3 else p*p
    pair=base8() if p==2 else base27() if p==3 else square_witness(p)
    return _replicate(pair,n//area)


if __name__=='__main__':
    import argparse
    import json
    from pathlib import Path
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('areas',type=int,nargs='+')
    ap.add_argument('--cert',type=Path,help='optional explicit cells for one area only')
    args=ap.parse_args()
    if args.cert and len(args.areas)!=1:
        ap.error('--cert needs exactly one area')
    for n in args.areas:
        if n==1:
            print('M(1) = 0')
        elif level_one(n):
            print(f'M({n}) = 1')
        else:
            print(f'M({n}) >= 2')
        if args.cert:
            pair=factor_pair_witness(n)
            if pair is None:
                data={'area':n,'maximum':int(n>1),'pair':None}
            else:
                data={'area':n,'lower_bound':2,'pair':[[sorted(t) for t in side] for side in pair]}
            args.cert.write_text(json.dumps(data,indent=1)+'\n',encoding='utf-8')

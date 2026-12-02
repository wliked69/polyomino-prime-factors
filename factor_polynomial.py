"""All-area constant-term formula: M(n) = degree_z P_n(z).

Standalone standard Python 3.10+. No catalogue of n-ominoes, no maximization
over boards, no M table. This direct sparse polynomial evaluation can be very
expensive; it is not meant to beat general_solver.py for larger numbers.
"""
import argparse
from functools import cache
import json
from pathlib import Path


def normalize(t):
    a=min(x for x,y in t); b=min(y for x,y in t)
    return tuple(sorted((x-a,y-b) for x,y in t))


@cache
def views(t):
    out=set()
    for _ in range(4):
        out.update((normalize(t),normalize([(-x,y) for x,y in t])))
        t=tuple((-y,x) for x,y in t)
    return tuple(sorted(out))


def bounds(t):
    return 1+max(x for x,y in t),1+max(y for x,y in t)


def placements(w,h,t):
    out=set()
    for v in views(t):
        vw,vh=bounds(v)
        if vw>w or vh>h:
            continue
        bits=sum(1<<(x+w*y) for x,y in v)
        for y in range(h-vh+1):
            for x in range(w-vw+1):
                out.add(bits<<(x+w*y))
    return out


def squarefree_power(xs,q):
    """Coefficients of (sum of placement monomials)^q, modulo each x_v^2."""
    cur={0:1}
    for _ in range(q):
        nxt={}
        for old,weight in cur.items():
            for x in xs:
                if not old&x:
                    u=old|x
                    nxt[u]=nxt.get(u,0)+weight
        cur=nxt
    return cur


def proper_catalog(n):
    ds=[i for i in range(2,n//2+1) if n%i==0]
    if not ds:
        return []
    layer={((0,0),)}
    prime=[]
    for d in range(2,ds[-1]+1):
        out=set()
        for t in layer:
            border={v for x,y in t for v in ((x-1,y),(x+1,y),(x,y-1),(x,y+1))}
            for v in border.difference(t):
                out.add(views(normalize(t+(v,)))[0])
        layer=out
        if d not in ds:
            continue
        small=[p for p in prime if d%len(p)==0]
        for t in sorted(layer):
            w,h=bounds(t)
            target=sum(1<<(x+w*y) for x,y in t)
            for p in small:
                inside=[q for q in placements(w,h,p) if q&target==q]
                if target in squarefree_power(inside,d//len(p)):
                    break
            else:
                prime.append(t)
    return prime


def rectangle_ct(n,w,h,types):
    # Sparse contraction of the single shared-cell constant term. An absent
    # type contributes 1 on every support; only positive-degree corrections
    # need storage. 'support' may describe a disconnected set.
    local={}
    for t in types:
        words=squarefree_power(placements(w,h,t),n//len(t))
        for support,c in words.items():
            # Multiply the matching-support polynomial by (1+c*z).
            poly=local.get(support)
            if poly is None:
                local[support]=[1,c]
            else:
                poly.append(0)
                for j in range(len(poly)-1,0,-1):
                    poly[j]+=c*poly[j-1]
    out=[1<<(w*h)]+[0]*len(types)
    for poly in local.values():
        for j in range(1,len(poly)):
            out[j]+=poly[j]
    while len(out)>1 and not out[-1]:
        out.pop()
    return out


def polynomial(n):
    if type(n) is not int or n<1:
        raise ValueError('positive integer area required')
    if n==1:
        return [1]
    types=proper_catalog(n)
    coeff=[0,1]  # the separate z takes care of the unit-free prime-board case
    for h in range(1,(n+1)//2+1):
        w=n+1-h
        row=rectangle_ct(n,w,h,types)
        coeff.extend([0]*max(0,len(row)-len(coeff)))
        for j,c in enumerate(row):
            coeff[j]+=c
    return coeff


def degree_by_integer_evaluation(coeff):
    """Read the degree without floating-point logs; see the proof."""
    b=sum(coeff).bit_length()
    value=0
    for c in reversed(coeff):
        value=(value<<b)+c
    return (value.bit_length()-1)//b


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('areas',nargs='+',type=int)
    ap.add_argument('--out',type=Path)
    args=ap.parse_args()
    result={}
    for n in args.areas:
        coeff=polynomial(n)
        m=degree_by_integer_evaluation(coeff)
        result[n]={'n':n,'M':m,'coefficients_from_constant_up':coeff}
        print(f'M({n}) = deg P_{n} = {m}',flush=True)
    if args.out:
        args.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')

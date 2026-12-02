"""Independently settle the four numerical conjectures listed in OEIS A380455.

No input table, no known witness, and no import from general_solver or solve.
All areas used by this small audit are within the width limit in verify_independent.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from audit_21_22 import third
import verify_independent as ref


def diagram(points):
    w,h = max(x for x,y in points)+1,max(y for x,y in points)+1
    return [''.join('#' if (x,y) in points else '.' for x in range(w)) for y in range(h)]


def solve_area(n, prime):
    if n==17:
        return {'n':17,'maximum':1,'proof':'prime area, hence every board is itself prime'}
    divs = [d for d in range(2,n) if n%d==0]
    d=divs.pop()
    cap=sum(len(prime[e]) for e in divs)
    hits=Counter()
    for tile in prime[d]:
        boards=ref.two_copy_catalog(tile)
        if n//d==3:
            boards=third(boards,tile)
        elif n//d!=2:
            raise ValueError('audit restricted to the four conjectures')
        hits.update(boards)
    hist=Counter(hits.values())
    checked={}
    best=1
    winners=set()
    for h in sorted(hist,reverse=True):
        if h+cap<best:
            break
        local=0
        cnt=0
        for board,v in hits.items():
            if v!=h:
                continue
            pts=ref.cells(board)
            total=h+sum(len(ref.factor_types(pts,e,only=prime[e])) for e in divs)
            cnt+=1
            local=max(local,total)
            if total>best:
                best=total
                winners.clear()
            if total==best:
                winners.add(board)
        checked[h]={'boards':cnt,'largest_total_in_layer':local}
    if best<=max(1,cap):
        raise ValueError('unvisited zero-large-factor stratum may match or exceed result')
    win=min(winners)
    pts=ref.cells(win)
    sig={e:len(ref.factor_types(pts,e,only=prime[e])) for e in divs+[d]}
    if sum(sig.values())!=best:
        raise ValueError('independent witness recount failed')
    return {'n':n,'maximum':best,'number_of_inequivalent_maximizers':len(winners),
            'example':diagram(pts),'example_factor_counts_by_area':sig,
            'largest_proper_divisor':d,'prime_catalog_sizes':{e:len(prime[e]) for e in divs+[d]},
            'bound_without_largest_size':max(1,cap),'candidate_free_boards':len(hits),
            'histogram_of_number_of_largest_size_factors':dict(sorted(hist.items())),
            'all_unpruned_layers':checked}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path)
    args=ap.parse_args()
    prime=ref.catalog(8)
    result={n:solve_area(n,prime) for n in (14,15,16,17)}
    s=json.dumps(result,indent=2)
    print(s)
    if args.out:
        args.out.write_text(s+'\n',encoding='utf-8')

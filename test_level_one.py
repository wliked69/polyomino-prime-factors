"""Check the constructive classification independently of its step/endpoint logic.

python -B -m unittest -v test_level_one
python -B test_level_one.py --report level-one-checks.json
"""
import argparse
from collections import Counter
from itertools import accumulate
import json
from pathlib import Path
import unittest

from level_one import base8, base27, factor_pair_witness, level_one, schedule, square_witness
from verify_independent import animals, cells, factor_types, key


def norm(points):
    pts = frozenset(points)
    x0, y0 = min(x for x, y in pts), min(y for x, y in pts)
    return frozenset((x-x0, y-y0) for x, y in pts)


def orbit(template):
    pts = set(template)
    forms = set()
    for _ in range(4):
        forms.add(norm(pts))
        forms.add(norm((-x,y) for x,y in pts))
        pts = {(-y,x) for x,y in pts}
    return forms


def connected(board):
    seen = {next(iter(board))}
    todo = list(seen)
    while todo:
        x,y = todo.pop()
        for q in ((x+1,y), (x-1,y), (x,y+1), (x,y-1)):
            if q in board and q not in seen:
                seen.add(q)
                todo.append(q)
    return seen == board


def check_witness(tilings, templates, area):
    if len(tilings)!=2 or len(templates)!=2:
        raise ValueError('two complete tilings expected')
    seen_boards = []
    shapes = [orbit(template) for template in templates]
    if not shapes[0].isdisjoint(shapes[1]):
        raise ValueError('factor types are congruent')
    for tiles, template, forms in zip(tilings, templates, shapes, strict=True):
        board = set()
        if not connected(template):
            raise ValueError('disconnected factor')
        if len(tiles)*len(template)!=area:
            raise ValueError('wrong number of copies')
        for tile in tiles:
            if norm(tile) not in forms:
                raise ValueError('incongruent copy')
            if board.intersection(tile):
                raise ValueError('overlap')
            board.update(tile)
        if len(board)!=area or not connected(board):
            raise ValueError('wrong area or disconnected')
        seen_boards.append(board)
    if seen_boards[0]!=seen_boards[1]:
        raise ValueError('different board outlines')


def sieve(upper):
    out = [True]*(upper+1)
    out[0:2]=[False,False]
    for d in range(2,upper+1):
        if out[d]:
            for k in range(2*d,upper+1,d):
                out[k]=False
    return [i for i in range(upper+1) if out[i]]


def bar(d):
    return {(i,0) for i in range(d)}


def square_templates(p):
    return bar(p), bar(p-1) | {(2,1)}


def audit_squares(limit=127):
    primes = [p for p in sieve(limit) if p>=5]
    for p in primes:
        check_witness(square_witness(p), square_templates(p), p*p)
    return dict(primes=primes, count=len(primes), largest_area=primes[-1]**2,
                total_distinct_board_cells_checked=sum(p*p for p in primes))


def audit_steps(limit=3001):
    count=0
    for p in range(5,limit+1,2):
        if p%3==0:
            continue
        a=schedule(p)
        s=list(accumulate(a))
        if (len(a)!=p-1 or s[-1]!=1 or any(abs(d) not in (3,p-3) for d in a)
            or any(y < (p if d>0 else 1) for d,y in zip(a[1:],s[1:]))):
            raise ValueError(f'bad schedule at {p}')
        count+=1
    return dict(upper=limit, tested_odd_integers_coprime_to_3_from_5=count)


def audit_nine():
    straight, bent = key(bar(3)), key({(0,0),(1,0),(0,1)})
    counts = Counter()
    for shape in animals(9)[9]:
        hits = factor_types(cells(shape), 3)
        if not hits.issubset({straight,bent}):
            raise ValueError('not a triomino')
        label={(False,False):'neither',(True,False):'straight_only',
               (False,True):'bent_only',(True,True):'both'}[straight in hits,bent in hits]
        counts[label]+=1
    if counts['both']!=0 or sum(counts.values())!=1285:
        raise ValueError(counts)
    return {k:counts[k] for k in ('neither','straight_only','bent_only','both')}


def audit_small():
    t={(0,0),(1,0),(2,0),(1,1)}
    check_witness(base8(),(bar(2),t),8)
    # T cannot be covered by two dominoes: its chessboard counts are 3 vs. 1.
    if sorted(Counter((x+y)%2 for x,y in t).values())!=[1,3]:
        raise ValueError('not a prime T witness')
    check_witness(base27(),(bar(3),{(0,0),(1,0),(0,1)}),27)
    return [8,27]


def audit_general(limit=512):
    areas=list(range(1,limit+1))+[625,729,1024,1331,1681,2197]
    primes=set(sieve(max(areas)))
    count=0
    for n in areas:
        w=factor_pair_witness(n)
        if n in primes or n in (1,4,9):
            if w is not None:
                raise ValueError(f'spurious pair, area {n}')
            continue
        if w is None:
            raise ValueError(f'missing pair, area {n}')
        templates=[s[0] for s in w]
        for t in templates:
            if len(t) in primes:
                continue
            if len(t)!=4 or sorted(Counter((x+y)%2 for x,y in t).values())!=[1,3]:
                raise ValueError(f'primality of witness not certified: area {n}')
        check_witness(w, templates, n)
        count+=1
    return dict(consecutive_areas=[1,limit],additional_areas=areas[limit:],
                positive_pair_certificates_verified=count,negative_cases=len(areas)-count)


def compare_previous():
    data=json.loads(Path(__file__).with_name('exact-results.json').read_text(encoding='utf-8'))
    ns=sorted(map(int, data))
    for n in ns:
        row=data[str(n)]
        if not row['exact'] or (row['maximum']==1)!=level_one(n):
            raise ValueError(f'comparison failure at {n}')
    return ns


class TestLevelOne(unittest.TestCase):
    def test_all_squares_through_127(self):
        self.assertGreater(audit_squares()['count'],25)

    def test_all_step_schedules_through_3001(self):
        self.assertGreater(audit_steps()['tested_odd_integers_coprime_to_3_from_5'],900)

    def test_all_nonominoes(self):
        self.assertEqual(audit_nine()['both'],0)

    def test_base_witnesses(self):
        self.assertEqual(audit_small(),[8,27])

    def test_general_constructor(self):
        self.assertGreater(audit_general()['positive_pair_certificates_verified'],400)

    def test_previous_exact_computation(self):
        self.assertIn(23,compare_previous())

    def test_checker_rejects_corrupt_certificates(self):
        a,b=square_witness(5)
        with self.assertRaisesRegex(ValueError,'overlap'):
            check_witness((a,(b[0],)+b[:-1]),square_templates(5),25)
        shifted=tuple(frozenset((x+1,y) for x,y in tile) for tile in b)
        with self.assertRaisesRegex(ValueError,'different board outlines'):
            check_witness((a,shifted),square_templates(5),25)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--report', type=Path)
    args=ap.parse_args()
    result={'squares_geometrically_verified':audit_squares(),
            'signed_schedules_verified':audit_steps(),
            'all_1285_free_nonominoes_by_triomino_tilings':audit_nine(),
            'base_areas_geometrically_verified':audit_small(),
            'general_constructor_cases':audit_general(),
            'previous_exact_maxima_compared_at_areas':compare_previous()}
    s=json.dumps(result,indent=2)
    print(s)
    if args.report:
        args.report.write_text(s+'\n',encoding='utf-8')

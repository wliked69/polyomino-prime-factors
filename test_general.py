"""Acceptance tests for the universal solver. Run from this folder with python -B -m unittest -v test_general."""
from collections import Counter
import json
from pathlib import Path
import unittest
import general_solver as g
import reference_exact as r


ROOT=Path(__file__).resolve().parent


def parse(rows):
    return {(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c=='#'}


def free(p):
    return min(r.images(tuple(p)))


def connected(s):
    first=next(iter(s))
    seen={first}
    stack=[first]
    while stack:
        x,y=stack.pop()
        for q in ((x+1,y),(x,y+1),(x-1,y),(x,y-1)):
            if q in s and q not in seen:
                seen.add(q); stack.append(q)
    return seen==s


def verify_certificate(case,n,entry):
    case.assertEqual(n,entry['n'])
    if 'witness' not in entry:
        case.assertFalse(g.proper_divisors(n))
        case.assertEqual(entry['maximum'],int(n!=1))
        return
    board=parse(entry['witness'])
    case.assertTrue(connected(board))
    case.assertEqual(len(board),n)
    types=set()
    for f in entry['factors']:
        t=free(parse(f['tile']))
        case.assertTrue(connected(set(t)))
        case.assertEqual(len(t),f['area'])
        case.assertEqual(n%len(t),0)
        case.assertNotIn(t,types)
        types.add(t)
        # Check primality by inclusion-exclusion for every smaller proper type.
        case.assertFalse(any(r.exact_cover_count(t,q)
                             for d in r.divisors(len(t)) for q in r.shapes(d)))
        used=set()
        for part in f['placements']:
            p=set(map(tuple,part))
            case.assertEqual(len(p),len(part))
            case.assertEqual(free(p),t)
            case.assertTrue(p.isdisjoint(used))
            used.update(p)
        case.assertEqual(used,board)
    case.assertEqual(len(types),entry['maximum'])


class UniversalTests(unittest.TestCase):
    def test_all_small_outlines_and_inclusion_exclusion(self):
        self.assertEqual([len(r.shapes(n)) for n in range(1,9)],[1,1,2,5,12,35,108,369])
        for n in range(1,9):
            with self.subTest(n=n):
                self.assertEqual(g.solve(n)['maximum'],r.maximum(n))

    def test_inclusion_exclusion_counts_not_just_existence(self):
        board=tuple(parse(['###','###']))
        bar=free(parse(['##']))
        self.assertEqual(r.exact_cover_count(board,bar),3)
        self.assertEqual(r.exact_cover_count(board,free(parse(['##','#.']))),2)
        self.assertEqual(r.exact_cover_count(tuple(parse(['###','#.#','###'])),bar),2)
        self.assertEqual(r.exact_cover_count(tuple(),bar),1)

    def test_all_gluings_small_are_the_actual_multiples(self):
        # This includes more than two copies and tile types that are not prime.
        for n,d in ((6,2),(6,3),(8,4)):
            geo=g.Geometry(n)
            for t in r.shapes(d):
                all_boards={free(geo.unpack(m)) for m in geo.multiples(t,n//d) if geo.keep(m)}
                want={b for b in r.shapes(n) if r.exact_cover_count(b,t)}
                self.assertEqual(all_boards,want)

    def test_zero_first_area_branch_really_can_win(self):
        # With this order the first stratum tops out at 2, not the true 4.
        ans=g.solve(12,visit_order=[4,6,3,2])
        self.assertEqual([(s['d'],s['after']) for s in ans['strata']],[(4,2),(6,4)])
        self.assertEqual(ans['maximum'],g.solve(12)['maximum'])
        verify_certificate(self,12,ans)

    def test_no_bit_stride_or_small_cutoff(self):
        geo=g.Geometry(70)
        bar=g.norm((x,0) for x in range(35))
        b=g.norm((x,0) for x in range(70))
        self.assertIn(geo.pack(b),geo.multiples(bar,2))
        self.assertEqual(len(geo.cover(b,bar)),2)
        self.assertEqual(g.solve(1009)['maximum'],1)
        self.assertEqual(g.solve(1)['maximum'],0)
        with self.assertRaises(ValueError):
            g.solve(0)

    def test_full_saved_runs_and_each_tiling(self):
        data=json.loads((ROOT/'exact-results.json').read_text(encoding='utf-8'))
        ref=json.loads((ROOT/'next-independent.json').read_text(encoding='utf-8'))
        earlier=[1,1,1,1,3,1,2,1,5,1,4,1,10,3,12,1,17,1,22]
        self.assertEqual([data[str(n)]['maximum'] for n in range(2,21)],earlier)
        self.assertEqual(set(data),{str(n) for n in range(1,24)}|{'1009'})
        for n in (21,22):
            self.assertEqual(data[str(n)]['maximum'],ref[str(n)]['maximum'])
        for n,entry in data.items():
            with self.subTest(n=n):
                verify_certificate(self,int(n),entry)
        self.assertEqual(Counter(f['area'] for f in data['22']['factors']),{11:50})


if __name__=='__main__':
    unittest.main()

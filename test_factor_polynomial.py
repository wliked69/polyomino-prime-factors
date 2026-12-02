"""Checks of the entire polynomial, not just a few of its degrees."""
from itertools import combinations
from math import factorial
import unittest

import factor_polynomial as f


class TestFactorPolynomial(unittest.TestCase):
    def test_sparse_multivariate_power_is_ordered(self):
        self.assertEqual(f.squarefree_power([1,2,4],2),{3:2,5:2,6:2})
        self.assertEqual(f.squarefree_power([3,6],2),{})

    def test_full_rectangle_coefficients_by_hand(self):
        # On a 2-by-3 board the unordered counts for D,I3,L3 are 3,1,2.
        # So C(z) = 63 + (1+18z)(1+2z)(1+4z), including unused supports.
        self.assertEqual(f.rectangle_ct(6,3,2,f.proper_catalog(6)),[64,24,116,144])

    def test_matches_literal_subsets_including_disconnected(self):
        # Independent contraction: all subsets of a 2-by-4 grid; within each
        # subset choose unordered placements and count only disjoint unions.
        ts=f.proper_catalog(6)
        placements=[list(f.placements(4,2,t)) for t in ts]
        coeff=[0]*(len(ts)+1)
        for s in range(1<<8):
            poly=[1]
            for t,ps in zip(ts,placements,strict=True):
                qs=6//len(t)
                a=0
                for combo in combinations(ps,qs):
                    u=0
                    for p in combo:
                        if p&u:
                            break
                        u|=p
                    else:
                        a+=int(u==s)
                a*=factorial(qs)
                poly=[x+y for x,y in zip(poly+[0],[0]+[a*c for c in poly])]
            for k,c in enumerate(poly):
                coeff[k]+=c
        self.assertEqual(f.rectangle_ct(6,4,2,ts),coeff)

    def test_known_degrees_and_catalog(self):
        self.assertEqual([len(f.polynomial(n))-1 for n in range(1,10)],
                         [0,1,1,1,1,3,1,2,1])
        self.assertEqual(sorted(map(len,f.proper_catalog(8))),[2,4])

    def test_integer_readout_against_separate_geometric_solver(self):
        from general_solver import solve
        for n in range(1,12):
            coeff=f.polynomial(n)
            self.assertEqual(f.degree_by_integer_evaluation(coeff),len(coeff)-1)
            self.assertEqual(len(coeff)-1,solve(n)['maximum'])


if __name__=='__main__':
    unittest.main()

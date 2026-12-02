"""Independent small-case checks and regression tests for the finite and comb proofs."""
import unittest
from collections import Counter
import comb
import solve as fast
import verify_independent as ref


def as_cells(rows, letter='#'):
    return {(x,y) for y,row in enumerate(rows) for x,c in enumerate(row) if c==letter}


def neighbors_reach(shape):
    stack = [next(iter(shape))]
    seen = set(stack)
    while stack:
        x,y = stack.pop()
        for q in ((x+1,y),(x-1,y),(x,y-1),(x,y+1)):
            if q in shape and q not in seen:
                seen.add(q)
                stack.append(q)
    return seen == shape


class FactorTests(unittest.TestCase):
    def test_free_animals_and_primes_small(self):
        shapes = fast.all_shapes(8)
        self.assertEqual([len(s) for s in shapes.values()], [1,1,2,5,12,35,108,369])
        primes = fast.prime_catalog(shapes)
        self.assertEqual([len(s) for s in primes.values()], [1,2,1,12,5,108,145])
        ring = as_cells(['###','#.#','###'])
        self.assertIn(fast.canonical(ring), shapes[8])  # holes not discarded
        self.assertIsNotNone(fast.tiling(fast.norm(ring), fast.canonical(((0,0),(0,1)))))

    def test_eight_all_free_boards(self):
        lib = ref.animals(8)
        prime = ref.catalog(4)
        counts = Counter()
        for board in lib[8]:
            pts = ref.cells(board)
            proper = sum(len(ref.factor_types(pts,d,only=prime[d])) for d in (2,4))
            counts[max(1,proper)] += 1
        self.assertEqual(counts, {1:365, 2:4})
        # This two-row example certifies the lower bound by inspection.
        tri = ['AAAB.', '.ABBB']
        dom = ['AABB.', '.CCDD']
        self.assertEqual(ref.key(as_cells(tri,'A')), ref.key(as_cells(tri,'B')))
        self.assertIn(ref.key(as_cells(tri,'A')),prime[4])
        self.assertEqual(set.union(*(as_cells(tri,c) for c in 'AB')),
                         set.union(*(as_cells(dom,c) for c in 'ABCD')))
        self.assertTrue(all(ref.key(as_cells(dom,c)) in prime[2] for c in 'ABCD'))

    def test_twelve_by_independent_full_half_branch(self):
        prime = ref.catalog(6)
        h = Counter()
        for t in prime[6]:
            h.update(ref.two_copy_catalog(t))
        self.assertEqual(len(h),291)
        scores = [cnt + sum(len(ref.factor_types(ref.cells(b),d,only=prime[d])) for d in (2,3,4))
                  for b,cnt in h.items()]
        self.assertEqual(max(scores),4)
        self.assertEqual(sum(len(prime[d]) for d in (2,3,4)),4)

    def test_join_matches_literal_edges(self):
        p = fast.canonical(as_cells(['##.', '.##']))
        f = fast.multiples(p,2)
        q = ref.key(p)
        self.assertEqual({ref.key(fast.decode(m)) for m in f}, ref.two_copy_catalog(q))

    def test_constructed_exponential_family(self):
        for p in (7,11,13,17,19,23,29,31):
            k = p//3
            unique = set()
            target = comb.construction(p,0)[0]
            for bits in range(1<<k):
                board,a,b = comb.construction(p,bits)
                self.assertTrue(a.isdisjoint(b))
                self.assertEqual((len(a),len(b),len(board)),(p,p,2*p))
                self.assertEqual(board, target)
                self.assertTrue(neighbors_reach(a) and neighbors_reach(b))
                self.assertEqual(fast.canonical(a),fast.canonical(b))
                unique.add(fast.canonical(a))
            self.assertEqual(len(unique), 1<<k)


if __name__ == '__main__':
    unittest.main()

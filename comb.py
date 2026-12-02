"""Explicit exponential lower bound for prime factors of a 2p-cell polyomino."""
from math import isqrt


def construction(p, bits):
    """Return a board and two congruent p-cell pieces. No enumerator needed."""
    if p < 7 or any(p % d == 0 for d in range(2, isqrt(p)+1)):
        raise ValueError('p must be a prime >= 7')
    k, r = divmod(p, 3)
    if not 0 <= bits < (1 << k):
        raise ValueError('bits must select one of 2^k choices')
    w = 2*k
    mid = {(i if (bits >> i) & 1 else w-1-i, 0) for i in range(k)}
    a = mid | {(i,1) for i in range(w)} | {(i,2) for i in range(r)}
    b = {(w-1-x,-y) for x,y in a}
    return a|b, a, b


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('prime',type=int)
    ap.add_argument('bits',type=int,default=0,nargs='?')
    args = ap.parse_args()
    box,top,bottom = construction(args.prime,args.bits)
    for y in range(2,-3,-1):
        print(''.join('A' if (x,y) in top else 'B' if (x,y) in bottom else '.'
                      for x in range(2*(args.prime//3))))

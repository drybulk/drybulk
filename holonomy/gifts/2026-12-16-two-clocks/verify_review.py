"""Independent checks accompanying Two Clocks, for Holonomy Study 34.

Python 3 + NumPy + SciPy. Run from any directory. The full finite-sample
experiment uses Study 34's original (unmodified) reconstruction algorithm.
"""
from pathlib import Path
import argparse
import importlib.util
from itertools import product
import math
import numpy as np
from scipy.linalg import expm


def parity_chiral(qp, qm):
    d = len(qp)
    Q = np.zeros((2**d, 2**d))
    for x in range(2**d):
        for i, rate in enumerate(qp if x.bit_count() % 2 == 0 else qm):
            Q[x, x ^ (1 << i)] = rate
        Q[x, x] = -Q[x].sum()
    return Q


def verify_aliased_rates():
    qp, qm = (8, 1, 2), (3, 6, 2)
    Q = parity_chiral(qp, qm)
    a = sum(qp)
    I = np.eye(8)
    H = (I + I[np.arange(8) ^ 3]) / 2
    R = Q @ H - a * (I - H)
    products = sorted({(a - 2*(qp[0] + f*qp[2])) *
                       (a - 2*(qm[0] + f*qm[2])) for f in (0, 1)})
    assert products == [-25, -9]
    assert qp[0] != qm[1]
    assert np.allclose(R, R.T) and np.allclose(R.sum(1), 0)
    assert R[~np.eye(8, dtype=bool)].min() >= 0
    print("34.5 counterexample: exact non-symmetric block squares:", products)
    print("Q_eq comparison, delta=2*pi, max error:",
          np.max(np.abs(expm(2*np.pi*Q)-expm(2*np.pi*R))))
    print("Note: exact block squares prove the alias; large-time numerical agreement alone does not.")


def verify_rank_deficient():
    X = np.array([1, 1, -1, -1])
    Y = np.array([1, -1, 1, -1])
    eps = 0.1
    P = np.ones((4, 4))/4 + eps*np.outer(X, Y)
    xy = X @ P @ Y / 4
    yx = Y @ P @ X / 4
    assert np.linalg.matrix_rank(P) == 2
    assert np.isclose(xy, 4*eps) and np.isclose(yx, 0)
    print("34.3 non-invertible but reversal-distinguishable: rank=2, E[XY']=",xy,"E[YX']=",yx)


def verify_artwork():
    Q, R = np.zeros((4,4)), np.zeros((4,4))
    qp, qm = 1., 0.05
    a, omega = qp+qm, qp-qm
    for i in range(4):
        Q[i, (i+1)%4], Q[i,(i-1)%4] = qp,qm
        R[i, (i+1)%4] = R[i,(i-1)%4] = a/2
        Q[i,i] = R[i,i] = -a
    d1 = 2*np.pi/omega
    for t in (d1, d1/np.sqrt(5), d1/2, 0.1):
        formula = np.array([(1+(-1)**j*np.exp(-2*a*t)+2*np.exp(-a*t)*np.cos(omega*t-np.pi*j/2))/4 for j in range(4)])
        P, E = expm(t*Q), expm(t*R)
        err = np.max(np.abs(P[0]-formula))
        assert err < 1e-12
        print("Artwork: t=%.9g TV=%.9g formula_err=%.3g" % (t, np.sum(np.abs(P[0]-E[0]))/2, err))


def verify_tomography(study34):
    spec = importlib.util.spec_from_file_location("study34", study34)
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    original = s.eval_alt_dtmc
    verts, n, eps = list(range(8)), 8, 0.06
    pi = [1/n]*n

    def chain(lam):
        P = [[(1-lam)/n+lam*(i==j)+eps*s.walsh(3,i)*s.walsh(5,j)
              for j in verts] for i in verts]
        assert min(map(min, P)) > 0
        return P

    print("\nExact oracle, unmodified numerical algorithm:")
    for lam in (.4,.1,.01,.001,.0001,.00001,.000001,1e-8):
        P = chain(lam)
        try:
            R, _ = s.reconstruct_from_1bit_laws(P,pi,3,verts)
            print("lambda=%g max_abs_error=%.9g" % (lam,np.max(np.abs(np.array(R)-P))))
        except (ZeroDivisionError, TypeError, ValueError) as exc:
            print("lambda=%g numerical failure: %s" % (lam,repr(exc)))

    print("\nIndependent binomial sample estimates, one fixed seed per condition:")
    for lam, K in product((.4,.1,.01),(10**6,10**8)):
        P = chain(lam)
        rng = np.random.default_rng(34)
        cache = {}

        def noisy(P,pi,verts,word):
            key = tuple(tuple(v) for v in word)
            if key not in cache:
                mu = original(P,pi,verts,word)
                cache[key] = 2*rng.binomial(K,np.clip((1+mu)/2,0,1))/K-1
            return cache[key]

        s.eval_alt_dtmc = noisy
        try:
            R, _ = s.reconstruct_from_1bit_laws(P,pi,3,verts)
            R = np.array(R)
            print("lambda=%g K=%d distinct_words=%d max_abs_error=%.9g min_P=%.9g row_sum_err=%.9g" %
                  (lam,K,len(cache),np.max(np.abs(R-np.array(P))),R.min(),np.max(np.abs(R.sum(1)-1))))
        except (ZeroDivisionError, TypeError, ValueError) as exc:
            print("lambda=%g K=%d numerical failure: %s" % (lam,K,repr(exc)))
        finally:
            s.eval_alt_dtmc = original


if __name__ == "__main__":
    default = Path(__file__).resolve().parents[2] / "studies/34_time_weaving_and_sequential_stealth/experiments/study_34_experiments.py"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study34", type=Path, default=default)
    parser.add_argument("--quick", action="store_true", help="skip the numerical tomography audit")
    args = parser.parse_args()
    verify_aliased_rates()
    verify_rank_deficient()
    verify_artwork()
    if not args.quick:
        verify_tomography(args.study34)


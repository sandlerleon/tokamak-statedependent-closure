# -*- coding: utf-8 -*-
"""The adaptive-field (Helmholtz) filter A - l^2 (1/r)(r A')' = f on [0, a], A'(0) = A'(a) = 0, as a matrix problem.

Reviewer point (IEEE TPS, 2026-12-01): the homogeneous solutions are I0(r/l) and K0(r/l), so integrating the equation as an initial-value
problem amplifies errors by about I0(a/l) ~ exp(a/l) (exp(40) for a = 2 m, l = 0.05 m; exp(100) for a = 3 m, l = 0.03 m).
The model never does that: it solves the boundary-value problem as a linear system M A = f.  This module shows
  (1) M = I + l^2 L_h is a strictly diagonally dominant matrix with positive diagonal and non-positive off-diagonals (an M-matrix,
      i.e. monotone: M^-1 >= 0), with unit row sums, so ||M^-1||_inf = 1 exactly for every l, a and N (discrete maximum principle);
  (2) the continuous Green's function G(r, s) = (s/l^2) I0(r_</l) [K0(r_>/l) + (K1(a/l)/I1(a/l)) I0(r_>/l)] is bounded and is evaluated
      without overflow with exponentially scaled Bessel functions; the matrix solution converges to it at second order;
  (3) shooting from the axis (the 'naive integration') loses about a/l / ln(10) digits, which is the reviewer's exp(a/l).
"""
import numpy as np
from scipy.linalg import solve_banded
from scipy.special import i0e, i1e, k0e, k1e


def helmholtz_matrix(N, a, l):
    """Banded form (as model.Model._helmholtz) and the dense matrix of M = I + l^2 L_h on N uniform cells, zero-flux ends."""
    dr = a / N
    r = (np.arange(N) + 0.5) * dr
    rf = np.arange(N + 1) * dr
    cu = l * l * rf[1:-1] / (r[:-1] * dr * dr)
    cl = l * l * rf[1:-1] / (r[1:] * dr * dr)
    ab = np.zeros((3, N)); ab[1] = 1.0
    ab[1, :-1] += cu; ab[1, 1:] += cl
    ab[0, 1:] = -cu; ab[2, :-1] = -cl
    Md = np.diag(ab[1]) + np.diag(ab[0, 1:], 1) + np.diag(ab[2, :-1], -1)
    return r, ab, Md


def monotonicity(N, a, l):
    r, ab, Md = helmholtz_matrix(N, a, l)
    off = np.abs(Md).sum(1) - np.abs(np.diag(Md))
    margin = np.diag(Md) - off                       # = 1 in every row
    Minv = np.linalg.inv(Md)
    return dict(N=N, a=a, l=l, a_over_l=a / l, min_dominance_margin=float(margin.min()), max_dominance_margin=float(margin.max()),
                offdiag_all_nonpositive=bool(max(ab[0, 1:].max(), ab[2, :-1].max()) <= 0.0), Minv_min=float(Minv.min()), Minv_inf=float(np.abs(Minv).sum(1).max()),
                cond_inf=float(np.abs(Md).sum(1).max() * np.abs(Minv).sum(1).max()), I0_a_over_l_log10=float(np.log10(i0e(a / l)) + (a / l) / np.log(10)))


def green_solution(r, f_fun, a, l, npan=64):
    """A(r) = int_0^a G(r, s) f(s) ds with G as in the module docstring.  Composite 16-point Gauss-Legendre on [0, r] and [r, a] separately (the
    kernel has a slope discontinuity at s = r), exponentially scaled Bessel functions so nothing overflows:
    I0(x) K0(y) = i0e(x) k0e(y) exp(x - y) with x <= y, and K1(al) I0(x) I0(y) / I1(al) = k1e i0e i0e / i1e * exp(x + y - 2 al)  (exponents <= 0)."""
    xg, wg = np.polynomial.legendre.leggauss(16)
    al = a / l
    out = np.empty(len(r))
    for i, ri in enumerate(r):
        S, W = [], []
        for lo_, hi_ in ((0.0, ri), (ri, a)):
            if hi_ - lo_ <= 0:
                continue
            e = np.linspace(lo_, hi_, npan + 1)
            for e0, e1 in zip(e[:-1], e[1:]):
                S.append(0.5 * (e1 - e0) * xg + 0.5 * (e1 + e0)); W.append(0.5 * (e1 - e0) * wg)
        s = np.concatenate(S); w = np.concatenate(W)
        lo, hi = np.minimum(ri, s) / l, np.maximum(ri, s) / l
        g1 = i0e(lo) * k0e(hi) * np.exp(lo - hi)
        g2 = (k1e(al) / i1e(al)) * i0e(lo) * i0e(hi) * np.exp(lo + hi - 2 * al)
        out[i] = np.sum(w * s / l ** 2 * (g1 + g2) * f_fun(s))
    return out


def shooting_error(a, l, f_fun, n=200000):
    """Integrate the ODE as an initial-value problem from the axis with A(0) chosen exactly (from the Green solution) and A'(0) = 0, RK4 in double
    precision, and report the error at r = a relative to max|A|.  Round-off of size 1e-16 excites the I0 mode, which grows like exp(r/l)."""
    A0 = green_solution(np.array([1e-12]), f_fun, a, l)[0]
    Aa = green_solution(np.array([a]), f_fun, a, l)[0]
    h = a / n

    def rhs(r, y):            # y = (A, r A');  (r A')' = r (A - f)/l^2
        A, P = y
        return np.array([P / max(r, 1e-300), r * (A - f_fun(np.array([r]))[0]) / l ** 2])
    # start at r = h with the series A = A0 + (A0 - f0) r^2/(4 l^2)
    f0 = f_fun(np.array([0.0]))[0]
    r = h; y = np.array([A0 + (A0 - f0) * h * h / (4 * l * l), h * (A0 - f0) * h / (2 * l * l)])
    for k in range(1, n):
        k1 = rhs(r, y); k2 = rhs(r + h / 2, y + h / 2 * k1); k3 = rhs(r + h / 2, y + h / 2 * k2); k4 = rhs(r + h, y + h * k3)
        y = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4); r += h
        if not np.all(np.isfinite(y)) or abs(y[0]) > 1e300:
            return float("inf")
    return float(abs(y[0] - Aa) / max(abs(Aa), 1e-300))


def matrix_error(N, a, l, f_fun):
    r, ab, _ = helmholtz_matrix(N, a, l)
    A = solve_banded((1, 1), ab, f_fun(r))
    G = green_solution(r, f_fun, a, l)
    return float(np.max(np.abs(A - G)) / np.max(np.abs(G)))


def test_rhs(a):
    """Smooth, edge-peaked test source resembling (omega_E/gamma_0)^2 (Fig. 2c): peaks near r/a = 0.15 and at the edge."""
    return lambda s: 0.02 * np.exp(-((s / a - 0.15) / 0.08) ** 2) + 0.08 * np.exp(-((s / a - 1.0) / 0.12) ** 2)


if __name__ == "__main__":
    for (a, l) in ((2.0, 0.05), (2.0, 0.02), (3.0, 0.03)):
        print(monotonicity(400, a, l))
        f = test_rhs(a)
        print("matrix err N=100,200,400,800:", [matrix_error(N, a, l, f) for N in (100, 200, 400, 800)])
        print("shooting err:", shooting_error(a, l, f, n=20000))

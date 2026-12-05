# -*- coding: utf-8 -*-
"""Physics of Plasmas revision (2026-12): new experiments answering the IEEE TPS review (Helmholtz filter, matrix theory of the edge instability)
and extending the analysis. Writes ../results_pop.json.   python revision_pop.py [block ...]   (blocks: filter local filters perturb dynamic floor)

P1 filter   : shooting vs matrix vs Green-function vs Fourier-Bessel solutions of the adaptive-field equation; manufactured solution; monotonicity,
              ||M^-1||_inf, positivity, kappa_2 = 1 + l^2 lambda_max over a/l = 5 ... 500 and N = 50 ... 3200.
P2 local    : edge number P_e = |dPhi/dT''| / (dr dPhi/dT') of the local closure at the onset of the grid-scale instability, N = 50 ... 800.
P3 filters  : Helmholtz, repeated Helmholtz and Gaussian (heat-semigroup) filters matched at the half-amplitude wavenumber (transfer function 1/2); Q, leading eigenvalue.
P4 perturb  : weak-suppression expansion T = T0 + eps T1, eps = s_c^-2: C1 = dQ/d eps from the linearised steady problem vs the fitted coefficient.
P5 dynamic  : finite-response adaptive field tau_A dA/dt = S(T) - (I + l^2 L_h) A coupled to the heat equation; spectrum vs tau_A / tau_E.
P6 floor    : generalised floor families (critical floor ((m-1)/(m+1))^2 and m e^{-(m+1)/m}/(1+...)), admissibility margin, direct rotation solves.
"""
import json
import os
import sys
import time

import numpy as np
from scipy.linalg import eigvalsh_tridiagonal, solve_banded
from scipy.special import j0, j1, jn_zeros

import filter_matrix as FM
import model as M
import stability as S
import theory as TH

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
OUTF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", os.environ.get("POP_OUT", "results_pop.json"))
RES = json.load(open(OUTF, encoding="utf-8")) if os.path.exists(OUTF) else {}
t0 = time.time()
SC_STEPS = (4.0, 2.0, 1.0, 0.7, 0.5, 0.4, 0.3, 0.2, 0.15, 0.1, 0.07, 0.05, 0.04, 0.03, 0.02)


def log(msg):
    print("[%5.0f s] %s" % (time.time() - t0, msg), flush=True)
    json.dump(RES, open(OUTF, "w", encoding="utf-8"), default=float, indent=1)


def steady(N, sc, P_aux=40.0, T_init=None, **kw):
    m = M.Model(N, **kw)
    T, _ = M.solve(m, P_aux, None, dt=0.05, maxit=300, tol=1e-9)
    if sc is not None:
        for s_ in [x for x in SC_STEPS if x > sc] + [sc]:
            T, ok = S.steady_newton(m, s_, T, P_aux)
            if not ok:
                return m, T, False
    return m, T, True


# ----------------------------------------------------------------------------------------------------------------- P1 the filter as a matrix problem
def fourier_bessel(r, f_fun, a, l, nmodes=600, nq=20000):
    """A = sum_n f_n/(1 + l^2 k_n^2) J0(k_n r), k_0 = 0, J1(k_n a) = 0 (zero-flux end); coefficients by r-weighted Gauss quadrature."""
    k = np.concatenate([[0.0], jn_zeros(1, nmodes) / a])
    xg, wg = np.polynomial.legendre.leggauss(16)
    e = np.linspace(0, a, nq // 16 + 1)
    s = np.concatenate([0.5 * (e1 - e0) * xg + 0.5 * (e1 + e0) for e0, e1 in zip(e[:-1], e[1:])])
    w = np.concatenate([0.5 * (e1 - e0) * wg for e0, e1 in zip(e[:-1], e[1:])])
    fs = f_fun(s)
    out = np.zeros_like(r)
    for kn in k:
        phi_s = j0(kn * s)
        norm = np.sum(w * s * phi_s ** 2)
        fn = np.sum(w * s * phi_s * fs) / norm
        out += fn / (1 + (l * kn) ** 2) * j0(kn * r)
    return out


def block_filter():
    cases = [(0.5, 0.10), (1.0, 0.05), (2.0, 0.05), (3.0, 0.03), (3.0, 0.01), (5.0, 0.01)]
    Ns = [50, 100, 200, 400, 800, 1600, 3200]
    j11 = jn_zeros(1, 1)[0]
    rows = []
    rng = np.random.default_rng(20261205)
    for a, l in cases:
        k1 = j11 / a; eps = 0.5
        A_ex = lambda r: 1 + eps * j0(k1 * r)
        S_ex = lambda r: 1 + eps * (1 + (l * k1) ** 2) * j0(k1 * r)
        edge = FM.test_rhs(a)
        row = dict(a=a, l=l, a_over_l=a / l, log10_I0=float(np.log10(FM.i0e(a / l)) + (a / l) / np.log(10)), N=[], err_mms_max=[], err_mms_L2=[],
                   err_edge_green=[], inv_inf=[], min_A_random=[], kappa2=[], h_over_l=[])
        for N in Ns:
            r, ab, _ = FM.helmholtz_matrix(N, a, l) if N <= 800 else (None, None, None)
            if ab is None:                                     # banded only (no dense) for large N
                dr = a / N; r = (np.arange(N) + 0.5) * dr; rf = np.arange(N + 1) * dr
                cu = l * l * rf[1:-1] / (r[:-1] * dr * dr); cl = l * l * rf[1:-1] / (r[1:] * dr * dr)
                ab = np.zeros((3, N)); ab[1] = 1.0; ab[1, :-1] += cu; ab[1, 1:] += cl; ab[0, 1:] = -cu; ab[2, :-1] = -cl
            A = solve_banded((1, 1), ab, S_ex(r))
            e = A - A_ex(r)
            row["N"].append(N); row["h_over_l"].append(a / N / l)
            row["err_mms_max"].append(float(np.max(np.abs(e))))
            row["err_mms_L2"].append(float(np.sqrt(np.sum(r * e ** 2) / np.sum(r))))
            row["inv_inf"].append(float(np.max(solve_banded((1, 1), ab, np.ones(N)))))      # = ||M^-1||_inf because M^-1 >= 0
            amin = min(float(solve_banded((1, 1), ab, rng.random(N) * (rng.random(N) < 0.05)).min()) for _ in range(5))
            row["min_A_random"].append(amin)                                                # sparse non-negative random sources
            # kappa_2 of the symmetrised matrix W^1/2 M W^-1/2 (W = diag(r)): same eigenvalues as M
            d = ab[1]; off = -np.sqrt(ab[0, 1:] * ab[2, :-1])
            ev = eigvalsh_tridiagonal(d, off, select="i", select_range=(N - 1, N - 1))
            ev0 = eigvalsh_tridiagonal(d, off, select="i", select_range=(0, 0))
            row["kappa2"].append(float(ev[0] / ev0[0]))
            if N <= 800:
                G = FM.green_solution(r, edge, a, l, npan=32)
                row["err_edge_green"].append(float(np.max(np.abs(solve_banded((1, 1), ab, edge(r)) - G)) / np.max(np.abs(G))))
        o = np.log2(np.array(row["err_mms_max"][:-1]) / np.array(row["err_mms_max"][1:]))
        row["order_mms"] = o.tolist()
        row["shooting_rel_err"] = FM.shooting_error(a, l, edge, n=int(max(20000, 40 * a / l)))
        if a == 2.0 and l == 0.05:
            rr = np.linspace(0.01, a, 200)
            G = FM.green_solution(rr, edge, a, l, npan=64)
            FB = fourier_bessel(rr, edge, a, l)
            row["green_vs_fourier_bessel"] = float(np.max(np.abs(G - FB)) / np.max(np.abs(G)))
            row["profile"] = dict(r=rr.tolist(), source=edge(rr).tolist(), green=G.tolist(), fb=FB.tolist())
        rows.append(row)
        log("P1 a=%g l=%g: mms err %s orders %s inv %s kappa2 %s shoot %s" % (a, l, ["%.1e" % x for x in row["err_mms_max"]], np.round(o, 2),
                                                                                ["%.3f" % x for x in row["inv_inf"]][:3], ["%.0f" % x for x in row["kappa2"]][:3], row["shooting_rel_err"]))
    # amplification of an axis perturbation under shooting (initial-value integration), measured
    amp = []
    for a, l in cases[:4]:
        f0 = lambda s: np.zeros_like(s)
        n = int(max(20000, 40 * a / l)); h = a / n
        y = np.array([1.0 + 1e-0 * 0, 0.0])    # homogeneous: A(0) = 1 -> A = I0(r/l)
        r = 1e-12; Aval = 1.0; P = 0.0
        for k in range(n):
            def rhs(rr, yy):
                return np.array([yy[1] / max(rr, 1e-300), rr * yy[0] / l ** 2])
            if k == 0:
                y = np.array([1 + h * h / (4 * l * l), h * h / (2 * l * l)]); r = h; continue
            k1_ = rhs(r, y); k2_ = rhs(r + h / 2, y + h / 2 * k1_); k3_ = rhs(r + h / 2, y + h / 2 * k2_); k4_ = rhs(r + h, y + h * k3_)
            y = y + h / 6 * (k1_ + 2 * k2_ + 2 * k3_ + k4_); r += h
        amp.append(dict(a=a, l=l, measured_log10=float(np.log10(abs(y[0]))), I0_log10=float(np.log10(FM.i0e(a / l)) + (a / l) / np.log(10))))
    RES["filter"] = dict(rows=rows, amplification=amp)
    log("P1 amplification: %s" % amp)


# ----------------------------------------------------------------------------------------------------------------- P2 matrix theory of the local closure
def edge_number(m, T, sc):
    """P_e = |dPhi/dT''| / (dr dPhi/dT') at the last cell centre, from the quadratic through (a, T_a), (r_N, T_N), (r_N-1, T_N-1)."""
    import ellipticity as E
    a, dr = m.p["a"], m.dr
    c = np.polyfit([a, m.r[-1], m.r[-2]], [m.p["Ta"], T[-1], T[-2]], 2)
    rr = a - 0.5 * dr
    t, t1, t2 = np.polyval(c, rr), np.polyval(np.polyder(c), rr), 2 * c[0]
    h1, h2 = 1e-6 * abs(t1), 1e-6 * max(abs(t2), 1.0)
    d1 = (E.flux(rr, t, t1 + h1, t2, sc) - E.flux(rr, t, t1 - h1, t2, sc)) / (2 * h1)
    d2 = (E.flux(rr, t, t1, t2 + h2, sc) - E.flux(rr, t, t1, t2 - h2, sc)) / (2 * h2)
    return float(abs(d2 / d1) / dr), float(d2 / d1)


def block_local():
    grid = [1.0, 0.7, 0.5, 0.4, 0.35, 0.3, 0.25, 0.2, 0.15, 0.1]
    out = {}
    for N in (50, 100, 200, 400, 800):
        m = M.Model(N, reg_length=0.0)
        T, _ = M.solve(m, 40.0, None, dt=0.05, maxit=300, tol=1e-9)
        rows, Tc = [], {}
        for sc in grid:
            T, ok = S.steady_newton(m, sc, T)
            if not ok:
                break
            Pe, eps_len = edge_number(m, T, sc)
            lam = S.leading_eigenvalue(m, T, sc)[0] if N <= 400 else None
            Tc[sc] = T.copy()
            rows.append(dict(sc=sc, Pe=Pe, eps_len=eps_len, lam1=lam))
        # onset by bisection on the leading eigenvalue (N <= 400) and on P_e = 1 (all N)
        def bis(fun, lo, hi, Tg):
            for _ in range(14):
                mid = 0.5 * (lo + hi)
                Tm, ok = S.steady_newton(m, mid, Tg)
                if not ok:
                    break
                if fun(Tm, mid):
                    lo = mid
                else:
                    hi, Tg = mid, Tm
            return 0.5 * (lo + hi), Tg
        scs = [r_["sc"] for r_ in rows]
        res = dict(rows=rows)
        unst = [r_["sc"] for r_ in rows if r_["Pe"] >= 1.0]
        if unst:
            lo = max(unst); hi = min(s_ for s_ in scs if s_ > lo)
            res["sc_Pe1"], _ = bis(lambda Tm, s_: edge_number(m, Tm, s_)[0] >= 1.0, lo, hi, Tc[hi])
        if N <= 400:
            unl = [r_["sc"] for r_ in rows if r_["lam1"] >= 0]
            if unl:
                lo = max(unl); hi = min(s_ for s_ in scs if s_ > lo)
                res["sc_lin"], Tg = bis(lambda Tm, s_: S.leading_eigenvalue(m, Tm, s_)[0] >= 0, lo, hi, Tc[hi])
                res["Pe_at_onset"] = edge_number(m, Tg, res["sc_lin"])[0]
        out[str(N)] = res
        log("P2 N=%d: sc(Pe=1)=%s sc_lin=%s Pe@onset=%s" % (N, res.get("sc_Pe1"), res.get("sc_lin"), res.get("Pe_at_onset")))
    Ns = np.array([50, 100, 200, 400, 800]); sp = np.array([out[str(n)].get("sc_Pe1", np.nan) for n in Ns])
    ok = np.isfinite(sp)
    out["exponent_Pe1"] = float(np.polyfit(np.log(Ns[ok][1:]), np.log(sp[ok][1:]), 1)[0])
    RES["local_matrix"] = out
    log("P2 exponent of s_c(Pe=1) vs N: %.3f" % out["exponent_Pe1"])


# ----------------------------------------------------------------------------------------------------------------- P3 filter comparison
def block_filters():
    out = []
    for kind in ("helmholtz", "helmholtz2", "gauss"):
        for N in (200, 400):
            m0 = M.Model(N, reg_length=0.05, filter=kind)
            T, _ = M.solve(m0, 40.0, None, dt=0.05, maxit=300, tol=1e-9)
            Q0 = M.diagnostics(m0, T, 40.0, None)["Q"]
            for sc in (0.3, 0.1, 0.05):
                m, T1, ok = steady(N, sc, reg_length=0.05, filter=kind)
                d = M.diagnostics(m, T1, 40.0, sc)
                lam = S.leading_eigenvalue(m, T1, sc)[0] if N == 200 else None
                out.append(dict(filter=kind, N=N, sc=sc, ok=bool(ok), Q=float(d["Q"]), dQ=float(d["Q"] / Q0 - 1), T0=float(d["T0"]), lam1=lam,
                                ratio_max=float(d["ratio_max"])))
                log("P3 %s N=%d sc=%g Q=%.4f dQ=%.4f lam=%s" % (kind, N, sc, d["Q"], d["Q"] / Q0 - 1, lam))
    RES["filters"] = out


# ----------------------------------------------------------------------------------------------------------------- P4 perturbative gain coefficient
def block_perturb():
    out = []
    for N in (200, 400):
        m = M.Model(N, reg_length=0.05)
        T0, _ = M.solve(m, 40.0, None, dt=0.05, maxit=300, tol=1e-9)
        T0, ok = S.steady_newton(m, 1e12, T0)
        Sx = m.source_aux(40.0)
        _, J = S.jacobian_dense(m, T0, Sx, 1e12)
        h = 1e-7
        dRde = (M.residual(m, T0, Sx, h ** -0.5) - M.residual(m, T0, Sx, None)) / h
        T1 = np.linalg.solve(J, -dRde)
        # Q = 5 P_alpha / P_aux;  dP_alpha/dT by central differences of the alpha source
        def Pa(T):
            return np.sum(M.diag(m, T) if False else m.diag(T)[0] * m.vol) / 1e6
        hT = 1e-6
        dQ = 5.0 * (Pa(T0 + hT * T1) - Pa(T0 - hT * T1)) / (2 * hT) / 40.0
        Q0 = 5.0 * Pa(T0) / 40.0
        # second-order check: Q(s_c) - Q0 - C1/s_c^2 against s_c^-4
        Qs = {}
        for sc in (2.0, 1.0, 0.5, 0.3, 0.2):
            _, Tn, okn = steady(N, sc, reg_length=0.05)
            Qs[sc] = float(M.diagnostics(m, Tn, 40.0, sc)["Q"]) if okn else None
        C2 = float(np.polyfit([sc ** -4 for sc in Qs], [Qs[sc] - Q0 - dQ / sc ** 2 for sc in Qs], 1)[0])
        out.append(dict(N=N, Q0=float(Q0), C1=float(dQ), C1_rel=float(dQ / Q0), Q=Qs, C2=C2,
                        rel_err_first_order={str(sc): float((Q0 + dQ / sc ** 2) / Qs[sc] - 1) for sc in Qs}))
        log("P4 N=%d: C1 = %.6f (rel %.6f), C2 = %.3g, Qs %s" % (N, dQ, dQ / Q0, C2, Qs))
    RES["perturb"] = out


# ----------------------------------------------------------------------------------------------------------------- P5 dynamic adaptive field
def coupled_rhs(m, T, A, Sx, sc, tauA):
    m.A_override = A
    fT = M.residual(m, T, Sx, sc) / (3.0 * m.n * M.KEV)
    m.A_override = None
    l = m.p["reg_length"]
    Lh = m._laplacian_dense()
    fA = (m._ratio_face(T) ** 2 - A - l * l * (Lh @ A)) / tauA
    return np.concatenate([fT, fA])


def block_dynamic():
    out = []
    N = 100
    for sc in (0.3, 0.1, 0.05):
        m, T, ok = steady(N, sc, reg_length=0.05)
        d = M.diagnostics(m, T, 40.0, sc)
        tauE = float(d["tauE"])
        A = m._filter(m._ratio_face(T) ** 2)
        Sx = m.source_aux(40.0)
        lam_static = S.leading_eigenvalue(m, T, sc)[0]
        for RA in (1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0):
            tauA = RA * tauE
            y0 = np.concatenate([T, A]); n2 = 2 * N
            f0 = coupled_rhs(m, T, A, Sx, sc, tauA)
            J = np.zeros((n2, n2))
            for j in range(n2):
                hj = 1e-7 * max(abs(y0[j]), 1e-3 if j >= N else 1.0)
                yp = y0.copy(); yp[j] += hj; ym = y0.copy(); ym[j] -= hj
                J[:, j] = (coupled_rhs(m, yp[:N], yp[N:], Sx, sc, tauA) - coupled_rhs(m, ym[:N], ym[N:], Sx, sc, tauA)) / (2 * hj)
            w = np.linalg.eigvals(J)
            k = int(np.argmax(w.real))
            # slowest few: are they oscillatory?
            ws = w[np.argsort(-w.real)][:6]
            out.append(dict(sc=sc, R_A=RA, tauA=tauA, tauE=tauE, resid=float(np.max(np.abs(f0[:N]))), lam1=float(w[k].real), lam1_imag=float(abs(w[k].imag)),
                            lam_static=float(lam_static), max_imag_slow=float(np.max(np.abs(ws.imag))), slow=[[float(z.real), float(z.imag)] for z in ws]))
            log("P5 sc=%g R_A=%g: lam1=%.4g (imag %.3g), static %.4g" % (sc, RA, w[k].real, abs(w[k].imag), lam_static))
    # time integration check (sc = 0.1, R_A = 1): perturb T by 1 percent and compare the late decay rate with lam1
    from scipy.integrate import solve_ivp
    sc, RA = 0.1, 1.0
    m, T, ok = steady(N, sc, reg_length=0.05)
    tauE = float(M.diagnostics(m, T, 40.0, sc)["tauE"]); tauA = RA * tauE
    A = m._filter(m._ratio_face(T) ** 2); Sx = m.source_aux(40.0)
    y0 = np.concatenate([T * (1 + 0.01 * np.exp(-(m.r / 1.0) ** 2)), A])
    sol = solve_ivp(lambda t, y: coupled_rhs(m, y[:N], y[N:], Sx, sc, tauA), (0, 15.0), y0, method="Radau", rtol=1e-8, atol=1e-10, t_eval=np.linspace(0, 15, 151))
    dev = np.max(np.abs(sol.y[:N] - T[:, None]), axis=0)
    i1, i2 = 100, 150
    rate = float(np.log(dev[i2] / dev[i1]) / (sol.t[i2] - sol.t[i1]))
    lam = [r_ for r_ in out if r_["sc"] == sc and r_["R_A"] == RA][0]["lam1"]
    RES["dynamic"] = dict(rows=out, time_check=dict(sc=sc, R_A=RA, decay_rate=rate, lam1=lam, t=sol.t.tolist(), dev=dev.tolist()))
    log("P5 time check: decay rate %.4f vs lam1 %.4f" % (rate, lam))


# ----------------------------------------------------------------------------------------------------------------- P6 generalised floor families
def block_floor():
    from scipy.optimize import brentq
    import momentum as MO
    rows = []
    for mm in (1.5, 2.0, 3.0, 4.0, 6.0):
        fa, fe = TH.floor_alg_threshold_m(mm), TH.floor_exp_threshold_m(mm)
        na = brentq(lambda f: TH.admissibility_margin(TH.F_floor_alg_m, 30, f=f, m=mm), 1e-4, 0.9, xtol=1e-9)
        ne = brentq(lambda f: TH.admissibility_margin(TH.F_floor_exp_m, 30, f=f, m=mm), 1e-4, 0.9, xtol=1e-9)
        rows.append(dict(m=mm, f_alg=fa, f_alg_numeric=na, f_exp=fe, f_exp_numeric=ne))
    margins = []
    for name, F, kw in (("linear", lambda L: np.ones_like(L), {}), ("1/(1+L)", TH.F_alg, dict(m=1.0)), ("1/(1+L^2)", TH.F_alg, dict(m=2.0)),
                        ("f=0.20, m=2", TH.F_floor_alg_m, dict(f=0.2, m=2.0)), ("f=0.05, m=2", TH.F_floor_alg_m, dict(f=0.05, m=2.0)),
                        ("f=1/9, m=2", TH.F_floor_alg_m, dict(f=1 / 9, m=2.0))):
        margins.append(dict(closure=name, M_F_Lmax1=TH.admissibility_margin(F, 1.1, **kw), M_F_Lmax10=TH.admissibility_margin(F, 10.0, **kw)))
    # direct rotation solves, m = 3: torque ramps up and down for f = 0.15 (< 1/4, fold predicted) and f = 0.35 (> 1/4)
    m = M.Model(200)
    Tprof, _ = M.solve(m, 40.0, None, dt=0.05, maxit=300, tol=1e-9)
    gamma = np.sqrt(Tprof * M.KEV / M.M_ION) / m.p["R0"]
    gam_f = np.concatenate([[gamma[0]], 0.5 * (gamma[:-1] + gamma[1:]), [gamma[-1]]])
    mu0 = 1.0 * np.mean(m.n * M.M_ION) * m.p["chi_s"]
    _, If = MO.theta_profile(m, MO.torque_profile(m, 100.0), gamma, mu0)
    th_per_nm = float((If / (m.qf * gam_f * mu0 * m.p["R0"] ** 2)).max()) / 100.0
    ramps = {}
    for f in (0.15, 0.35):
        Fn = lambda L, f_=f: TH.F_floor_alg_m(L, f_, 3.0)
        torques = [float(x) for x in np.arange(10.0, 401.0, 10.0)]
        up, down = [], []
        Om = np.zeros(m.N) + 1.0
        for Tt in torques:
            Om, Lam, ok = MO.march_rotation(m, MO.torque_profile(m, Tt), gamma, mu0, Fn, Om)
            up.append(float(np.max(Lam)) if ok else None)
        for Tt in torques[::-1]:
            Om, Lam, ok = MO.march_rotation(m, MO.torque_profile(m, Tt), gamma, mu0, Fn, Om)
            down.append(float(np.max(Lam)) if ok else None)
        Lg = np.linspace(1e-4, 10, 200001); Pg = Lg * Fn(Lg)
        sg = np.where(np.diff(np.sign(np.gradient(Pg, Lg))) != 0)[0]
        win = dict(torque_up=float(Pg[sg[0]] / th_per_nm), torque_down=float(Pg[sg[1]] / th_per_nm)) if len(sg) >= 2 else None
        ramps[str(f)] = dict(torque=torques, up=up, down=down[::-1], predicted=win)
        jumps = [(torques[i], torques[i + 1]) for i in range(len(torques) - 1) if up[i] and up[i + 1] and up[i + 1] > 1.5 * up[i]]
        log("P6 m=3 f=%g: predicted window %s, up-ramp jumps %s" % (f, win, jumps))
    RES["floor"] = dict(thresholds=rows, margins=margins, ramps_m3=ramps, theta_per_Nm=th_per_nm)
    log("P6 thresholds %s" % rows)


def dyn_case(N, sc, l, RAs):
    m, T, ok = steady(N, sc, reg_length=l)
    if not ok:
        return [dict(N=N, sc=sc, l=l, ok=False)]
    tauE = float(M.diagnostics(m, T, 40.0, sc)["tauE"])
    A = m._filter(m._ratio_face(T) ** 2)
    Sx = m.source_aux(40.0)
    lam_static = S.leading_eigenvalue(m, T, sc)[0]
    out = []
    for RA in RAs:
        tauA = RA * tauE
        y0 = np.concatenate([T, A]); n2 = 2 * N
        J = np.zeros((n2, n2))
        for j in range(n2):
            hj = 1e-7 * max(abs(y0[j]), 1e-3 if j >= N else 1.0)
            yp = y0.copy(); yp[j] += hj; ym = y0.copy(); ym[j] -= hj
            J[:, j] = (coupled_rhs(m, yp[:N], yp[N:], Sx, sc, tauA) - coupled_rhs(m, ym[:N], ym[N:], Sx, sc, tauA)) / (2 * hj)
        w = np.linalg.eigvals(J)
        k = int(np.argmax(w.real))
        out.append(dict(N=N, sc=sc, l=l, ok=True, R_A=RA, lam1=float(w[k].real), lam1_imag=float(abs(w[k].imag)), lam_static=float(lam_static), max_re=float(w.real.max())))
        log("P5b N=%d sc=%g l=%g R_A=%g: lam1=%.4f (imag %.2g), static %.4f" % (N, sc, l, RA, w[k].real, abs(w[k].imag), lam_static))
    return out


def block_dynamic2():
    """Refinement of the finite-response study (v1.3.1): N = 100, 200, 400 at s_c = 0.1, 0.05 (l = 0.05 m), and l = 0.02, 0.10 m at N = 200, s_c = 0.1."""
    RAs = (1e-3, 0.1, 1.0, 10.0)
    rows = []
    for N in (100, 200, 400):
        for sc in (0.1, 0.05):
            rows += dyn_case(N, sc, 0.05, RAs)
    for l in (0.02, 0.10):
        rows += dyn_case(200, 0.1, l, RAs)
    RES["dynamic_refine"] = rows


BLOCKS = dict(filter=block_filter, local=block_local, filters=block_filters, perturb=block_perturb, dynamic=block_dynamic, floor=block_floor, dynamic2=block_dynamic2)
if __name__ == "__main__":
    for b in (sys.argv[1:] or list(BLOCKS)):
        BLOCKS[b]()
    log("done")

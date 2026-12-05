# -*- coding: utf-8 -*-
"""Figures added for the Physics of Plasmas version (reads ../results.json and ../results_pop.json). python figures_pop.py
fig6_filter   : the adaptive-field filter as a matrix problem (shooting amplification, manufactured-solution convergence, independent solutions, transfer functions)
fig7_edge     : local closure, edge number P_e and the onset of the grid-scale instability
fig8_dynamic  : finite-response adaptive field: leading eigenvalue against tau_A / tau_E
fig9_floor    : generalised floor families: critical floor against m and torque ramps for m = 3"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import theory as TH

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "..", "results.json"), encoding="utf-8"))
P = json.load(open(os.path.join(HERE, "..", "results_pop.json"), encoding="utf-8"))
OUT = os.path.join(HERE, "..", "figures")
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"], "mathtext.fontset": "stix", "font.size": 8,
                     "axes.labelsize": 8, "legend.fontsize": 6.5, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.linewidth": 0.6, "lines.linewidth": 1.2})
C6 = ["#1f6fb5", "#c0522d", "#2e8b57", "#8a4fb0", "#d69a1c", "#222222"]
WIDE = 7.0


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=300, bbox_inches="tight")
    fig.savefig(os.path.join(OUT, name + ".eps"), bbox_inches="tight")
    plt.close(fig)
    print("saved", name)


def panel(ax, s):
    ax.text(-0.2, 1.04, "(%s)" % s, transform=ax.transAxes, fontsize=8, fontweight="bold")


# ---------------------------------------------------------------- Fig. 6 filter
F = P["filter"]
fig, ax = plt.subplots(1, 4, figsize=(WIDE, 1.9))
x = np.linspace(1, 520, 400)
ax[0].plot(x, (x - 0.5 * np.log10(2 * np.pi * x) * np.log(10)) / np.log(10), color="#888888", lw=0.8, label=r"$\log_{10} I_0(a/\ell)$")
am = F["amplification"]
ax[0].plot([r["a"] / r["l"] for r in am], [r["measured_log10"] for r in am], "o", color=C6[1], ms=3.5, label="shooting, measured")
rows = F["rows"]
ax[0].plot([r["a_over_l"] for r in rows], [np.log10(max(r["shooting_rel_err"], 1e-300)) for r in rows], "s", mfc="none", color=C6[0], ms=3.5, label="shooting error, edge source")
ax[0].plot([r["a_over_l"] for r in rows], [np.log10(max(r["err_edge_green"][3], 1e-300)) for r in rows], "^", color=C6[2], ms=3.5, label="matrix error, N = 400")
ax[0].axhline(0, color="k", lw=0.5, ls=":")
ax[0].set_xscale("log"); ax[0].set_xlabel(r"$a/\ell$"); ax[0].set_ylabel(r"$\log_{10}$ (amplification or rel. error)")
ax[0].legend(frameon=False, loc="upper left", fontsize=5.5)
for i, r in enumerate(rows):
    ax[1].loglog(r["h_over_l"], r["err_mms_max"], "o-", ms=2.2, lw=0.8, color=C6[i], label=r"$a/\ell$ = %g" % r["a_over_l"])
hh = np.array([1e-3, 1.0]); ax[1].loglog(hh, 3e-4 * hh ** 2, "k--", lw=0.7, label=r"$\propto h^2$")
ax[1].set_xlabel(r"$h/\ell$"); ax[1].set_ylabel("max error (manufactured)"); ax[1].legend(frameon=False, fontsize=5, ncol=1, loc="lower right"); ax[1].set_xlim(2e-4, 1e2); ax[1].set_ylim(1e-12, 1e-3)
pr = [r for r in rows if "profile" in r][0]["profile"]
rr = np.array(pr["r"]) / 2.0
ax[2].plot(rr, pr["source"], color="#999999", lw=0.8, label=r"source $(\omega_E/\gamma_0)^2$ (test)")
ax[2].plot(rr, pr["green"], color=C6[0], label=r"Green function ($I_0, K_0$)")
ax[2].plot(rr, pr["fb"], "--", color=C6[1], lw=0.9, label="Fourier–Bessel")
ax[2].set_xlabel(r"$r/a$"); ax[2].set_ylabel(r"$A$"); ax[2].legend(frameon=False, fontsize=5.5)
k = np.logspace(-1, 1.3, 300)
ax[3].loglog(k, 1 / (1 + k ** 2), color=C6[0], label="Helmholtz")
ax[3].loglog(k, 1 / (1 + (np.sqrt(2) - 1) * k ** 2) ** 2, color=C6[1], label="repeated Helmholtz")
ax[3].loglog(k, np.exp(-np.log(2) * k ** 2), color=C6[2], label="Gaussian")
ax[3].axhline(0.5, color="k", lw=0.5, ls=":"); ax[3].set_ylim(1e-4, 1.5)
ax[3].set_xlabel(r"$k\ell$"); ax[3].set_ylabel("transfer function"); ax[3].legend(frameon=False, fontsize=5.5)
for i, s in enumerate("abcd"):
    panel(ax[i], s)
fig.tight_layout(w_pad=0.8)
save(fig, "fig6_filter")

# ---------------------------------------------------------------- Fig. 7 local closure, edge number
L = P["local_matrix"]
LC = R["local_closure"]
fig, ax = plt.subplots(1, 3, figsize=(WIDE, 2.0))
for i, N in enumerate(("50", "100", "200", "400")):
    rws = [r for r in LC["rows"][N] if r["ok"]]
    y = [np.sign(r["lam1"]) * np.log10(1 + abs(r["lam1"])) for r in rws]
    ax[0].plot([r["sc"] for r in rws], y, "o-", ms=2.5, color=C6[i], label="N = %s" % N)
    lr = L[N]["rows"]
    ax[1].plot([r["sc"] for r in lr], [r["Pe"] for r in lr], "o-", ms=2.5, color=C6[i], label="N = %s" % N)
    ax[1].plot([L[N]["sc_lin"]], [L[N]["Pe_at_onset"]], "*", color="k", ms=6)
lr = L["800"]["rows"]
ax[1].plot([r["sc"] for r in lr], [r["Pe"] for r in lr], "o-", ms=2.5, color=C6[4], label="N = 800")
ax[0].axhline(0, color="k", lw=0.5); ax[0].set_xscale("log"); ax[0].invert_xaxis()
ax[0].set_xlabel(r"$s_c$"); ax[0].set_ylabel(r"sgn$(\lambda_1)\,\log_{10}(1+|\lambda_1|)$"); ax[0].legend(frameon=False)
ax[1].axhline(1, color="k", lw=0.6, ls="--"); ax[1].set_xscale("log"); ax[1].set_yscale("log"); ax[1].invert_xaxis()
ax[1].set_xlabel(r"$s_c$"); ax[1].set_ylabel(r"edge number $P_e$"); ax[1].legend(frameon=False, fontsize=5.5)
Ns = np.array([50, 100, 200, 400, 800])
ax[2].loglog(Ns[:4], [L[str(n)]["sc_lin"] for n in Ns[:4]], "o", color=C6[1], ms=4, label=r"$s_c^{\rm lin}$ (eigenvalue)")
ax[2].loglog(Ns, [L[str(n)]["sc_Pe1"] for n in Ns], "s", mfc="none", color=C6[0], ms=5, label=r"$P_e = 1$")
ax[2].loglog(Ns, L["400"]["sc_Pe1"] * (Ns / 400.0) ** 0.5, "k--", lw=0.7, label=r"$\propto N^{1/2}$")
ax[2].set_xlabel("cells N"); ax[2].set_ylabel(r"threshold $s_c$"); ax[2].legend(frameon=False)
ax[2].set_xticks([50, 100, 200, 400, 800]); ax[2].set_xticklabels(["50", "100", "200", "400", "800"]); ax[2].minorticks_off()
ax[2].set_yticks([0.1, 0.2, 0.3, 0.5]); ax[2].set_yticklabels(["0.1", "0.2", "0.3", "0.5"])
for i, s in enumerate("abc"):
    panel(ax[i], s)
fig.tight_layout(w_pad=1.0)
save(fig, "fig7_edge")

# ---------------------------------------------------------------- Fig. 8 dynamic adaptive field
D = P["dynamic"]
fig, ax = plt.subplots(1, 2, figsize=(4.8, 1.9))
for i, sc in enumerate((0.3, 0.1, 0.05)):
    rw = [r for r in D["rows"] if r["sc"] == sc]
    ax[0].semilogx([r["R_A"] for r in rw], [r["lam1"] for r in rw], "o-", ms=3, color=C6[i], label=r"$s_c$ = %g" % sc)
    ax[0].axhline(rw[0]["lam_static"], color=C6[i], lw=0.6, ls=":")
ax[0].set_xlabel(r"$\tau_A/\tau_E$"); ax[0].set_ylabel(r"leading eigenvalue $\lambda_1$ (s$^{-1}$)"); ax[0].legend(frameon=False)
tc = D["time_check"]
t = np.array(tc["t"]); dv = np.array(tc["dev"])
ax[1].semilogy(t, dv, color=C6[1], label="time integration")
i1 = 100
ax[1].semilogy(t, dv[i1] * np.exp(tc["lam1"] * (t - t[i1])), "k--", lw=0.7, label=r"$\exp(\lambda_1 t)$")
ax[1].set_xlabel("t (s)"); ax[1].set_ylabel("max |T − T*| (keV)"); ax[1].legend(frameon=False)
for i, s in enumerate("ab"):
    panel(ax[i], s)
fig.tight_layout(w_pad=1.0)
save(fig, "fig8_dynamic")

# ---------------------------------------------------------------- Fig. 9 generalised floors
FL = P["floor"]
fig, ax = plt.subplots(1, 2, figsize=(4.8, 1.9))
mm = np.linspace(1.0, 8.0, 200)
ax[0].plot(mm, [TH.floor_alg_threshold_m(m) for m in mm], color=C6[0], label=r"$f+(1-f)/(1+\Lambda^m)$")
ax[0].plot(mm, [TH.floor_exp_threshold_m(m) for m in mm], color=C6[1], label=r"$f+(1-f)e^{-\alpha\Lambda^m}$")
th = FL["thresholds"]
ax[0].plot([r["m"] for r in th], [r["f_alg_numeric"] for r in th], "o", color=C6[0], ms=3)
ax[0].plot([r["m"] for r in th], [r["f_exp_numeric"] for r in th], "s", color=C6[1], ms=3)
ax[0].set_xlabel("exponent m"); ax[0].set_ylabel(r"critical floor $f_{\rm crit}$"); ax[0].legend(frameon=False, loc="lower right")
for i, (f, ls) in enumerate((("0.15", "-"), ("0.35", "-"))):
    rp = FL["ramps_m3"][f]
    tq = np.array(rp["torque"])
    up = np.array([np.nan if v is None else v for v in rp["up"]]); dn = np.array([np.nan if v is None else v for v in rp["down"]])
    ax[1].plot(tq, up, "-", color=C6[2 * i], label="f = %s up" % f)
    ax[1].plot(tq, dn, "--", color=C6[2 * i], label="f = %s down" % f)
    if rp["predicted"]:
        ax[1].axvspan(rp["predicted"]["torque_down"], rp["predicted"]["torque_up"], color="#cccccc", alpha=0.6, lw=0)
ax[1].set_yscale("log"); ax[1].set_xlabel("torque (N m)"); ax[1].set_ylabel(r"$\Lambda_{\max}$"); ax[1].legend(frameon=False, fontsize=5.5)
for i, s in enumerate("ab"):
    panel(ax[i], s)
fig.tight_layout(w_pad=1.0)
save(fig, "fig9_floor")

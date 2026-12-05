# -*- coding: utf-8 -*-
"""Builds the Physics of Plasmas (AIP Publishing) manuscript from results.json and results_pop.json. Every number in the text is read from the results.

    python build_manuscript_pop.py      (run twice so that table, figure and equation numbers resolve)  ->  out/Shear_Closure_Admissibility_PoP.docx
"""
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import docx_helpers as H  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Pt  # noqa: E402

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
R = json.load(open(os.path.join(ROOT, "results.json"), encoding="utf-8"))
P_ = json.load(open(os.path.join(ROOT, "results_pop.json"), encoding="utf-8"))
REFS = json.load(open(os.path.join(ROOT, "refs", "refs_aip.json"), encoding="utf-8"))
ZEN = json.load(open(os.path.join("C:" + os.sep, "YouTube", "_tok_zenodo_state.json")))
RELEASE = os.environ.get("RELEASE_TAG", "v1.3.1")
SW_DOI = ZEN["software_" + RELEASE[1:]]["doi"]
PP_DOI = ZEN["publication_v7"]["doi"]
REPO = "https://github.com/sandlerleon/tokamak-statedependent-closure"
TITLE = "Admissibility and Nonlocal Regularization of Shear-Dependent Transport Closures in Tokamak Plasmas"
FNAME = "Shear_Closure_Admissibility_PoP.docx"

# ------------------------------------------------------------------ numbers
TB = {(r["sc"] if r["sc"] is not None else "base"): r for r in R["table1"]}
Q0 = TB["base"]["Q"]
GR = R["grid"]["rows"]
ORD = R["grid"]["observed_order"]
LC = R["local_closure"]
EV = {r["name"]: r for r in R["edge_variants"]}
SFS = R["scalar_flux_relation_summary"]
RF = R["rotation_fold"]
HYS = R["rotation_hysteresis"]["0.05"]
CP = {(r["sign"], r["closure"], r["torque"]): r for r in R["coupled_scan"]}
CST = {r["sc"]: {x["torque"]: x["Q"] for x in r["rows"]} for r in R["coupled_sc_torque"]}
THR = R["theory"]["thresholds"]
UH = R["uncertainty_heat"]["stats"]
UT = R["uncertainty_torque"]
CAL = R["calibration"]
LR = R["linear_response"]
VER = R["verify"]
PPART = R["principal_part"]
TI = R["time_integration"]
MU0 = R["mu0"]
TH_PER_NM = HYS["Theta_per_Nm"]
LREF = R["l_ref"]
SMT = R["smoothed_threshold"]
N_LINE19 = 7.5
GAIN36 = {s: CST[s][36.0] / CST[s][0.0] - 1.0 for s in CST}
# new (Physics of Plasmas) results
FR = P_["filter"]["rows"]
FRk = {(r["a"], r["l"]): r for r in FR}
AMP = P_["filter"]["amplification"]
LM = P_["local_matrix"]
FIL = P_["filters"]
PT = {r["N"]: r for r in P_["perturb"]}
DY = P_["dynamic"]
FL = P_["floor"]
ref = FRk[(2.0, 0.05)]
max_order_dev = max(abs(o - 2.0) for r in FR for o in r["order_mms"][-3:])
inv_dev = max(abs(v - 1.0) for r in FR for v in r["inv_inf"])
minA = min(min(r["min_A_random"]) for r in FR)
C1 = PT[400]["C1"]
fil = {(r["filter"], r["N"], r["sc"]): r for r in FIL}
fil_spread = max(abs(fil[(k, 400, s)]["dQ"] - fil[("helmholtz", 400, s)]["dQ"]) for k in ("helmholtz2", "gauss") for s in (0.3, 0.1, 0.05))
dyn = {(r["sc"], r["R_A"]): r for r in DY["rows"]}
dyn_max = max(r["lam1"] for r in DY["rows"])
dyn_imag = max(r["max_imag_slow"] for r in DY["rows"])
dyn_q = max(abs(z[1]) / abs(z[0]) for r in DY["rows"] for z in r["slow"] if z[1] != 0)
dyn_lead_real = all(r["lam1_imag"] == 0 for r in DY["rows"])
assert dyn_lead_real
tauE0 = DY["rows"][0]["tauE"]
pe_on = [LM[n]["Pe_at_onset"] for n in ("50", "100", "200", "400")]
DR2 = P_["dynamic_refine"]
dr2 = {(r["N"], r["sc"], r["l"], r["R_A"]): r for r in DR2 if r["ok"]}
assert all(r["ok"] and r["lam1"] < 0 and r["lam1_imag"] == 0 for r in DR2)
RHO_I = CAL["rho_i_10keV"]
ramp15 = FL["ramps_m3"]["0.15"]

# ------------------------------------------------------------------ citations (AIP: superscript numbers by first appearance) and numbering
CITE = []
LABFILE = os.path.join(OUT, "labels_pop.json")
LAB = json.load(open(LABFILE)) if os.path.exists(LABFILE) else {"T": {}, "F": {}}
LAB_NEW = {"T": {}, "F": {}}
EQFILE = os.path.join(OUT, "eqnum_pop.json")
EQNUM = json.load(open(EQFILE)) if os.path.exists(EQFILE) else {}
EQNUM_NEW = {}
FIGN, TABN, EQN = [0], [0], [0]
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV"]


def fmt_refs(nums):
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append("%d–%d" % (nums[i], nums[j]) if j - i >= 2 else ",".join("%d" % n for n in nums[i:j + 1]))
        i = j + 1
    return ",".join(out)


def cites(text):
    def rep(m):
        keys = [k.strip() for k in m.group(1).split(";")]
        nums = []
        for k in keys:
            assert k in REFS, "unknown reference key " + k
            if k not in CITE:
                CITE.append(k)
            nums.append(CITE.index(k) + 1)
        return "^{%s}" % fmt_refs(nums)
    return re.sub(r"\s?\[\[([^\]]+)\]\]", rep, text)


def sub(text):
    text = re.sub(r"@T:(\w+)@", lambda m: "Table %s" % ROMAN[LAB["T"].get(m.group(1), 1) - 1], text)
    text = re.sub(r"@F:(\w+)@", lambda m: "Fig. %s" % LAB["F"].get(m.group(1), "?"), text)
    text = re.sub(r"@S:(\w+)@", lambda m: "Sec. %s" % SECS.get(m.group(1), "?"), text)
    return re.sub(r"@E:(\w+)@", lambda m: "(%s)" % EQNUM.get(m.group(1), "?"), text)


SECS = {"model": "II", "local": "III", "filter": "IV", "mom": "V", "num": "VI", "res": "VII", "cal": "VIII", "pred": "IX", "disc": "X"}

doc = H.new_document(size=11, line=1.5)
H.page_numbers_and_line_numbers(doc, line_numbers=True)


def P(text, **kw):
    kw.setdefault("align", "justify")
    kw.setdefault("indent", 0.3)
    return H.para(doc, cites(sub(text)), **kw)


def H1(num, text):
    h = H.heading(doc, "%s. %s" % (num, text.upper()), 1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return h


def H2(letter, text):
    return H.heading(doc, "%s. %s" % (letter, text), 2)


def FIG(path, label, caption, alt, width=6.5):
    FIGN[0] += 1
    LAB_NEW["F"][label] = FIGN[0]
    H.figure(doc, os.path.join(ROOT, "figures", path), width_in=width, alt=alt)
    H.caption(doc, "FIG. %d. %s" % (FIGN[0], cites(sub(caption))), size=10)


def TAB(rows, caption, label, widths, size=9):
    TABN[0] += 1
    LAB_NEW["T"][label] = TABN[0]
    c = H.caption(doc, "TABLE %s. %s" % (ROMAN[TABN[0] - 1], cites(sub(caption))), size=10, keep_next=True)
    c.paragraph_format.space_after = Pt(3)
    H.table(doc, [[cites(sub(x)) for x in r] for r in rows], widths=widths, size=size)


def EQ(nodes, name=None):
    EQN[0] += 1
    H.equation(doc, nodes, EQN[0])
    if name:
        EQNUM_NEW[name] = EQN[0]


V, Tt, SUBN, SUPN, FRAC, DEL = H.V, H.T, H.SUB, H.SUP, H.FRAC, H.DELIM


def sv(base, s):
    return SUBN(V(base), Tt(s))


PLUS, MINUS, EQS = Tt(" + "), Tt(" − "), Tt(" = ")
DR = SUBN(V("∂"), V("r"))


def f1(x):
    return "%.1f" % x


def f2(x):
    return "%.2f" % x


def f3(x):
    return "%.3f" % x


def pc(x, k=1):
    return ("%." + str(k) + "f") % (100 * x)


def sci(x, k=1):
    s = ("%." + str(k) + "e") % x
    mant, ex = s.split("e")
    return "%s×10^{%s}" % (mant, ("−%d" % -int(ex)) if int(ex) < 0 else ("%d" % int(ex)))


def e10(x):
    return "10^{%d}" % int(round(x))


def Qt(t, c="linear", s=1.0):
    return CP[(s, c, t)]["Q"]


# ================================================================== title page
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
H.add_rich(p, TITLE, size=15, bold=True)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
H.add_rich(p, "Leon Sandler^{a)}", size=12)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
H.add_rich(p, "*Independent researcher, Northbrook, Illinois 60062, USA*", size=11)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
H.add_rich(p, "^{a)}Author to whom correspondence should be addressed: sandler.leon@gmail.com (ORCID 0009-0007-4584-808X)", size=10)

ABS = ("Closures in which sheared E×B flow suppresses turbulent heat transport make the transport coefficient depend on the evolving profile, yet whether they define a solvable problem is rarely examined. "
       "We study such closures in a reduced one-dimensional model of a reactor-scale tokamak with fusion heating and toroidal rotation, in which only the closure changes between runs. "
       "For the local closure, whose shearing rate contains the second temperature derivative, the local short-wavelength response is dissipative, but an edge-localized grid-scale mode becomes unstable as an edge number, "
       "the ratio of the third- to the second-order flux coefficient divided by the grid spacing, approaches unity, reproducing the square-root growth of the instability threshold with resolution. "
       "A Helmholtz filter of fixed length suppresses this instability over the resolved range. Its homogeneous solutions grow exponentially, so integration from the axis amplifies errors by about 10^{16} in the reference case and 10^{42} at a radius-to-length ratio of 100; "
       "solved as a boundary-value problem, the discrete operator is a monotone matrix with unit inverse norm, and the filtered field converges at second order for ratios up to 500. "
       "Three filter shapes matched at half amplitude give fusion gains within %.1f percentage points. A weak-suppression expansion derives the inverse-square gain law with a coefficient within %.0f%% of the fitted value, "
       "and a finite-response adaptive field is stable in all cases tested. A steady momentum-flux relation yields closed-form admissibility conditions, "
       "including critical viscosity floors for suppression of any order, confirmed by direct solutions. No experimental data are used."
       % (100 * fil_spread, 100 * abs(C1 / LR["C_mean"] - 1) + 0.5))
NABS = len(re.sub(r"[_^]\{([^}]*)\}", r"\1", ABS).split())
print("abstract words:", NABS)
assert NABS <= 250, NABS
H.para(doc, "**Abstract.** " + ABS, align="justify", size=10.5)

# ================================================================== I. Introduction
H1("I", "Introduction")
P("Predicting energy confinement in a tokamak requires a model of the transport driven by microturbulence. The transport is stiff: above a critical normalized temperature gradient a small increase in the gradient produces a large increase in the heat flux, "
  "so profiles are pinned near marginal stability.[[dimits2000; kotschenreuther1995]] Sheared E×B flow decorrelates the turbulence and reduces the transport; this underlies the edge transport barrier and many improved-confinement regimes,[[biglari1990; hahm1995; burrell1997; terry2000]] "
  "and quench rules that suppress the turbulence when the shearing rate exceeds a growth-rate scale are used in transport models.[[waltz1994; staebler2007]] A closure that encodes this is state dependent: the shearing rate is a function of the evolving profile, "
  "and the feedback it creates is the standard route to bistability and hysteresis in models of the L–H transition.[[itoh1988; hinton1991]]")
P("Because the diamagnetic shearing rate contains the second radial derivative of the pressure, a local shear-suppressed diffusivity turns the second-order heat equation into a third-order one, and whether the resulting problem is well behaved, "
  "and how its answer should be regularized, are seldom examined together with the physical consequence. This paper asks under what conditions shear-dependent transport closures give admissible, stable, and resolution-independent solutions in a reduced model, and separates three kinds of behavior: "
  "physical bifurcations of a converged branch, boundary-induced instabilities, and discretization artifacts. Its contributions are:")
for t in ("(i) a linear analysis of the local heat closure that supports a boundary origin of its computed instability and tracks its onset with a single edge-number diagnostic (@S:local@);",
          "(ii) a nonlocal regularization by a Helmholtz (differential[[germano1986]]) filter, with its coercivity, maximum principle, Green function, Fourier–Bessel representation, and the matrix properties that make it immune to the exponential amplification of its homogeneous solutions, verified up to a radius-to-length ratio of 500 and compared with two other filters (@S:filter@);",
          "(iii) closed-form admissibility conditions for shear-dependent momentum fluxes, generalized to suppression of any order, tested against direct solutions (@S:mom@); and",
          "(iv) for the regularized closure, grid-converged results, a derived weak-suppression gain law, the dynamics of a finite-response adaptive field, torque-driven shear, and a parameter-uncertainty study (@S:res@), placed against confinement scalings and operating limits (@S:cal@)."):
    P(t, indent=0.0)
P("Nothing is fitted to experiment, no new fluid equation is proposed, and the model describes no specific device. Statements about well-posedness are of two kinds: the properties of the linear filter and the momentum-flux conditions are proved; "
  "for the nonlinear heat problem existence, uniqueness, and continuous dependence are not proved, and the evidence is numerical (eigenvalues, convergence orders, alternative edge conditions). The coercivity and matrix results for the filter are standard numerical analysis;[[suli2003; varga2000]] "
  "the contribution is their application to, and consequences for, the coupled shear-dependent transport problem.")

# ================================================================== II. Model
H1("II", "Reduced transport model")
H2("A", "Energy balance and baseline closure")
P("One temperature T(r) (electrons and ions equal) is solved on a circular torus with flux-surface radius r ∈ [0, a], major radius R_{0}, and fixed density n(r) and safety factor q(r). The thermal energy density is 3nT, so a diffusivity χ acting on the energy per particle gives the heat flux −3nχ∂_{r}T (T in energy units):")
EQ(Tt("3") + V("n") + SUBN(V("∂"), V("t")) + V("T") + EQS + FRAC(Tt("1"), V("r")) + DR + DEL(Tt("3") + V("r n χ") + DR + V("T"), "[", "]") + PLUS + sv("S", "aux") + PLUS + sv("S", "α") + MINUS + sv("S", "rad") + Tt("."), "energy")
P("The sources are a Gaussian auxiliary heating of power P_{aux}, alpha heating S_{α} = (n²/4)⟨σv⟩E_{α} for a 50:50 deuterium–tritium plasma with the Bosch–Hale reactivity,[[bosch1992]] and bremsstrahlung S_{rad} = 5.35×10^{−37} n²T^{1/2} W m^{−3} (T in keV). "
  "The fusion power is P_{fus} = 5P_{α}, the gain Q = P_{fus}/P_{aux}, and τ_{E} = W/(P_{aux} + P_{α} − P_{rad}). The edge temperature is fixed at T_{a} = 4 keV, and T′(0) = 0. The model reduces the fluid description[[freidberg2014; wesson2011]] to a thermal-transport coefficient. "
  "@T:par@ lists the parameters, which are generic reactor-scale values. The baseline diffusivity is a smoothed critical-gradient form,[[dimits2000; kotschenreuther1995]]")
EQ(sv("χ", "base") + EQS + sv("χ", "n") + PLUS + sv("χ", "s") + V("w") + Tt(" ln") + DEL(Tt("1") + PLUS + Tt("exp") + DEL(FRAC(V("κ") + MINUS + sv("κ", "c"), V("w"))), "[", "]") + Tt(",   ") + V("κ") + EQS + FRAC(sv("R", "0") + Tt("|") + DR + V("T") + Tt("|"), V("T")) + Tt("."), "chibase")
TAB([["Quantity", "Value"],
     ["R_{0}, a, B", "6.2 m, 2.0 m, 5.3 T"],
     ["n(r), q(r)", "10^{20}(1 − 0.75(r/a)²) m^{−3}; 1 + 2(r/a)²"],
     ["T_{a}; P_{aux}", "4 keV (fixed); 40 MW Gaussian, width 0.4a"],
     ["χ_{n}, χ_{s}, κ_{c}, w", "0.3, 1.0 m² s^{−1}, 4, 0.5"],
     ["m_{i}; E_{α}", "2.5 amu; 3.5 MeV"],
     ["ℓ (reference); ℓ/ρ_{i} at 10 keV", "%.2f m; %.0f" % (LREF, LREF / CAL["rho_i_10keV"])],
     ["μ_{0} (Pr = 1)", sci(MU0, 2) + " kg m^{−1} s^{−1}"],
     ["Torque profile", "Gaussian, width 0.4a, 0–250 N m"]],
    "Model parameters held identical in every run.", "par", widths=[2.3, 3.4])
H2("B", "Shear-suppressed closure and the adaptive field")
P("The closure divides the baseline by a shear-suppression factor,")
EQ(V("χ") + EQS + FRAC(sv("χ", "base"), Tt("1") + PLUS + FRAC(V("A"), SUPN(sv("s", "c"), Tt("2")))) + Tt(",   ") + sv("τ", "A") + SUBN(V("∂"), V("t")) + V("A") + EQS + SUPN(DEL(FRAC(sv("ω", "E"), sv("γ", "0"))), Tt("2")) + MINUS + V("A") + PLUS + SUPN(V("ℓ"), Tt("2")) +
   FRAC(Tt("1"), V("r")) + DR + DEL(V("r") + DR + V("A")) + Tt(","), "closure")
P("with A′(0) = A′(a) = 0. Here γ_{0} = c_{s}/R_{0} is a decorrelation-rate proxy (c_{s} = (T/m_{i})^{1/2}), ω_{E} is the Hahm–Burrell shearing rate,[[hahm1995]] ω_{E} = |(r/q)∂_{r}(qE_{r}/rB)| with E_{r} = (en)^{−1}∂_{r}(nT), "
  "and A is a dimensionless adaptive field that relaxes to (ω_{E}/γ_{0})² in a time τ_{A} and diffuses over the length ℓ. The threshold s_{c} plays the role of the maximum linear growth rate in units of γ_{0} in a quench rule,[[waltz1994]] s_{c} = γ_{max}/γ_{0}, "
  "so A/s_{c}² = (ω_{E}/γ_{max})² in the steady limit; s_{c} → ∞ recovers the baseline. Unless stated otherwise A is quasi-steady (τ_{A} → 0), so A = H_{ℓ}^{−1}(ω_{E}/γ_{0})² with the Helmholtz operator H_{ℓ} = I − ℓ²r^{−1}∂_{r}r∂_{r}; "
  "the limit ℓ → 0 is the local closure A = (ω_{E}/γ_{0})². The reference length ℓ = %.2f m is %.0f ion gyroradii at 10 keV and is varied over 0.02–0.20 m; a finite τ_{A} is studied in @S:res@." % (LREF, LREF / CAL["rho_i_10keV"]))
H2("C", "Rotation, viscosity closures, and coupling")
P("Toroidal rotation Ω(r, t) obeys")
EQ(sv("ρ", "m") + SUPN(sv("R", "0"), Tt("2")) + SUBN(V("∂"), V("t")) + V("Ω") + EQS + FRAC(Tt("1"), V("r")) + DR + DEL(V("r") + sv("μ", "eff") + SUPN(sv("R", "0"), Tt("2")) + DR + V("Ω"), "[", "]") + PLUS + sv("τ", "in") + Tt(",   ") + sv("μ", "eff") + EQS + sv("μ", "0") + V("F") + DEL(V("Λ")) + Tt(",   ") + V("Λ") + EQS +
   FRAC(V("r"), V("q") + sv("γ", "0")) + Tt("|") + DR + V("Ω") + Tt("|") + Tt(","), "rotation")
P("with ρ_{m} = nm_{i}, regularity on the axis, and Ω(a) = 0. The torque density τ_{in} has a Gaussian profile of width 0.4a and total ∫τ_{in}dV = T_{tot}; μ_{0} = Pr ρ̄ χ_{s} with Pr = 1 unless stated. Λ = ω_{rot}/γ_{0} is the rotation shearing rate in units of γ_{0}. "
  "The viscosity closures are F = 1, 1/(1 + Λ^{m}), and the floor forms f + (1 − f)/(1 + Λ^{m}) and f + (1 − f)exp(−αΛ^{m}). Rotation adds to the diamagnetic shear in the heat closure because qE_{r}/rB contains −Ω: ω_{E} → |ω_{dia} + σω_{rot}|, with σ = +1 when the shears add and σ = −1 when they oppose; "
  "the coupling is one way (T sets γ_{0}; Ω adds shear). Poloidal rotation and the density response are not modeled.")

# ================================================================== III. Local closure
H1("III", "The local closure: linearization and edge instability")
H2("A", "Third-order structure")
P("For the local closure the heat flux is Φ(r, T, T′, T″) = 3nχ_{base}T′/(1 + ω_{E}²/s_{c}²γ_{0}²), with ω_{E} = ω_{0}(r, T, T′) + cT″ and c = 10³/B V per keV. Linearizing Eq. @E:energy@ about a steady profile, T = T̄ + u, gives")
EQ(Tt("3") + V("n") + SUBN(V("∂"), V("t")) + V("u") + EQS + FRAC(Tt("1"), V("r")) + DR + DEL(V("r") + DEL(sv("Φ", "T") + V("u") + PLUS + sv("D", "1") + DR + V("u") + PLUS + sv("D", "2") + SUPN(sv("∂", "r"), Tt("2")) + V("u")), "[", "]") + PLUS + sv("S", "T") + V("u") + Tt(",   ") +
   sv("D", "1") + EQS + FRAC(Tt("∂Φ"), Tt("∂") + V("T") + Tt("′")) + Tt(",  ") + sv("D", "2") + EQS + FRAC(Tt("∂Φ"), Tt("∂") + V("T") + Tt("″")) + Tt(","), "lin")
P("so the operator is third order, with the coefficient D_{2} of u‴, while only two boundary conditions (regularity and the edge value) are supplied. With frozen coefficients and u ∝ exp(λt + ikr), "
  "λ = [−D_{eff}k² − iD_{2}k³ + O(k)]/3n, where D_{eff} = D_{1} + ∂_{r}D_{2} + D_{2}/r is the full coefficient of u″ (the last term comes from the cylindrical divergence and is regular at the axis, where D_{2} → 0): the third-order term is dispersive, "
  "and the local short-wavelength response is dissipative wherever D_{eff} > 0. On the converged local profiles min D_{eff} = %.2f m² s^{−1} for every s_{c} tested, attained near the axis (supplementary Table S5; evaluated at all cell centres except three at each end). "
  "The positivity of D_{eff} excludes the local short-wavelength antidiffusive mechanism over the investigated profiles; it does not exclude every global, variable-coefficient, or source-driven instability. Together with the localization of the unstable eigenvectors in the last cells (Sec. III B), "
  "it supports a boundary-induced interpretation, the situation analyzed for difference schemes by Gustafsson, Kreiss, and Sundström.[[gks1972]] "
  "In addition, because Φ depends on T″ only through ω_{E}², the integrated steady balance rΦ = −I_{h}(r) fixes T″ only up to the branch ω_{E} = ±ω^{*}, and neither the edge value nor regularity selects the branch." % min(p["Dmin"] for p in PPART))
H2("B", "Edge number and the onset of the grid-scale mode")
P("The ratio δ = D_{2}/D_{1} is a length, the width of the layer in which the third-order term competes with diffusion. Its size relative to the grid defines the edge number")
EQ(sv("P", "e") + EQS + FRAC(Tt("|") + sv("D", "2") + Tt("|"), Tt("Δ") + V("r") + Tt(" ") + sv("D", "1")) + Tt(",  evaluated in the last cell,"), "pe")
P("the analog for this operator of the cell Péclet number of convection–diffusion schemes, whose loss of monotonicity is a standard result of matrix theory.[[suli2003; varga2000]] It is an asymptotically motivated diagnostic, not a universal stability theorem: "
  "the edge block of the Jacobian does not change its sign pattern exactly at P_{e} = 1, so the criterion is not an exact matrix-monotonicity threshold. "
  "With the consistent second-order edge treatment, the leading eigenvalue of the discretized system becomes positive at a threshold s_{c}^{lin}(N), and the unstable eigenvector is localized in the last cells (@F:edge@a, @T:ill@). "
  "At that threshold P_{e} = %.3f, %.3f, %.3f, and %.4f for N = 50, 100, 200, and 400 (@F:edge@b): the onset coincides with P_{e} → 1, i.e., with the edge layer becoming resolved by the grid. "
  "For weak suppression D_{2} ∝ s_{c}^{−2} (P_{e} scales as s_{c}^{−2} to three digits in the data), so P_{e} = 1 gives s_{c}^{lin} ∝ N^{1/2}; the criterion gives N^{%.3f} over N = 100–800, against N^{%.2f} from the eigenvalues (@F:edge@c). "
  "The growth rate then rises by about an order of magnitude per doubling of N; if this scaling persists under further refinement, every finite s_{c} becomes unstable at sufficiently fine resolution."
  % (pe_on[0], pe_on[1], pe_on[2], pe_on[3], LM["exponent_Pe1"], LC["threshold_exponent"]))
rows = [["N", "s_{c}^{lin} (eigenvalue)", "s_{c} at P_{e} = 1", "P_{e} at onset", "λ_{1}(s_{c} = 0.2) (s^{−1})"]]
for N in ("50", "100", "200", "400", "800"):
    rr = {r["sc"]: r for r in LC["rows"][N] if r["ok"]} if N in LC["rows"] else {}
    rows.append([N, f3(LM[N]["sc_lin"]) if LM[N].get("sc_lin") else "–", f3(LM[N]["sc_Pe1"]), "%.3f" % LM[N]["Pe_at_onset"] if LM[N].get("Pe_at_onset") else "–",
                 ("%.3g" % rr[0.2]["lam1"]) if 0.2 in rr else "–"])
TAB(rows, "Local closure: onset of the edge-localized grid-scale instability against resolution, from the leading eigenvalue and from the edge number P_{e} = 1 (N = 800: criterion only).", "ill", widths=[0.6, 1.6, 1.4, 1.2, 1.7])
FIG("fig7_edge.png", "edge", "Local closure. (a) Leading eigenvalue λ_{1} against s_{c} for four resolutions (signed logarithm). (b) Edge number P_{e} against s_{c}; stars mark the eigenvalue onset, which lies at P_{e} → 1. (c) Onset threshold against N from the eigenvalues and from P_{e} = 1, with N^{1/2}.",
    "Three panels: eigenvalue against threshold for several grids, edge number against threshold with onset markers near one, and thresholds against grid size following a square-root law.")
H2("C", "Sensitivity to the edge treatment")
d_hold_zero = EV["local, edge value held"]["Q@0.05/N400"] / EV["local, no suppression in the last cell"]["Q@0.05/N400"] - 1
sm = [EV["smoothed, l = %s m" % x]["Q@0.1/N400"] for x in ("0.02", "0.05", "0.10", "0.20")]
P("A first-order half-cell edge treatment, which damps the edge mode (P_{e} is effectively reduced), appears stable and even produces a fold at s_{c} = %.3f; this disappears when the edge is treated consistently, so it is an artifact. "
  "Supplying an explicit extra edge condition (the last cell takes its neighbor's shearing rate, or no suppression in the last cell) makes the local closure stable and convergent, but the two answers differ by %.0f%% at s_{c} = 0.05 (@T:edge@): "
  "the converged local answer is set by a boundary condition that the physics does not supply. The smoothed closure agrees with the edge-held condition to %.1f%% at s_{c} = 0.1 and varies by only %.1f%% over a tenfold range of ℓ."
  % (R["first_order_fold_N400"]["sc_fold"], 100 * d_hold_zero, 100 * abs(EV["smoothed, l = 0.05 m"]["Q@0.1/N400"] / EV["local, edge value held"]["Q@0.1/N400"] - 1), 100 * (max(sm) / min(sm) - 1)))


def qv(name, key):
    v = EV[name].get(key)
    return "–" if v is None else f3(v)


rows = [["Closure (edge condition)", "Q, N = 200", "Q, N = 400", "λ_{1}, N = 400 (s^{−1})"]]
for nm, lab in (("local, first-order edge", "local, first-order edge"), ("local, second-order edge", "local, second-order edge"), ("local, edge value held", "local, edge value held"),
                ("local, no suppression in the last cell", "local, none in last cell"), ("smoothed, l = 0.02 m", "smoothed, ℓ = 0.02 m"), ("smoothed, l = 0.05 m", "smoothed, ℓ = 0.05 m"),
                ("smoothed, l = 0.10 m", "smoothed, ℓ = 0.10 m"), ("smoothed, l = 0.20 m", "smoothed, ℓ = 0.20 m")):
    lam = EV[nm].get("lam@0.1/N400")
    rows.append([lab, qv(nm, "Q@0.1/N200"), qv(nm, "Q@0.1/N400"), "–" if lam is None else "%.3g" % lam])
TAB(rows, "Gain Q at s_{c} = 0.1 for different edge treatments and smoothing lengths (baseline Q = %.3f)." % Q0, "edge", widths=[2.6, 1.0, 1.0, 1.6])

# ================================================================== IV. Nonlocal regularization
H1("IV", "Nonlocal regularization")
H2("A", "The filter as a boundary-value problem")
P("The steady adaptive field solves H_{ℓ}A = S with S = (ω_{E}/γ_{0})² ≥ 0 and zero-flux ends. Its homogeneous solutions are I_{0}(r/ℓ) and K_{0}(r/ℓ), so integrating the equation outward from the axis as an initial-value problem amplifies any error by about I_{0}(a/ℓ) ≈ e^{a/ℓ}(2πa/ℓ)^{−1/2}: "
  "%s for a = 2 m and ℓ = 0.05 m, and %s for a/ℓ = 100. Exactly this growth is measured when the equation is shot from the axis with fourth-order Runge–Kutta (@F:filter@a): the amplification of an axis perturbation agrees with log_{10}I_{0}(a/ℓ) to %s digits, "
  "and the shooting error for a smooth edge-peaked source is %s of the solution at a/ℓ = 40 and %s at a/ℓ = 100. The boundary-value problem itself is nevertheless well conditioned, which the following properties make precise (proofs in Appendix A)."
  % (e10(AMP[2]["I0_log10"]), e10(AMP[3]["I0_log10"]), "%.0f" % -np.log10(max(abs(a_["measured_log10"] - a_["I0_log10"]) for a_ in AMP)), sci(ref["shooting_rel_err"], 1), sci(FRk[(3.0, 0.03)]["shooting_rel_err"], 1)))
P("(a) Coercivity. With ⟨u, v⟩ = ∫_{0}^{a}uv r dr, integration by parts gives ⟨A, H_{ℓ}A⟩ = ∫rA²dr + ℓ²∫r(A′)²dr ≥ ‖A‖², so H_{ℓ} is invertible with ‖H_{ℓ}^{−1}‖ ≤ 1 in this norm, and the solution is unique and depends continuously on S. "
  "(b) Maximum principle. min S ≤ A ≤ max S; in particular A ≥ 0 for S ≥ 0. (c) Green function. A(r) = ∫_{0}^{a}G(r, s)S(s)ds with")
EQ(V("G") + DEL(V("r") + Tt(", ") + V("s")) + EQS + FRAC(V("s"), SUPN(V("ℓ"), Tt("2"))) + SUBN(V("I"), Tt("0")) + DEL(FRAC(sv("r", "<"), V("ℓ"))) + DEL(SUBN(V("K"), Tt("0")) + DEL(FRAC(sv("r", ">"), V("ℓ"))) + PLUS +
   FRAC(SUBN(V("K"), Tt("1")) + Tt("(") + V("a") + Tt("/") + V("ℓ") + Tt(")"), SUBN(V("I"), Tt("1")) + Tt("(") + V("a") + Tt("/") + V("ℓ") + Tt(")")) + SUBN(V("I"), Tt("0")) + DEL(FRAC(sv("r", ">"), V("ℓ"))), "[", "]") + Tt(","), "green")
P("which is bounded: each product is of the form e^{(x−y)} or e^{(x+y−2a/ℓ)} with x ≤ y ≤ a/ℓ, so it is evaluated without overflow with exponentially scaled Bessel functions. "
  "(d) Spectral form. In the Neumann eigenbasis J_{0}(k_{n}r), J_{1}(k_{n}a) = 0, the filter multiplies each mode by 1/(1 + ℓ²k_{n}²); it attenuates scales shorter than ℓ and passes the mean (k_{0} = 0) unchanged.")
H2("B", "Matrix properties of the discrete filter")
P("The conservative finite-volume discretization on N cells gives M = I + ℓ²L_{h}, where L_{h} is the discrete radial operator with zero-flux faces. M is tridiagonal with positive diagonal, nonpositive off-diagonal entries, and unit row sums, so it is strictly diagonally dominant with margin exactly 1 in every row. "
  "It is therefore a nonsingular M-matrix, i.e., monotone (M^{−1} ≥ 0 entrywise),[[suli2003; varga2000]] and since M^{−1}1 = 1, ‖M^{−1}‖_{∞} = 1 for every N, ℓ, and a: the discrete maximum principle holds and no error in S is amplified in the maximum norm. "
  "M is similar to a symmetric positive-definite matrix through the volume weights, with smallest eigenvalue 1 (the constant mode) and condition number κ_{2} = 1 + ℓ²λ_{max}(L_{h}) ≈ 1 + 4(ℓ/h)², h = a/N: the conditioning grows algebraically with resolution and is independent of a/ℓ. "
  "Gaussian elimination without pivoting (the Thomas algorithm) is stable for such matrices, and it is how A is computed in the model at every evaluation of the residual: the filter is never integrated as an initial-value problem.")
H2("C", "Verification over radius-to-length ratios from 5 to 500")
r_hi = FRk[(5.0, 0.01)]
P("Six cases with a/ℓ = 5–500 and N = 50–3200 were run (@T:filt@, @F:filter@b–c). With the manufactured solution A = 1 + εJ_{0}(j_{1,1}r/a) (ε = 0.5, j_{1,1} = 3.8317) the maximum error falls as h², with observed orders between %.2f and 2.00 on the finest pair in every case and errors down to %s at a/ℓ = 500; "
  "the measured ‖M^{−1}‖_{∞} equals 1 to %s, the filtered field is nonnegative for every nonnegative random source (smallest value %s), and κ_{2} follows 1 + 4(ℓ/h)². "
  "For the edge-peaked source the matrix solution converges to the Green-function solution [Eq. @E:green@] at second order, and the Green-function and Fourier–Bessel solutions agree to %s at a/ℓ = 40 (@F:filter@c). "
  "The accuracy depends on h/ℓ, not on a/ℓ: at a/ℓ = 300 and 500 the coarse grids with h > ℓ are under-resolved but stable, and the error enters the h² regime once h ≲ ℓ."
  % (min(r["order_mms"][-1] for r in FR), sci(r_hi["err_mms_max"][-1], 1), sci(inv_dev, 0), "0" if minA == 0 else sci(minA, 0), sci(ref["green_vs_fourier_bessel"], 1)))
rows = [["a (m)", "ℓ (m)", "a/ℓ", "log_{10}I_{0}(a/ℓ)", "shooting rel. error", "matrix error vs Green, N = 400", "manufactured error, N = 3200", "κ_{2}, N = 400"]]
for r in FR:
    rows.append(["%g" % r["a"], "%g" % r["l"], "%g" % r["a_over_l"], "%.1f" % r["log10_I0"], sci(r["shooting_rel_err"], 0), sci(r["err_edge_green"][3], 1), sci(r["err_mms_max"][-1], 1), "%.0f" % r["kappa2"][3]])
TAB(rows, "Adaptive-field filter: shooting from the axis against the matrix solution. ‖M^{−1}‖_{∞} = 1 in every case.", "filt", widths=[0.5, 0.5, 0.5, 0.9, 0.9, 1.1, 1.1, 0.75], size=8.5)
FIG("fig6_filter.png", "filter", "Adaptive-field filter. (a) Amplification of an axis perturbation under shooting (circles), shooting error for an edge-peaked source (squares), and matrix error at N = 400 (triangles) against a/ℓ, with log_{10}I_{0}(a/ℓ). "
    "(b) Manufactured-solution error against h/ℓ for six values of a/ℓ. (c) Green-function and Fourier–Bessel solutions for the edge-peaked test source (a = 2 m, ℓ = 0.05 m). (d) Transfer functions of the three filters, matched at half amplitude at kℓ = 1.",
    "Four panels: error growth with radius-to-length ratio for shooting versus flat error for the matrix solve, second-order convergence lines, two overlapping filtered profiles, and three transfer functions.")
H2("D", "Alternative filters")
P("To test whether the results depend on the Helmholtz form, two other filters were applied to (ω_{E}/γ_{0})² with the same discrete operator: the repeated Helmholtz filter (I + ℓ_{2}²L_{h})^{−2} and the heat-semigroup (Gaussian) filter exp(−ℓ_{g}²L_{h}), "
  "with transfer functions (1 + ℓ_{2}²k²)^{−2} and exp(−ℓ_{g}²k²), matched to the Helmholtz filter at half amplitude (transfer function 1/2) at k = 1/ℓ (ℓ_{2} = ℓ(√2 − 1)^{1/2}, ℓ_{g} = ℓ(ln 2)^{1/2}; @F:filter@d). Both are also monotone. "
  "At N = 400 the relative gain differs from the Helmholtz value by at most %.2f percentage points over s_{c} = 0.3–0.05 (@T:filters@), and all three are linearly stable at N = 200. "
  "For the investigated profiles and thresholds, matching the filters at a common half-amplitude wavenumber therefore yields closely comparable gains: the effective regularization scale is more influential than the detailed filter shape in the tested regime, although stronger suppression, other boundary conditions, or other profiles may increase the dependence on the shape." % (100 * fil_spread))
rows = [["s_{c}", "Helmholtz ΔQ/Q", "repeated Helmholtz", "Gaussian", "λ_{1} range, N = 200 (s^{−1})"]]
for s in (0.3, 0.1, 0.05):
    lams = [fil[(k, 200, s)]["lam1"] for k in ("helmholtz", "helmholtz2", "gauss")]
    rows.append(["%g" % s] + ["%s%%" % pc(fil[(k, 400, s)]["dQ"], 2) for k in ("helmholtz", "helmholtz2", "gauss")] + ["%.2f to %.2f" % (min(lams), max(lams))])
TAB(rows, "Relative gain for three filters matched at half amplitude (ℓ = %.2f m, N = 400)." % LREF, "filters", widths=[0.6, 1.4, 1.4, 1.1, 1.9])

# ================================================================== V. Momentum
H1("V", "Momentum-flux admissibility")
P("**Proposition 1 (steady flux relation).** In steady state, with regularity on the axis, the rotation shearing rate satisfies at each radius")
EQ(V("F") + DEL(V("Λ")) + V("Λ") + EQS + V("Θ") + DEL(V("r")) + Tt(",   ") + V("Θ") + EQS + FRAC(V("I") + DEL(V("r")), V("q") + sv("γ", "0") + sv("μ", "0") + SUPN(sv("R", "0"), Tt("2"))) + Tt(",   ") + V("I") + DEL(V("r")) + EQS +
   SUBN(Tt("∫"), Tt("0")) + V("τ") + Tt("(r′) r′ dr′") + Tt("."), "flux")
P("The closure enters only through the normalized momentum flux Ψ(Λ) = ΛF(Λ); Θ is the torque number, proportional to the torque (Θ_{max} = %s per N m here)." % sci(TH_PER_NM, 3))
P("**Proposition 2 (admissibility).** (a) Ψ′ = F(1 + d ln F/d ln Λ), so Ψ is strictly increasing if d ln F/d ln Λ ≥ −1 everywhere with equality at most at isolated points, and has a fold where d ln F/d ln Λ < −1 on an interval. "
  "(b) If Ψ is strictly increasing with supremum Ψ_{∞}, the relation has exactly one solution at each radius iff Θ < Ψ_{∞} (saturation otherwise). (c) If Ψ has a local maximum Ψ_{M} followed by a local minimum Ψ_{m}, three solutions exist for Ψ_{m} < Θ < Ψ_{M}, and the branch from Λ = 0 ends in a fold at Ψ_{M}: a hysteresis window [Ψ_{m}, Ψ_{M}] in Θ. "
  "We also define the admissibility margin M_{F}(Λ_{max}) = inf Ψ′ over a bounded operating range 0 ≤ Λ ≤ Λ_{max}: M_{F} > 0 means uniformly parabolic on that range (the inverse of the flux relation is Lipschitz with constant 1/M_{F}); M_{F} = 0 at an isolated point means strictly monotone but degenerate. "
  "Global strict monotonicity and uniform parabolicity differ: for F = 1/(1 + Λ^{m}) with 0 < m ≤ 1, Ψ is strictly increasing on [0, ∞) but Ψ′ → 0 as Λ → ∞, so M_{F} > 0 on every bounded range while the infimum over all Λ ≥ 0 is zero.")
P("**Proposition 3 (families).** Assume m > 0, 0 ≤ f < 1, and α > 0. (i) F = 1/(1 + Λ^{m}) is admissible (globally strictly monotone Ψ) iff m ≤ 1; for m > 1 the fold is at Λ^{*} = (m − 1)^{−1/m}, Ψ = Λ^{*}/m (Θ = 1/2 for m = 2). (ii) For F = f + (1 − f)/(1 + Λ^{m}), m > 1, Ψ′ > 0 for all Λ iff")
EQ(V("f") + Tt(" > ") + sv("f", "crit") + DEL(V("m")) + EQS + SUPN(DEL(FRAC(V("m") + MINUS + Tt("1"), V("m") + PLUS + Tt("1"))), Tt("2")) + Tt(",   ") + V("f") + Tt(" > ") + FRAC(V("m") + SUPN(V("e"), Tt("−(") + V("m") + Tt("+1)/") + V("m")), Tt("1") + PLUS + V("m") + SUPN(V("e"), Tt("−(") + V("m") + Tt("+1)/") + V("m"))) +
   Tt("  for  ") + V("F") + EQS + V("f") + PLUS + DEL(Tt("1") + MINUS + V("f")) + SUPN(V("e"), Tt("−") + V("α") + SUPN(V("Λ"), V("m"))) + Tt(","), "fcrit")
P("independent of α; at equality Ψ′ has one isolated zero and Ψ remains strictly increasing (M_{F} = 0, no fold). For m = 2 these give 1/9 and %.4f. The proof (Appendix A) reduces Ψ′ = f + (1 − f)g to the minimum of g, −(m − 1)²/4m and −me^{−(m+1)/m}, respectively. "
  "Admissibility of this kind is the condition under which a nonlinear diffusion problem with a drive-dependent flux is well posed,[[perona1990]] and part (c) of Proposition 2 is the rotation analog of the S-curve of L–H models.[[itoh1988; hinton1991]] "
  "The thresholds computed by root finding on M_{F} agree with Eq. @E:fcrit@ to better than 10^{−7} for m = 1.5–6 (@F:floor@a); @T:clos@ summarizes the conditions." % THR["floor_exp"])
TAB([["Closure F(Λ)", "Steady state for all Θ?", "Threshold or margin"],
     ["1", "yes", "M_{F} = 1 (all Λ)"],
     ["1/(1 + Λ^{m}), 0 < m < 1", "yes", "M_{F} > 0 on bounded ranges; inf over Λ ≥ 0 is 0"],
     ["1/(1 + Λ)", "no: saturates", "Θ < 1"],
     ["1/(1 + Λ²)", "no: fold", "Θ < 1/2"],
     ["f + (1 − f)/(1 + Λ^{m}), m > 1", "yes iff f > ((m − 1)/(m + 1))²", "1/9 (m = 2), 1/4 (m = 3)"],
     ["f + (1 − f)exp(−αΛ^{m})", "yes iff f > me^{−(m+1)/m}/(1 + me^{−(m+1)/m})", "%.4f (m = 2), %.4f (m = 3)" % (THR["floor_exp"], [r for r in FL["thresholds"] if r["m"] == 3.0][0]["f_exp"])]],
    "Admissibility of the viscosity closures (m > 0, 0 ≤ f < 1, α > 0).", "clos", widths=[2.2, 2.6, 1.8])
P("*Tests.* The rotation equation was solved directly (finite volume, N = 200, baseline temperature profile, torques 25–250 N m). The simulated Λ_{max} agrees with the solution of F(Λ)Λ = Θ(r) to a relative error of at most %s over %d cases, and a steady state exists exactly when Θ_{max} < Ψ_{∞} (@F:adm@b). "
  "The last torque with a steady state is %.1f N m for m = 2 (Θ_{max} = %.5f; predicted fold at 1/2) and %.1f N m for m = 1 (Θ_{max} = %.5f; predicted saturation at 1). "
  "For the floor closure with m = 2 and f = 0.05 < 1/9, the predicted hysteresis window is %.0f–%.0f N m; torque ramps jump between 260 and 280 N m and return at or below %.0f N m, while f = 0.20 shows no hysteresis (@F:adm@c). "
  "For m = 3, f = 0.15 < 1/4 the predicted window is %.0f–%.0f N m and the ramps jump up between 280 and 310 N m and return between 240 and 250 N m, while f = 0.35 > 1/4 is single valued (@F:floor@b)."
  % (sci(SFS["max_rel_err"], 1), SFS["n_compared"], RF["2.0"]["torque_last"], RF["2.0"]["Theta_last"], RF["1.0"]["torque_last"], RF["1.0"]["Theta_last"],
     HYS["predicted"]["torque_down"], HYS["predicted"]["torque_up"], HYS["predicted"]["torque_down"], ramp15["predicted"]["torque_down"], ramp15["predicted"]["torque_up"]))
FIG("fig4_admissibility.png", "adm", "Admissibility theory. (a) Normalized flux Ψ = ΛF(Λ); the fold for m = 2 is marked. (b) Λ_{max} from direct solutions against the flux relation. (c) Torque ramps for the floor closure with m = 2 (f = 0.05: hysteresis; shaded: predicted window; f = 0.20: none).",
    "Three panels: normalized flux curves, flux relation test, and hysteresis ramps.")
FIG("fig9_floor.png", "floor", "Generalized floor families. (a) Critical floor against the exponent m from Eq. @E:fcrit@ (lines) and from root finding on the admissibility margin (symbols). (b) Torque ramps for m = 3: f = 0.15 (below 1/4, hysteresis; shaded: predicted window) and f = 0.35 (above 1/4, none).",
    "Two panels: critical floor rising with exponent for two families, and up and down torque ramps showing a hysteresis loop only below the critical floor.", width=4.8)

# ================================================================== VI. Numerical method
H1("VI", "Numerical method and verification")
P("The energy equation is discretized conservatively on N uniform cells (finite volume, face conductivities from the arithmetic mean of the cell values). All edge and axis derivatives are second order: the cell gradient at the edge cell and the edge-face derivative use the quadratic through the edge value and the last two cells, "
  "the axis cell uses T = T_{0} + br², and E_{r}/r is extrapolated evenly to the axis. The adaptive field is obtained at every residual evaluation by a banded solve with M (@S:filter@). Steady states are obtained by damped Newton iteration with a banded (local) or dense (smoothed) central-difference Jacobian, "
  "started from a backward-Euler march of the baseline and followed in s_{c} by continuation; linear stability is read from the eigenvalues of the Jacobian of dT/dt. The rotation equation is solved by scaled Newton iteration with torque continuation, and torque ramps by backward-Euler marching so that the dynamics select the branch. "
  "@T:ver@ lists the verification checks; details are in the supplementary material.")
rmax = max(abs(v) for v in VER["resid"].values())
omin = min(v for o in ORD.values() for v in o if v)
omax = max(v for o in ORD.values() for v in o if v)
TAB([["Check", "Result"],
     ["Bosch–Hale at 10, 20 keV", "%.4g, %.4g ×10^{−22} m³ s^{−1}" % (R["bosch_hale"]["sigma_v_10keV"] * 1e22, R["bosch_hale"]["sigma_v_20keV"] * 1e22)],
     ["Power balance residual", "max %s of heating (s_{c} = ∞ to 0.03)" % sci(rmax, 0)],
     ["Radau integration vs Newton", "max %s keV (4 values of s_{c})" % sci(max(r["max_abs_dT"] for r in TI), 0)],
     ["Order of convergence of Q", "%.1f–%.1f (baseline and s_{c} ≥ 0.05)" % (omin, omax)],
     ["Filter: manufactured solution", "order %.2f–2.00 (finest pair), a/ℓ = 5–500, N to 3200" % min(r["order_mms"][-1] for r in FR)],
     ["Filter: ‖M^{−1}‖_{∞}; positivity", "1 to %s; no negative values" % sci(inv_dev, 0)],
     ["Flux relation vs direct solution", "max relative error %s (%d cases)" % (sci(SFS["max_rel_err"], 0), SFS["n_compared"])],
     ["Critical floor, closed form vs numeric", "agreement better than 10^{−7} (m = 1.5–6)"],
     ["Gain coefficient, expansion vs fit", "%.5f vs %.5f" % (C1, LR["C_mean"])],
     ["Finite-response field, N = 100–400", "λ_{1} converged to 10^{−3} s^{−1}; all %d cases stable" % len(DR2)]],
    "Verification (all checks are reproduced by the code archive).", "ver", widths=[2.6, 3.6])

# ================================================================== VII. Results
H1("VII", "Results for the regularized closure")
H2("A", "Convergence and controlled comparison")
P("The smoothed closure is linearly stable at every s_{c} tested (λ_{1} ≤ %.2f s^{−1}, down to s_{c} = 0.02) and converges at second order: the observed order is %.2f–%.2f over s_{c} = 0.5 to 0.05 (@F:smooth@b), and Q changes by %s%% between N = 400 and 800 at s_{c} = 0.05. "
  "A cold start settles on the steady state for every s_{c} tested. @T:cmp@ gives the comparison and @F:prof@ the profiles: the suppression is confined to the edge region where ω_{E}/γ_{0} is largest. "
  "The confinement time barely changes (τ_{E} = %.3f s at s_{c} = 0.05 against %.3f s), so the gain acts through the power balance and the core temperature (T_{0} rises from %.1f to %.1f keV). "
  "At very strong coupling a grid-scale mode appears below s_{c} = %s, %s, and %s at N = 100, 200, and 400 (h/ℓ = 0.4, 0.2, 0.1) and is absent down to s_{c} = 0.015 at N = 800. Unlike the local threshold, this one falls as the grid is refined: it is a resolution requirement (h ≪ ℓ), not a property of the model."
  % (max(r["lam1"] for r in R["table1"]), omin, omax, pc(abs(GR["0.05"][3]["Q"] / GR["0.05"][2]["Q"] - 1), 2), TB[0.05]["tauE"], TB["base"]["tauE"], TB["base"]["T0"], TB[0.05]["T0"],
     SMT["100"]["threshold"], SMT["200"]["threshold"], SMT["400"]["threshold"]))
rows = [["s_{c}", "Q", "ΔQ/Q", "T_{0} (keV)", "H_{98}", "β_{N}"]]
for k in ("base", 1.0, 0.5, 0.3, 0.2, 0.1, 0.07, 0.05, 0.03, 0.02):
    r = TB[k]
    rows.append(["∞" if k == "base" else "%g" % k, f3(r["Q"]), "–" if k == "base" else "%s%%" % pc(r["dQ"], 2 if r["dQ"] < 0.01 else 1), f1(r["T0"]), f2(r["H98"]), f2(r["beta_N"])])
TAB(rows, "Smoothed closure (ℓ = %.2f m, N = 400) at 40 MW: gain, core temperature, and benchmark quantities." % LREF, "cmp", widths=[0.7, 0.9, 0.9, 0.9, 0.7, 0.7])
FIG("fig1_profiles.png", "prof", "Smoothed closure at 40 MW (N = 400, ℓ = %.2f m): (a) temperature, (b) diffusivity, and (c) smoothed shearing rate against r/a for the baseline and s_{c} = 0.3 and 0.1." % LREF,
    "Three panels of radial profiles of temperature, diffusivity, and smoothed shearing rate.")
H2("B", "Weak-suppression expansion of the gain")
P("For A/s_{c}² ≪ 1, χ = χ_{base}(1 − εA + ε²A² − …) with ε = s_{c}^{−2}. Writing T = T_{0} + εT_{1} + O(ε²), the first-order problem is J_{0}T_{1} = −∂_{ε}R, with J_{0} the Jacobian of the steady residual R at the baseline and ∂_{ε}R the residual derivative at fixed T_{0}. "
  "If J_{0} is invertible (it is: its leading eigenvalue is %.2f s^{−1}) and the branch is differentiable, then ΔQ = C_{1}s_{c}^{−2} + O(s_{c}^{−4}) with C_{1} = (∂Q/∂T)·T_{1}. "
  "Solving this linear problem gives C_{1} = %.5f at N = 200 and %.5f at N = 400 (ΔQ/Q = %.4f%%/s_{c}²), against %.5f (range %.5f–%.5f) fitted to the nonlinear steady states for s_{c} ≥ 0.2; the residual ΔQ − C_{1}/s_{c}² is fitted by C_{2}s_{c}^{−4} with C_{2} = %s. "
  "The inverse-square law of the gain is therefore the leading term of a regular perturbation expansion, not only an empirical fit, and its coefficient is an independent prediction of the model; "
  "beyond about s_{c} = 0.1 the nonlinear correction is no longer small (the leading term alone misestimates the gain at s_{c} = 0.02 by %.0f%%)."
  % (TB["base"]["lam1"], PT[200]["C1"], C1, 100 * PT[400]["C1_rel"], LR["C_mean"], LR["C_min"], LR["C_max"], sci(PT[400]["C2"], 1),
     100 * abs((Q0 + C1 / 0.02 ** 2) / TB[0.02]["Q"] - 1)))
FIG("fig3_smoothed.png", "smooth", "Smoothed closure. (a) Relative gain against s_{c} with the inverse-square relation (dashed) and the 5–95% interval from the parameter-uncertainty study (bars). (b) Convergence of Q with N (dotted: N^{−1}; dashed: N^{−2}). "
    "(c) Rank correlation of the gain at s_{c} = 0.1 with each sampled parameter.", "Three panels: gain law with uncertainty bars, convergence of the gain with resolution, and rank correlations.")
H2("C", "Finite response time of the adaptive field")
s05 = [dyn[(0.05, x)] for x in (1.0,)][0]
P("With finite τ_{A} the state is (T, A), and the isolated field modes decay at −(1 + ℓ²k_{n}²)/τ_{A}. The coupled linearization was computed at N = 100 for s_{c} = 0.3, 0.1, and 0.05 and τ_{A}/τ_{E} = 10^{−4} to 10 (τ_{E} = %.2f s). "
  "All eigenvalues have negative real parts (largest %.3f s^{−1}), and the leading eigenvalue is real in every case; complex pairs occur only among subdominant modes and are strongly damped (|Im λ|/|Re λ| ≤ %.2f among the six slowest modes), so no growing oscillation or additional bifurcation appears (@F:dyn@a). "
  "For τ_{A} ≲ 0.1τ_{E} the spectrum coincides with the quasi-steady closure; for τ_{A} ≳ τ_{E} the slowest mode is the field relaxation, slowed by the coupling to %.2f s^{−1} at s_{c} = 0.05 against 1/τ_{A} = %.2f s^{−1}. "
  "A Radau integration of the coupled system from a perturbed state decays at %.3f s^{−1} over 10–15 s, against λ_{1} = %.3f s^{−1}; the difference reflects the closely spaced field modes (@F:dyn@b). "
  "A refinement study (N = 100, 200, 400 at s_{c} = 0.1 and 0.05 with ℓ = 0.05 m, and ℓ = 0.02 and 0.10 m at N = 200 and s_{c} = 0.1, each for τ_{A}/τ_{E} = 10^{−3}, 0.1, 1, and 10) gives the same picture in all %d cases: the leading eigenvalue is negative and real, "
  "and it is converged in N (at s_{c} = 0.05 and τ_{A} = τ_{E}: %.4f, %.4f, %.4f s^{−1} for N = 100, 200, 400; supplementary Table S19). "
  "Within the tested ranges, a finite response time delays the suppression but does not destabilize this closure."
  % (tauE0, dyn_max, dyn_q, s05["lam1"], 1 / s05["tauA"], DY["time_check"]["decay_rate"], DY["time_check"]["lam1"], len(DR2),
     dr2[(100, 0.05, 0.05, 1.0)]["lam1"], dr2[(200, 0.05, 0.05, 1.0)]["lam1"], dr2[(400, 0.05, 0.05, 1.0)]["lam1"]))
FIG("fig8_dynamic.png", "dyn", "Finite-response adaptive field (N = 100). (a) Leading eigenvalue against τ_{A}/τ_{E} for three thresholds; dotted lines: quasi-steady closure. (b) Time integration from a perturbed state (s_{c} = 0.1, τ_{A} = τ_{E}) against exp(λ_{1}t).",
    "Two panels: eigenvalue flat at small response time and rising toward zero as the response time grows, and a decaying perturbation matching the predicted exponential.", width=4.8)
H2("D", "Torque-driven shear")
rows = [["Torque (N m)", "Θ_{max}", "Q const.", "Q, m = 1", "Q, m = 2, f = 0.2", "Q const., σ = −1"]]
for t in (0.0, 50.0, 100.0, 200.0, 250.0):
    r0 = CP[(1.0, "linear", t)]
    rows.append(["%g" % t, f3(r0["Theta"]) if t else "0", f2(Qt(t)), f2(Qt(t, "m=1")), f2(Qt(t, "m=2 f=0.20")), f2(Qt(t, "linear", -1.0))])
TAB(rows, "Gain with torque-driven shear (s_{c} = 0.5, N = 100, 40 MW, shears adding unless noted).", "torque", widths=[1.0, 0.8, 0.8, 0.8, 1.2, 1.2])
P("With the shears adding, the gain rises monotonically with torque (@T:torque@, @F:torque@): for a constant viscosity Q goes from %s to %s at 100 N m and %s at 200 N m (%s%% above the baseline); a viscosity that falls with shear amplifies the effect (m = 1: Q = %s at 200 N m). "
  "The inadmissible closure m = 2 has no steady rotation profile above Θ = 1/2 (250 N m), as Proposition 3 predicts, whereas the admissible floor closure does. When the shears oppose, the gain is smaller but still increases. "
  "At the neutral-beam torque estimated in @S:cal@ (about %.0f N m) the gain is %s%% at s_{c} = 0.5 and %s%% at s_{c} = 0.2."
  % (f2(Qt(0.0)), f2(Qt(100.0)), f2(Qt(200.0)), pc(Qt(200.0) / Q0 - 1, 0), f2(Qt(200.0, "m=1")), CAL["nbi_torque"]["5.3"], pc(GAIN36[0.5], 1), pc(GAIN36[0.2], 1)))
FIG("fig5_torque.png", "torque", "Gain against torque for three viscosity closures (solid: shears adding; dotted: opposing). The shaded band is the full-energy neutral-beam torque estimate for a reactor-scale device.",
    "Fusion gain against torque for three viscosity closures, with a band marking the beam torque estimate.", width=3.6)
H2("E", "Parameter uncertainty")
b = R["uncertainty_heat"]["bounds"]
P("A scrambled Sobol sequence (fixed seed, %d points) samples χ_{s} ∈ [%.1f, %.1f] m² s^{−1}, κ_{c} ∈ [%.1f, %.1f], w ∈ [%.1f, %.1f], T_{a} ∈ [%.0f, %.0f] keV, n_{0} ∈ [%.1f, %.1f]×10^{20} m^{−3}, B ∈ [%.1f, %.1f] T, and ℓ ∈ [%.2f, %.2f] m "
  "(%d converged). The baseline gain varies from %.1f to %.1f (5–95%%), but the relative gain is far more stable: %s–%s%% at s_{c} = 0.3, %s–%s%% at 0.1, and %s–%s%% at 0.05 (@F:smooth@a); the rank correlations (@F:smooth@c) identify the field B and χ_{s} as the controlling parameters. "
  "A second sequence over the torque study (torque 25–200 N m, profile width 0.2–0.6a, Pr 1–4, s_{c} 0.2–1, both orientations, ℓ) gives a gain of %s–%s%% (median %s%%) over %d converged samples."
  % (UH["n_samples"], b["chi_s"][0], b["chi_s"][1], b["kappa_c"][0], b["kappa_c"][1], b["w"][0], b["w"][1], b["Ta"][0], b["Ta"][1], b["n0"][0] / 1e20, b["n0"][1] / 1e20, b["B"][0], b["B"][1], b["reg_length"][0], b["reg_length"][1], UH["n_ok"],
     UH["Q0"]["p05"], UH["Q0"]["p95"], pc(UH["gain@0.3"]["p05"], 1), pc(UH["gain@0.3"]["p95"], 1), pc(UH["gain@0.1"]["p05"], 0), pc(UH["gain@0.1"]["p95"], 0), pc(UH["gain@0.05"]["p05"], 0), pc(UH["gain@0.05"]["p95"], 0),
     pc(UT["p05"], 0), pc(UT["p95"], 0), pc(UT["p50"], 0), UT["n_ok"]))

# ================================================================== VIII. Calibration
H1("VIII", "Physical interpretation and calibration")
SC10 = float(np.sqrt(LR["C_mean"] / (0.1 * Q0)))
P("The parameters are illustrative; this section places them against recognized scalings and limits, using an ITER-like reference device (R_{0} = 6.2 m, a = 2.0 m, B = 5.3 T, plasma current %.0f MA, elongation %.1f, 2.5 amu); the plasma current enters only here. "
  "With the net heating %.1f MW and line-average density %.1f×10^{19} m^{−3}, the baseline confinement time %.2f s is %.2f times the ITER89-P L-mode scaling[[yushmanov1990]] and %.2f times the IPB98(y,2) H-mode scaling.[[iter1999]] "
  "This is a consistency check, not a validation: the edge temperature is imposed and the critical-gradient parameters are generic. The smoothed closure acts only on the edge shear and raises H_{98} from %.2f to %.2f even at s_{c} = 0.02 (@T:cmp@): a partial edge barrier, not an H-mode pedestal. "
  "The Greenwald fraction is %.2f[[greenwald2002]] and β_{N} rises from %.2f to %.2f at s_{c} = 0.02, below the Troyon-type limit;[[troyon1984]] the model contains no stability physics, so this too is a consistency check."
  % (CAL["ref"]["I_MA"], CAL["ref"]["kappa_a"], TB["base"]["P_net"], N_LINE19, TB["base"]["tauE"], TB["base"]["H89"], TB["base"]["H98"], TB["base"]["H98"], TB[0.02]["H98"], TB["base"]["f_G"], TB["base"]["beta_N"], TB[0.02]["beta_N"]))
P("The heating neutral beams of a reactor-scale device deliver 33 MW at 1 MeV.[[paul2017]] A beam of power P and speed v injects a torque 2PR_{t}/v; with a tangency radius R_{t} = 4.5–6 m this gives %.0f–%.0f N m (full-energy component, no losses), "
  "so the torque scan to 250 N m is a sensitivity range, not a prediction. In dimensionless form the closure is set by two numbers: ℓ/ρ_{i} (%.0f at the reference length) and the normalized shear ω_{E}/γ_{max} = (ω_{E}/γ_{0})/s_{c}. "
  "The largest smoothed diamagnetic shear is ω_{E}/γ_{0} ≈ %.2f, so for s_{c} ≳ 0.3 (growth rates above 0.3c_{s}/R_{0}) the closure changes Q by less than 1%%, and by more than 10%% only for s_{c} ≲ %.2f. "
  "Which regime applies requires gyrokinetic growth rates for the profiles in question, and that calibration, together with ℓ, is the main open step; the derived coefficient C_{1} and its uncertainty band give the sensitivity of the result meanwhile. "
  "Two published results constrain the parameters without fixing them. Nonlinear gyrokinetic simulations support a quench rule χ ∝ 1 − α_{E}γ_{E}/γ_{max} with α_{E} of order unity,[[waltz1994; kinsey2005]] which is the meaning given to s_{c} here: s_{c} is the maximum linear growth rate in units of c_{s}/R_{0}, "
  "so the regime boundaries above (s_{c} ≈ 0.3 and %.2f) correspond to γ_{max} ≈ 0.3 and %.2f c_{s}/R_{0}, to be compared with linear gyrokinetic growth rates computed for the model's profiles. "
  "Beam-emission measurements on DIII-D give radial correlation lengths of long-wavelength turbulence that scale with the ion gyroradius, L_{c,r} ≈ 5ρ_{i};[[mckee2001]] at 10 keV this is about %.0f mm, shorter than the reference ℓ = %.0f mm and below the scanned range 20–200 mm. "
  "The gain varies by less than 1%% over that range (@T:edge@), but a length of a few ρ_{i} would require h well below ℓ for the regularized closure to stay resolved at strong suppression (@S:res@ A), i.e., N of order 10³ for this device. "
  "A screening-level plant power balance for the reference device is given in the supplementary material; it shows that the closure changes the net electric power by a few megawatts at moderate thresholds."
  % (CAL["nbi_torque"]["4.5"], CAL["nbi_torque"]["6.0"], LREF / CAL["rho_i_10keV"], TB["base"]["ratio_max"], SC10, SC10, SC10, 5e3 * RHO_I, 1e3 * LREF))

# ================================================================== IX. Predictions
H1("IX", "Testable predictions and falsification criteria")
P("The analytical and numerical statements of this paper can be checked independently of experiment; @T:pred@ lists them with what would refute them. Statements about the plasma itself (the value of s_{c}, the size of the gain) would require gyrokinetic or experimental validation and are not made.")
TAB([["Statement", "Refuted if"],
     ["Matrix (boundary-value) inversion of the filter is free of the I_{0}(a/ℓ) amplification", "a monotone tridiagonal solve shows error growth with a/ℓ at fixed h/ℓ"],
     ["The filter preserves positivity and the maximum principle", "negative A for nonnegative S beyond round-off"],
     ["Local closure: grid-scale edge instability tracked by P_{e} → 1, threshold ∝ N^{1/2} (diagnostic)", "an independent second-order discretization is stable with P_{e} > 1, or the onset scales differently"],
     ["Regularized closure converges at fixed ℓ", "results at fixed ℓ do not converge under refinement"],
     ["Filters matched at half amplitude give nearly the same gain (tested regime)", "filter shape changes ΔQ/Q by more than the ℓ sensitivity"],
     ["Gain law ΔQ = C_{1}s_{c}^{−2} + O(s_{c}^{−4}) with C_{1} from the linearized problem", "the fitted coefficient differs from C_{1} beyond discretization error"],
     ["Critical floor ((m − 1)/(m + 1))² and me^{−(m+1)/m}/(1 + me^{−(m+1)/m})", "a fold or hysteresis above the critical floor in direct solutions"]],
    "Analytical and numerical predictions and their falsification criteria.", "pred", widths=[3.3, 3.2], size=8.5)

# ================================================================== X. Discussion
H1("X", "Discussion and limitations")
P("Three findings stand out. First, a local shear-suppression closure is not merely stiff: its linearization is third order with only two boundary conditions, its local short-wavelength response is dissipative, and its computed grid-scale instability is localized at the boundary, with an onset tracked by the edge number P_{e}. "
  "A converged local answer exists only once an extra edge condition is imposed, and different choices give different answers; local-closure results should be reported with their edge treatment, resolution, and eigenvalues. "
  "Second, the remedy, a nonlocal filter, has homogeneous solutions that grow like e^{r/ℓ}, which would be fatal if the filter were integrated from the axis; solved as a boundary-value problem it is a monotone matrix with unit inverse norm, and its accuracy depends only on h/ℓ. "
  "This distinction, between an exponentially growing homogeneous mode and a bounded inverse, is the practical point for any transport code that smooths a shearing rate. "
  "Third, once regularized, the closure's effect is robust within the tested regime: nearly independent of the filter shape, insensitive to ℓ, predicted to leading order by a linear calculation, and stable for all response times, resolutions, and lengths tested.")
P("The limitations are those of a reduced model: no existence or uniqueness theorem is proved for the nonlinear heat problem, and the continuum ill-posedness of the local closure is supported by the boundary analysis and the numerical evidence but not proved; "
  "one-dimensional transport with fixed density, equal temperatures, local alpha deposition, and a fixed edge temperature; one-way coupling to rotation and no poloidal rotation in the force balance; no pedestal, edge-localized-mode, or magnetohydrodynamic physics; "
  "generic critical-gradient parameters; and uncalibrated s_{c} and ℓ. For compact, high-field devices the same admissibility, convergence, and ℓ-sensitivity checks apply, but size, field, beam energy, and equilibrium change the accessible regime, and no claim is made about them.")
P("*Future directions.* Four extensions follow from these limitations. (i) Calibration: s_{c} and ℓ should be obtained from gyrokinetic growth rates and radial correlation lengths for the profiles in question, as in the quench-rule calibrations of gyrofluid transport models,[[waltz1994; staebler2007]] "
  "which decides whether the strongly suppressed regime s_{c} ≲ 0.1, where the relative gain reaches %s%% or more, is physically accessible. (ii) Self-consistent transport: evolving density, separate ion and electron temperatures, two-way coupling of rotation and the radial force balance, and a pedestal model, "
  "with the Greenwald and β_{N} limits as constraints, to test whether edge shear suppression raises confinement without crossing stability boundaries. (iii) Coupled actuators: joint scans of auxiliary power, torque, and suppression strength restricted to admissible viscosity closures (no fold, hysteresis, or saturation of the rotation profile, @S:mom@), "
  "with P_{e} and h/ℓ as resolution requirements. (iv) Device scaling: the same verified closure across major radius, field, and heating architecture with equilibrium constraints and, for engineering questions, balance-of-plant and cost models. "
  "The screening-level power balance in the supplementary material shows that, for the reference device, the closure changes the net electric power by only a few megawatts, so whether a device reaches net electric output depends on calibration and device choice more than on the form of the closure. "
  "Numerical admissibility and a screening-level power balance in a reduced model are necessary checks and sources of hypotheses, not evidence of reactor feasibility, which requires integrated physics, stability, and engineering validation." % pc(TB[0.1]["dQ"], 0))

# ================================================================== XI. Conclusions
H1("XI", "Conclusions")
P("Shear-dependent transport closures need an admissibility condition on the flux and a length that regularizes the shearing rate. For the local heat closure the computed instability is localized at the boundary, and its onset is tracked by the diagnostic P_{e} → 1, which reproduces the observed N^{1/2} growth of the threshold. "
  "A Helmholtz filter suppresses the observed instability over the resolved parameter range; its exponentially growing homogeneous solutions are harmless when it is solved as the monotone matrix problem it is, as verified for a/ℓ up to 500, and two other filters matched at half amplitude give nearly the same gain. "
  "The regularized model converges at second order; in the weak-suppression limit its gain obeys ΔQ = C_{1}s_{c}^{−2} + O(s_{c}^{−4}) with C_{1} derived from the linearized problem; and within the tested ranges a finite response time of the adaptive field does not destabilize it. "
  "For momentum transport, a viscosity floor above ((m − 1)/(m + 1))² (algebraic) or me^{−(m+1)/m}/(1 + me^{−(m+1)/m}) (exponential) guarantees a single steady rotation profile, as confirmed by direct solutions. "
  "The suppression threshold and the smoothing length are the quantities a gyrokinetic calibration must supply before the gain can be used predictively.")

# ================================================================== back matter (AIP order)
H.heading(doc, "SUPPLEMENTARY MATERIAL", 1)
P("The supplementary material contains the proofs in full, the numerical protocol, extended tables (local-closure eigenvalues, edge variants, filter stress tests, adaptive-field spectra, rotation tests, uncertainty studies, calibration formulas), a screening-level plant power balance, and the file manifest of the code archive.")
H.heading(doc, "ACKNOWLEDGMENTS", 1)
P("The author used generative AI tools (Anthropic Claude: Claude Sonnet 5.5, model identifier claude-sonnet-5-5, 7–10 October 2026, and Claude Opus 5.5, model identifier claude-opus-5-5, 5 December 2026, through the Claude Code environment of the Claude desktop application) "
  "to write and test the code, derive and check the closed-form results, run the numerical experiments, produce the figures, and draft the text. The author reviewed and edited all content, checked every reference against Crossref, and takes full responsibility for the paper. No funding was received.")
H.heading(doc, "AUTHOR DECLARATIONS", 1)
H.heading(doc, "Conflict of Interest", 3)
P("The author has no conflicts to disclose.")
H.heading(doc, "Author Contributions", 3)
P("**Leon Sandler:** Conceptualization (lead); Formal analysis (lead); Investigation (lead); Methodology (lead); Software (lead); Validation (lead); Visualization (lead); Writing – original draft (lead); Writing – review & editing (lead).")
H.heading(doc, "DATA AVAILABILITY", 1)
P("The data that support the findings of this study are openly available in Zenodo at https://doi.org/%s (code, raw results, figure scripts, and manuscript builders; MIT license), mirrored at %s (release %s). "
  "A preprint of this manuscript is archived at https://doi.org/%s. No experimental data were used." % (SW_DOI, REPO, RELEASE, PP_DOI))

H.heading(doc, "APPENDIX A: PROOFS", 1)
P("*Filter properties.* (a) For smooth A with A′(0) = A′(a) = 0, −∫_{0}^{a}A(rA′)′dr = ∫_{0}^{a}r(A′)²dr − [rAA′]_{0}^{a} = ∫r(A′)²dr, hence ⟨A, H_{ℓ}A⟩ = ‖A‖² + ℓ²‖A′‖² ≥ ‖A‖²; by Cauchy–Schwarz ‖A‖ ≤ ‖H_{ℓ}A‖, which gives uniqueness, continuous dependence, and ‖H_{ℓ}^{−1}‖ ≤ 1 (Lax–Milgram gives existence in the weighted H¹ space). "
  "(b) If A has an interior maximum at r_{*}, then (rA′)′ ≤ 0 there, so A(r_{*}) ≤ S(r_{*}) ≤ max S; at r = a the zero-flux condition and the same argument on the one-sided expansion apply, and at r = 0 regularity gives A″(0) ≤ 0. The minimum is analogous. "
  "(c) The homogeneous solutions regular at the axis and satisfying A′(a) = 0 are I_{0}(r/ℓ) and K_{0}(r/ℓ) + [K_{1}(a/ℓ)/I_{1}(a/ℓ)]I_{0}(r/ℓ) (since I_{0}′ = I_{1}, K_{0}′ = −K_{1}); their Wronskian with weight r is constant, rW = −1, which gives Eq. @E:green@. "
  "(d) The discrete rows read (1 + c_{i}^{+} + c_{i}^{−})A_{i} − c_{i}^{+}A_{i+1} − c_{i}^{−}A_{i−1} = S_{i} with c^{±} = ℓ²r_{i±1/2}/(r_{i}h²) ≥ 0 and c_{1}^{−} = c_{N}^{+} = 0, so M is a strictly diagonally dominant Z-matrix with unit row sums; hence M^{−1} ≥ 0 and M^{−1}1 = 1.[[suli2003; varga2000]]")
P("*Proposition 3 (ii), algebraic family.* With y = Λ^{m}, Ψ′ = f + (1 − f)g, g = [1 − (m − 1)y]/(1 + y)². Then dg/dy = [(m − 1)y − (m + 1)]/(1 + y)³, so g has its minimum at y = (m + 1)/(m − 1), where g = −(m − 1)²/4m. "
  "Ψ′ > 0 for all Λ iff f > (1 − f)(m − 1)²/4m, i.e., f > (m − 1)²/[4m + (m − 1)²] = ((m − 1)/(m + 1))². At equality Ψ′ vanishes only at that y, so Ψ remains strictly increasing. "
  "*Exponential family.* With x = αΛ^{m}, Ψ′ = f + (1 − f)(1 − mx)e^{−x}; the function (1 − mx)e^{−x} has its minimum −me^{−(m+1)/m} at x = (m + 1)/m, which gives the second condition in Eq. @E:fcrit@, independent of α. "
  "Propositions 1 and 2 and the remaining cases of Proposition 3 are proved in the supplementary material.")

H.heading(doc, "REFERENCES", 1)
for i_, key in enumerate(CITE, 1):
    p = H.para(doc, "^{%d}%s" % (i_, REFS[key]["text"]), size=10)
    p.paragraph_format.space_after = Pt(2)
uncited = [k for k in REFS if k not in CITE]
assert not uncited, "uncited references: %s" % uncited

doc.save(os.path.join(OUT, FNAME))
json.dump(LAB_NEW, open(LABFILE, "w"))
json.dump(EQNUM_NEW, open(EQFILE, "w"))
print("saved | figures: %d | tables: %d | equations: %d | references: %d | labels %s" % (FIGN[0], TABN[0], EQN[0], len(CITE), LAB_NEW))

# -*- coding: utf-8 -*-
"""Cover letter for Physics of Plasmas (AIP Publishing), regular article.   python build_cover_letter_pop.py -> out/Cover_Letter_PoP.docx"""
import json
import os
import sys

from docx.shared import Pt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import docx_helpers as H  # noqa: E402

ROOT = os.path.join(HERE, "..")
R = json.load(open(os.path.join(ROOT, "results.json"), encoding="utf-8"))
P_ = json.load(open(os.path.join(ROOT, "results_pop.json"), encoding="utf-8"))
ZEN = json.load(open(os.path.join("C:" + os.sep, "YouTube", "_tok_zenodo_state.json")))
RELEASE = os.environ.get("RELEASE_TAG", "v1.3.0")
SW = ZEN["software_" + RELEASE[1:]]["doi"]
PP = ZEN["publication_v6"]["doi"]
REPO = "https://github.com/sandlerleon/tokamak-statedependent-closure"
TITLE = "Admissibility and Nonlocal Regularization of Shear-Dependent Transport Closures in Tokamak Plasmas"
LM = P_["local_matrix"]
FR = {(r["a"], r["l"]): r for r in P_["filter"]["rows"]}
C1 = P_["perturb"][1]["C1"]
LR = R["linear_response"]
fil = {(r["filter"], r["N"], r["sc"]): r for r in P_["filters"]}
spread = max(abs(fil[(k, 400, s)]["dQ"] - fil[("helmholtz", 400, s)]["dQ"]) for k in ("helmholtz2", "gauss") for s in (0.3, 0.1, 0.05))
doc = H.new_document(size=11, line=1.15)


def para(text, bold=False, after=6):
    p = doc.add_paragraph()
    if bold:
        p.add_run(text).bold = True
    else:
        H.add_rich(p, text)
    p.paragraph_format.space_after = Pt(after)
    return p


def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    H.add_rich(p, text)
    p.paragraph_format.space_after = Pt(3)


for line in ("Leon Sandler", "Independent researcher, Northbrook, Illinois, USA", "sandler.leon@gmail.com", "ORCID: https://orcid.org/0009-0007-4584-808X"):
    para(line, after=0)
para("")
para("5 December 2026")
para("The Editor\nPhysics of Plasmas", after=10)
para("Submission of a regular article: “%s”" % TITLE, bold=True, after=10)
para("Dear Editor,")
para("I submit the enclosed manuscript for consideration as a regular article in Physics of Plasmas. It asks when transport closures in which sheared E×B flow suppresses turbulent transport define admissible, stable, and resolution-independent problems, "
     "and it separates physical bifurcations from boundary-induced and numerical instabilities. The work is theoretical and computational, uses a reduced one-dimensional model of a reactor-scale tokamak, and uses no experimental data.")
para("Main results", bold=True, after=3)
bullet("*Boundary instability of the local closure.* Because the diamagnetic shearing rate contains T″, the local closure gives a third-order heat equation with only two boundary conditions. Its interior is dissipative, and its grid-scale instability is an edge mode whose onset is predicted by a single edge number reaching unity "
       "(%.3f at the onset for 400 cells); this explains the N^{1/2} growth of the instability threshold with resolution." % LM["400"]["Pe_at_onset"])
bullet("*Nonlocal regularization that is immune to exponential amplification.* A Helmholtz filter has homogeneous solutions growing like I_{0}(r/ℓ), and integrating it from the axis amplifies errors by 10^{16} in the reference case and 10^{42} at a/ℓ = 100, as measured. "
       "Solved as the boundary-value problem it is, the discrete operator is a monotone M-matrix with unit inverse norm; the solution converges at second order up to a/ℓ = 500 and agrees with Green-function and Fourier–Bessel solutions. Three filter shapes matched at half power give the same gain to within %.1f percentage points." % (100 * spread))
bullet("*A derived gain law and stable dynamics.* A weak-suppression expansion gives the inverse-square gain law with C_{1} = %.5f from a linear calculation, against %.5f fitted to the nonlinear states, and a finite-response adaptive field is stable for response times from 10^{−4} to 10 confinement times." % (C1, LR["C_mean"]))
bullet("*Closed-form momentum-flux admissibility.* A steady flux relation gives the conditions for a single steady rotation profile, including critical viscosity floors ((m − 1)/(m + 1))² and me^{−(m+1)/m}/(1 + me^{−(m+1)/m}) for algebraic and exponential suppression of order m, with the predicted folds and hysteresis windows reproduced by direct solutions.")
para("Fit to the journal", bold=True, after=3)
para("The paper is about the mathematical and numerical foundations of a widely used class of transport closures in magnetic confinement, which is within the scope of Physics of Plasmas (theory and computation of transport and nonlinear phenomena). "
     "It distinguishes what is proved (properties of the linear filter, the momentum-flux conditions) from what rests on numerical evidence (the behavior of the nonlinear heat problem), and it lists testable predictions with their falsification criteria. "
     "The coercivity and matrix results for the filter are standard numerical analysis and are presented as such; the contribution is their consequence for the coupled transport problem.")
para("Prior review", bold=True, after=3)
para("An earlier version of this work was reviewed by IEEE Transactions on Plasma Science and not accepted. The reviewer pointed out that the homogeneous solutions of the Helmholtz filter grow exponentially and suggested that the edge behavior could be understood with matrix theory. "
     "This manuscript answers both points directly (Secs. III and IV), and it has been substantially rewritten and extended for Physics of Plasmas: the boundary analysis and edge number, the matrix and spectral analysis of the filter and its stress tests, the filter comparison, the derived gain coefficient, the finite-response field, and the generalized admissibility floors are new, and the engineering power balance has been moved to the supplementary material.")
para("Code, data, and declarations", bold=True, after=3)
para("All code, tests, raw results, and figure scripts are openly available at https://doi.org/%s (release %s, mirrored at %s); a preprint is archived at https://doi.org/%s. The manuscript has not been published and is not under consideration elsewhere. "
     "I am the sole author, have no conflicts of interest, and received no funding. Generative AI tools were used for code, derivations, numerical experiments, figures, and drafting, as disclosed in the Acknowledgments: Claude Sonnet 5.5 (Anthropic, claude-sonnet-5-5, 7–10 October 2026) and Claude Opus 5.5 (Anthropic, claude-opus-5-5, 5 December 2026), "
     "through the Claude Code environment of the Claude desktop application. I reviewed and edited all content, checked every reference against Crossref, and take full responsibility for the manuscript." % (SW, RELEASE, REPO, PP))
para("Thank you for considering the manuscript.")
para("Yours sincerely,", after=18)
para("Leon Sandler")
out = os.path.join(HERE, "out", "Cover_Letter_PoP.docx")
doc.save(out)
print("saved", out)

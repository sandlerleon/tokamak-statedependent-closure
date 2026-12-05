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
RELEASE = os.environ.get("RELEASE_TAG", "v1.3.1")
SW = ZEN["software_" + RELEASE[1:]]["doi"]
PP = ZEN["publication_v7"]["doi"]
REPO = "https://github.com/sandlerleon/tokamak-statedependent-closure"
TITLE = "Admissibility and Nonlocal Regularization of Shear-Dependent Transport Closures in Tokamak Plasmas"
LM = P_["local_matrix"]
FR = {(r["a"], r["l"]): r for r in P_["filter"]["rows"]}
C1 = P_["perturb"][1]["C1"]
LR = R["linear_response"]
fil = {(r["filter"], r["N"], r["sc"]): r for r in P_["filters"]}
spread = max(abs(fil[(k, 400, s)]["dQ"] - fil[("helmholtz", 400, s)]["dQ"]) for k in ("helmholtz2", "gauss") for s in (0.3, 0.1, 0.05))
doc = H.new_document(size=10.5, line=1.1, margins=0.9)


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
para("", after=0)
para("5 December 2026")
para("The Editor\nPhysics of Plasmas", after=10)
para("Submission of a regular article: “%s”" % TITLE, bold=True, after=10)
para("Dear Editor,")
para("I submit the enclosed manuscript for consideration as a regular article in Physics of Plasmas. It asks when transport closures in which sheared E×B flow suppresses turbulent transport define admissible, stable, and resolution-independent problems, "
     "and separates physical bifurcations from boundary-induced and numerical instabilities. The work is theoretical and computational (a reduced one-dimensional model of a reactor-scale tokamak) and uses no experimental data. Its main results are:")
bullet("*Local closure.* The shearing rate contains T″, so the linearized heat equation is third order with two boundary conditions. Its local short-wavelength response is dissipative, the computed grid-scale instability is localized at the edge, and its onset is tracked by an edge-number diagnostic approaching unity (%.3f at 400 cells), which reproduces the N^{1/2} growth of the threshold." % LM["400"]["Pe_at_onset"])
bullet("*Nonlocal regularization.* Solving the Helmholtz filter as a boundary-value problem (a monotone M-matrix with unit inverse norm) avoids the exponential amplification associated with forward radial integration, measured at 10^{16} for the reference case and 10^{42} at a/ℓ = 100. "
       "The filter converges at second order up to a/ℓ = 500, and three filter shapes matched at half amplitude give gains within %.1f percentage points." % (100 * spread))
bullet("*Derived gain law and dynamics.* A weak-suppression expansion gives ΔQ = C_{1}s_{c}^{−2} + O(s_{c}^{−4}) with C_{1} = %.5f, against %.5f fitted; a finite-response adaptive field is stable for all response times, resolutions, and lengths tested." % (C1, LR["C_mean"]))
bullet("*Momentum-flux admissibility.* Closed-form critical viscosity floors for algebraic and exponential suppression of any order, confirmed by direct solutions.")
para("What is proved (filter properties, momentum-flux conditions) is distinguished from what rests on numerical evidence (the nonlinear heat problem), and the manuscript lists testable predictions with falsification criteria. "
     "An earlier version was reviewed by IEEE Transactions on Plasma Science and not accepted; the reviewer's two points, the exponentially growing homogeneous solutions of the filter and a matrix-theory view of the edge behavior, are answered in Secs. III and IV, and the manuscript has been substantially extended.")
para("Code, tests, and raw results are openly available at https://doi.org/%s (release %s; mirror %s); a preprint is at https://doi.org/%s. The manuscript is not under consideration elsewhere. I am the sole author, have no conflicts of interest, and received no funding. "
     "Generative AI use is disclosed in the Acknowledgments (Claude Sonnet 5.5, claude-sonnet-5-5, 7–10 October 2026; Claude Opus 5.5, claude-opus-5-5, 5 December 2026; Anthropic, via Claude Code); I reviewed all content, checked every reference against Crossref, and take full responsibility for the manuscript." % (SW, RELEASE, REPO, PP))
para("Thank you for considering the manuscript.")
para("Yours sincerely,", after=6)
para("Leon Sandler")
out = os.path.join(HERE, "out", "Cover_Letter_PoP.docx")
doc.save(out)
print("saved", out)

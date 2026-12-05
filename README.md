# Admissibility and nonlocal regularization of shear-dependent transport closures in tokamak plasmas

**Author:** Leon Sandler, Independent Researcher (ORCID [0009-0007-4584-808X](https://orcid.org/0009-0007-4584-808X))
**Target journal:** Physics of Plasmas (AIP Publishing), regular article (version 1.3.1; versions <= 1.2.1 targeted IEEE Transactions on Plasma Science)
**Article type:** theoretical and computational. All parameters are illustrative; no experimental data are used.

A one-dimensional radial energy equation with fusion heating, closed by a stiff critical-gradient diffusivity divided by a shear-suppression factor, is compared with the baseline at identical geometry, density, field, heating and boundary
conditions, so that only the closure differs. A toroidal-rotation equation with a shear-dependent viscosity `F(Lambda)` is coupled one way.

| Result (version 1.3.0) | Verified against |
|---|---|
| **Local closure:** third-order linearization with two boundary conditions; dissipative interior (D_eff >= 0.30 m^2/s); the grid-scale instability is an edge mode whose onset is at edge number `P_e = |dPhi/dT''| / (dr dPhi/dT') -> 1` (0.897, 0.959, 0.987, 0.999 for N = 50-400), giving `s_c^lin ~ N^(1/2)` | eigenvalues (bisection) vs P_e = 1 (bisection), N = 50-800 |
| **Helmholtz filter:** shooting from the axis amplifies errors by I0(a/l) (1e16 at a/l = 40, 1e42 at 100, measured); the matrix problem is a monotone M-matrix with `||M^-1||_inf = 1`, second-order convergent up to a/l = 500 | manufactured solution, Bessel Green function, Fourier-Bessel series, N = 50-3200 |
| Helmholtz, repeated-Helmholtz and Gaussian filters matched at half amplitude give the same gain to 0.3 percentage points | steady states N = 200, 400 |
| Gain law `dQ = C1/s_c^2 + O(s_c^-4)` with C1 = 0.00204 from the linearized steady problem (fit: 0.00206) | nonlinear steady states |
| Finite-response adaptive field `tau_A dA/dt = S - A + l^2 lap A`: stable, leading eigenvalue real, tau_A/tau_E = 1e-4 to 10 | coupled (T, A) spectrum, Radau integration |
| Rotation: `F(L) L = Theta`; critical floors `((m-1)/(m+1))^2` (algebraic) and `m e^{-(m+1)/m}/(1 + m e^{-(m+1)/m})` (exponential) | root finding, direct solutions, torque ramps (m = 2, 3) |
| Calibration (H89 = 1.01, H98 = 0.48, n/nG = 0.63, beta_N = 1.05, beam torque 30-40 N m), Sobol uncertainty, plant balance (supplement) | recognized scalings and limits |

**Version 1.3.1** (pre-submission review): the coefficient of u'' in the linearized local closure now includes the cylindrical term D2/r (`code/ellipticity.py`; min D_eff 0.298 m^2/s, still positive), the edge-number criterion is described as a diagnostic (not an exact matrix-monotonicity threshold), filters are matched at half *amplitude*, admissibility margins are stated on bounded ranges, a refinement study of the finite-response field (N = 100-400, l = 0.02-0.10 m, 32 cases, all stable) and a literature-based calibration paragraph are added, and the cover letter is shortened. 76 tests.

**Version 1.3.0** answers the IEEE TPS review (exponential homogeneous modes of the Helmholtz filter; matrix theory of the edge behavior) and adds the analyses above (`code/filter_matrix.py`, `code/revision_pop.py` -> `results_pop.json`, `code/figures_pop.py`, 17 new tests). The model code is unchanged for the default settings, so `results.json` is unchanged. Version 1.0.0 reported a spurious fold (first-order edge artifact) and is superseded.

## Layout

```
code/model.py          energy balance, closures (local and smoothed), steady and pseudo-time solvers
code/stability.py      Newton steady states, Jacobian (central differences), leading eigenvalue, continuation
code/arclength.py      pseudo-arclength continuation in 1/s_c
code/ellipticity.py    principal part of the linearized local closure
code/momentum.py       rotation equation (direct solve with torque continuation; backward-Euler marching)
code/coupled.py        one-way coupling of heat and rotation
code/theory.py         closed forms of the admissibility analysis
code/calibration.py    confinement scalings, beta_N, Greenwald fraction, beam torque, gyroradius
code/uncertainty.py    Sobol sampling and rank correlations
code/plant.py          screening-level plant power balance and relative cost proxy (post-processing; plant_post.py adds it to results.json)
code/reproduce.py      every number in the paper -> results.json (about 40 minutes)
code/filter_matrix.py  the adaptive-field filter as a matrix problem: monotonicity, Green function (I0, K0), shooting error
code/revision_pop.py   Physics of Plasmas experiments -> results_pop.json (about 5 minutes; blocks filter, local, filters, perturb, dynamic, dynamic2, floor)
code/figures_pop.py    Figs. 6-9 (filter, edge number, dynamic field, generalized floors)
code/tests.py          76 checks (about 5 minutes)
code/figures.py        all figures (PNG and EPS)
refs/build_refs.py     every journal reference harvested from Crossref by DOI (IEEE style, versions <= 1.2.1)
refs/build_refs_aip.py the same in AIP style (Physics of Plasmas, version 1.3.0)
manuscript/            builders of the manuscript, supplement and cover letter (docx; no PDFs are kept)
tools/                 Zenodo reservation/publication scripts (token from ZENODO_TOKEN, never stored)
```

## Reproducing

```bash
pip install -r requirements.txt
cd code
python reproduce.py      # writes ../results.json
python tests.py
python figures.py
cd ../manuscript && python build_manuscript.py && python build_manuscript.py && python build_supplement.py && python build_cover_letter.py
```

The Sobol sequences are scrambled with a fixed seed; everything else uses no random numbers.

## Notes on the numerics

* The shearing rate depends on the second derivative of the temperature. Finite-difference Jacobian steps must therefore be small (relative 1e-8, central differences); a relative step of 1e-6 gave a spurious instability.
* All edge and axis stencils are second order. A first-order half-cell edge stencil damps the grid-scale mode of the local closure and produces a spurious fold.
* The Newton residual cannot be reduced below about 1e-10 of the total heating at N >= 400 (round-off); the acceptance tolerance is 1e-8.
* The Bosch-Hale fit is valid to 100 keV; nothing above that temperature is interpreted.

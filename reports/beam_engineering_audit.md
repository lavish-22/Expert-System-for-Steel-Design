# Engineering Audit — Laterally Restrained Beam Engine

> **Database status update:** The production section database has since been verified against IS 808:2021, Table 1 – Medium Flange Beams; see [the comparison report](./ISMB_IS808_2021_comparison.md). This updates the section-property status only. The implementation findings below remain a historical audit of design-check limitations and are not a claim of full IS 800:2007 compliance.

**Scope:** Read-only audit of the current restrained ISMB beam branch. No source code, formulas, database rows, or tests were modified.

## Executive conclusion

The implementation reproduces the basic arithmetic for a simply supported prismatic beam under a full-span uniformly distributed load. It is **not a verified IS 800:2007 design engine**. The production section database is globally marked `UNVERIFIED`, so the engine correctly blocks a final production calculation. The shear-buckling branch is not implemented, the high-shear `Mfd` idealisation is explicitly unverified, classification uses simplified rolled-section geometry, and compression-flange restraint remains an engineering assumption rather than a verified structural detail.

## Evidence inspected

- [`calculations/beam_design.py`](../calculations/beam_design.py) — load, statics, classification, shear, bending, deflection, status and candidate scan.
- [`calculations/section_database.py`](../calculations/section_database.py) — schema, parsing, sorting and verification gate.
- [`data/ISMB_sections.csv`](../data/ISMB_sections.csv) — 14 production ISMB rows and provenance status.
- Supplied `IS 800:2007` PDF, including Clauses 3.7.2, 5.6.1, 8.2.1, 8.2.1.2, 8.2.1.3, 8.3, 8.4 and 9.2.
- Existing unit tests and controlled runtime calculations using in-memory verified test fixtures.

## 1. Load calculation

In [`check_section`](../calculations/beam_design.py:180), the engine implements:

```text
w_sw       = mass(kg/m) × 9.81 / 1000             [kN/m]
w_service  = w_dead + w_imposed + w_sw             [kN/m]
w_u        = 1.5 × w_service                      [kN/m]
```

The trace cites Clauses 5.3.2.1, 3.2.1, 5.6.1 and 3.5.1(a), Table 4. The conversion of mass to self-weight is dimensionally correct. The limitation is that only one gravity combination is implemented; there is no general combination engine for separate action factors, wind, seismic, point loads, partial UDLs or imposed-load cases. The calculation also trusts the database mass rather than independently deriving it from area and density.

**Worked example — ISMB 300 fixture:**

```text
w_sw       = 44.2 × 9.81 / 1000 = 0.4336 kN/m
w_service  = 0 + 25.000 + 0.4336 = 25.4336 kN/m
w_u        = 1.5 × 25.4336 = 38.1504 kN/m
```

**Finding:** arithmetic passes this narrow benchmark; load-combination coverage and production mass verification remain incomplete.

## 2. Structural analysis

The current branch uses the exact full-span UDL relations:

```text
R_A = R_B = w_u L / 2
M_u,max = w_u L² / 8
V_u,max = w_u L / 2
```

For `L = 5.000 m` and `w_u = 38.1504 kN/m`:

```text
R_A = R_B = 95.376 kN
M_u,max = 119.220 kN·m
V_u,max = 95.376 kN
```

**Finding:** correct for the declared supported UDL model. Point loads, partial loads, eccentric load introduction, bearing effects and other load patterns are outside the implementation.

## 3. Section classification

The engine cites IS 800:2007 Clause 3.7.2 and Table 2 and uses:

```text
epsilon = sqrt(250 / fy)
flange ratio = (b/2) / tf
web ratio = (h - 2tf) / tw
```

For ISMB 300, `fy = 250 MPa`, `b = 140 mm`, `tf = 13.1 mm`, `tw = 7.5 mm`:

```text
epsilon = 1.000
flange ratio = 140/(2×13.1) = 5.344
web depth used = 300 - 2×13.1 = 273.8 mm
web ratio = 273.8/7.5 = 36.507
```

The current engine reports `Plastic` using its configured limits. The arithmetic is internally consistent, but the database lacks rolled root-radius/clear-web geometry; therefore the classification is not fully verified for the actual rolled shape. Slender-section bending procedures under Clause 8.2.1.1 are not implemented.

## 4. Laterally supported bending strength

IS 800:2007 Clause 8.2.1.2 gives, when `V <= 0.6Vd`:

```text
Md = beta_b Zp fy / gamma_m0
beta_b = 1.0 for plastic/compact; Ze/Zp for semi-compact
Md <= 1.2 Ze fy / gamma_m0 for a simply supported beam
```

The implementation in [`calculations/beam_design.py`](../calculations/beam_design.py:217) uses the minimum of those two values. For the ISMB 300 fixture (`Zp=666.7 cm³`, `Ze=573.6 cm³`, `fy=250 MPa`, `gamma_m0=1.10`):

```text
Md,plastic = 666.7×250/1.10/1000 = 151.523 kN·m
Md,cap     = 1.2×573.6×250/1.10/1000 = 156.436 kN·m
Md         = 151.523 kN·m
Mu/Md      = 119.220/151.523 = 0.787
```

**Finding:** the low-shear formula and conversions match the intended Clause 8.2.1.2 structure. They are not validated for production because `Ze` and `Zp` are not globally verified. Holes, shear lag, axial interaction, bearing/local load effects and other actions are not checked.

## 5. Shear strength

The engine cites Clause 8.4 and Clause 8.4.1.1 and uses:

```text
Av = h tw
Vd = Av fyw / (sqrt(3) gamma_m0)
```

For ISMB 300:

```text
Av = 300×7.5 = 2250 mm²
Vd = 2250×250/(sqrt(3)×1.10)/1000 = 295.236 kN
Vu/Vd = 95.376/295.236 = 0.323
```

**Finding:** web-yielding arithmetic is internally correct for the assumed area and equal web/flange grade. For webs with `d/tw > 67 epsilon`, the code records an unverified shear-buckling warning but still retains the yielding formula. Clause 8.4.2 is therefore not implemented and such a result cannot be verified.

## 6. High-shear reduction

Clauses 8.2.1.3 and 9.2.1–9.2.2 require no reduction up to `0.6Vd`; above it, the plastic/compact expression is:

```text
p = (2V/Vd - 1)²
Mdv = Mfd - p(Mfd - 1.2 Ze fy/gamma_m0)
```

The current engine follows this branch but computes `Mfd` with a flange-only idealisation and marks that item unverified. It must not be treated as a validated Clause 9.2 result.

**Worked high-shear example — ISMB 100 fixture:**

```text
w_sw = 11.5×9.81/1000 = 0.1128 kN/m
w_u = 1.5×25.1128 = 37.6692 kN/m
Vu = 37.6692×5/2 = 94.173 kN
Av = 100×4.0 = 400 mm²
Vd = 400×250/(sqrt(3)×1.10)/1000 = 52.486 kN
0.6Vd = 31.492 kN
```

Here `Vu > Vd`, so shear fails. The current runtime reports `Mdv=29.187 kN·m`, bending utilization `4.033`, and failures for shear, bending and deflection. The branch is reached, but its `Mfd` is not independently verified. The engine should also guard evaluation beyond `Vu > Vd` and report shear failure as governing rather than relying on a provisional `Mdv`.

## 7. Lateral restraint

The restrained branch cites Clause 8.2.1 and does not calculate LTB. It records `ASSUMPTION — NOT A VERIFIED LTB CHECK` and `compression-flange restraint not independently verified`. This correctly avoids showing an LTB `PASS`.

The user declaration is not proof that the compression flange has adequate lateral displacement and torsional restraint. Clause 8.3 and Table 15 show that restraint conditions affect lateral-torsional behaviour and effective length. The current branch does not verify floor/deck/bracing stiffness, connection torsional restraint or restraint force capacity.

## 8. Deflection

The engine cites Clause 5.6.1 and uses unfactored service load:

```text
delta = 5 w_service L⁴ / (384 E Ixx)
limit = L / selected divisor
```

For the ISMB 300 fixture, `Ixx=8603.6 cm⁴`, `E=200,000 MPa`, `L=5000 mm`, and `w_service=25.4336 N/mm`:

```text
delta = 12.029 mm
limit = 5000/300 = 16.667 mm
delta/limit = 0.722
```

**Finding:** the elastic UDL calculation, use of unfactored load and cm⁴-to-mm⁴ conversion are consistent. The engine does not include shear deflection, partial/point loads, vibration, creep, settlement or project-specific selection of the Clause 5.6.1 limit. The chosen divisor is an assumption.

## 9. Candidate scan and governing failure

[`select_lightest_section`](../calculations/beam_design.py:292) evaluates the mass-sorted rows and returns the first eligible check. With all rows changed only in memory to verified fixtures, the benchmark selects **ISMB 300**. Its calculated checks are:

```text
Mu = 119.220 kN·m <= Md = 151.523 kN·m
Vu = 95.376 kN <= Vd = 295.236 kN
delta = 12.029 mm <= 16.667 mm
```

That result is still provisional because restraint is an assumption. With the actual production CSV, all rows are globally `UNVERIFIED`, so the verified-property gate prevents final selection. This is appropriate safety behaviour.

The scan records failed and unverified reasons, but the headline `PROVISIONAL` status is evaluated before `FAIL`. A failed verified check accompanied by any unverified item can therefore be labelled overall `PROVISIONAL`; the detailed failure list must be treated as authoritative until the status policy is clarified.

## 10. Units and section properties

| Quantity | Stored/input unit | Engine use |
|---|---:|---|
| h, b, tf, tw | mm | geometry and `Av` |
| Mass | kg/m | `mass×9.81/1000` kN/m |
| Ixx | cm⁴ | `×10,000` to mm⁴ |
| Ze, Zp | cm³ | MPa×cm³ divided by 1000 gives kN·m |
| Av | mm² | shear resistance |
| load | kN/m | numerically N/mm in deflection |

Unit consistency does not verify the underlying section properties. Production provenance remains unresolved.

## 11. Status logic audit

The implementation makes strict `PASS` impossible if any unverified item remains, which is positive. However, it intentionally excludes the restraint assumption from `blocking_unverified`, allowing `calculation_passed=True` while `overall_status=PROVISIONAL`. This is acceptable only if the UI and reports always say “provisional candidate” and never call it a final design. The `PROVISIONAL`-before-`FAIL` ordering can also obscure a simultaneous failed check.

## 12. Test evidence

The command `.venv\\Scripts\\python.exe -m unittest discover -s tests -v` completed with **22 tests passed, 0 failed**. `pytest` is not installed in the environment. Automated tests verify software behaviour only; they do not establish engineering-code compliance.

## 13. Findings and recommended corrections

### Blocking limitations

- Production properties remain globally `UNVERIFIED`.
- Exact rolled-section geometry for classification is incomplete.
- Clause 8.4.2 shear buckling is not implemented.
- Clause 9.2.2 `Mfd` is an unverified flange-only idealisation.
- Compression-flange lateral/torsional restraint is not independently verified.
- The Clause 5.6.1 deflection divisor is user-selected rather than project-justified.

### Recommended corrections — not applied

1. Add per-property verification for every active resistance property and retain the current safety gate.
2. Add verified root-radius/clear-web geometry or explicitly block final classification.
3. Implement Clause 8.4.2 or fail closed whenever web shear buckling governs.
4. Independently verify `Mfd` and guard the high-shear calculation when `Vu > Vd`.
5. Keep `FAIL` visible when a verified check fails, even if another item is unverified.
6. Prevent provisional candidates from being described as passing selections.
7. Tie the deflection criterion to the applicable project/use condition under Clause 5.6.1.
8. Add independent hand-calculation benchmarks for low shear, high shear, web shear buckling, classification boundaries and deflection-governing cases.

## Final statement

The current engine is a coherent preliminary implementation for a narrow simply supported UDL case, but it is not a fully verified laterally restrained IS 800:2007 design engine. No source code or formula changes were made during this audit.


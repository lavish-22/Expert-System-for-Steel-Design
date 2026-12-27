# Prioritized Engineering Remediation Plan

> **Database status update:** The accepted IS 808:2021 Table 1 verification now covers the stored ISMB 100–600 properties with 0 comparison mismatches; see [the comparison report](./ISMB_IS808_2021_comparison.md). The planning statements below reflect the earlier database status. This update does not validate design formulas or claim full IS 800:2007 compliance.

**Project:** Steel Design Pro — laterally restrained ISMB beam design  
**Status:** Planning only. No source code, database, UI, or existing tests were modified.  
**References:** supplied IS 800:2007 PDF, supplied SP 6(1) PDF, current implementation, and database audit.

## 1. Principles

1. Production design remains blocked until every property used by an applicable calculation is independently verified.
2. No missing value will be estimated, interpolated, or silently derived and labelled source-verified.
3. A user restraint declaration is an assumption, not independent structural verification.
4. Engineering failure and missing verification must be shown separately.
5. A final PASS is permitted only when every applicable check is verified and satisfied.
6. Future LTB fields Iy, It and Iw remain preserved in the backend but are not part of the current restrained-beam workflow.

## 2. Active calculation dependencies and data status

The active restrained branch in [calculations/beam_design.py](../calculations/beam_design.py) uses:

| Property/input | Current use | Current status |
|---|---|---|
| h, b, tf, tw | Classification, web shear area and high-shear approximation | Transcribed from SP 6(1) Table I in the prior database audit; exact classification geometry still needs root-radius treatment |
| Mass | Trial-section self-weight | Directly tabulated in SP 6(1); production rows remain globally UNVERIFIED |
| Area | Display and future checks | Directly tabulated; not currently used in resistance formulas |
| Ixx | Deflection | Cross-checked against SP 6(1); production rows remain globally UNVERIFIED |
| Ze | Elastic bending cap and high-shear expression | Complete 14-row reconciliation remains pending |
| Zp | Plastic bending resistance | Required by Clause 8.2.1.2; not source-verified in the current audit |
| fy | Material yield strength | User input; requires an explicit material-grade assumption |
| fyw | Web shear resistance | Current code uses fy; valid only when web and flange grades are the same |
| Root radius/clear web depth | Exact rolled-section classification | Not represented in the active schema |
| Shear-buckling data | Clause 8.4.2 | Not implemented |
| Mfd | Clause 9.2.2 | Current flange-only approximation is unverified |
| Deflection criterion | Clause 5.6.1 | User-selected divisor; project/use justification is missing |

Explicitly unresolved active design items are Zp for all 14 sections, complete Ze reconciliation, exact rolled-section classification geometry, Clause 8.4.2 resistance, verified Mfd, independent restraint verification, and a project-specific deflection criterion.

Iy, It and Iw remain future-only LTB data. They should remain in backend metadata but should not block the current restrained branch unless activated.

## 3. Priority 0 — Preserve the production safety gate

### Applicable clauses

IS 800:2007 Clauses 5.4.1, 8.2.1, 8.4, 9.2 and 5.6.1, as applicable to each check. Source-status controls are project safeguards.

### Current implementation

[_require_verified_section_properties](../calculations/beam_design.py:142) blocks calculation when the row-level global status is not VERIFIED or the source is absent. Production CSV rows remain globally UNVERIFIED.

### Problem

The global gate is safe but coarse. It does not prove that each active property—Ze, Zp, geometry, Ixx and mass—has its own verified status and source.

### Required correction

Retain the production block. Add an active-property verification matrix containing value, unit, authoritative source, exact PDF page/table/row, status (VERIFIED, CALCULATED, UNVERIFIED or MISSING), and derivation notes. Do not promote Zp or Ze until reconciliation is complete.

### Tests required

- Production CSV blocks design while any active required property is UNVERIFIED or MISSING.
- Missing Zp is rejected.
- A value with non-verified metadata is rejected.
- Every verified active property requires page/table provenance.
- Missing future-only It/Iw does not block the restrained branch when they are not used.

## 4. Priority 1 — Complete database verification

### Applicable clauses

IS 808:1989/SP 6(1) provide section properties; IS 800:2007 consumes them in Clauses 3.7.2, 8.2.1, 8.4 and 9.2.

### Current implementation

[section_database.py](../calculations/section_database.py) validates headers, positivity, duplicates and metadata. The database audit records direct SP 6(1) checks for h, b, tf, tw, mass, area, Ixx and Iy, while retaining global UNVERIFIED status.

### Problem

The active engine still depends on unresolved Ze and Zp. Zp is not directly present in the inspected SP 6(1) Table I audit, and complete Ze reconciliation is pending. The classification geometry lacks an exact rolled profile definition.

### Required correction

For every ISMB 100–600 row:

1. Reconcile h, b, tf, tw, mass, area, Ixx and Ze against the exact SP 6(1)/IS 808 row with PDF page/table provenance.
2. Obtain an authoritative source for Zp or mark it MISSING; never derive and call it source-verified.
3. Confirm major-axis conventions for Ixx, Ze and Zp.
4. Confirm the authoritative source for root radius or exact clear-web depth.
5. Preserve Iy, It and Iw backend metadata as future-only fields.
6. Change global status only after all active properties are resolved.

### Tests required

All 14 designations must load once; active values must be positive and unit-consistent; all verified values need page/table provenance; wrong axis or unit fixtures must fail; one unresolved row must keep production design blocked.

## 5. Priority 2 — High-shear interaction and Mfd

### Applicable clauses

IS 800:2007 Clauses 8.2.1.3, 9.2.1 and 9.2.2. Clause 9.2.2 defines Mfd as the plastic design strength of the cross-sectional area excluding the shear area. Vd must be governed by web yielding or web buckling, as applicable.

### Current implementation

The branch in [check_section](../calculations/beam_design.py:220) uses:

Mdv = Mfd - p(Mfd - 1.2 Ze fy/gamma_m0), where p = (2Vu/Vd - 1)^2.

It estimates Mfd with a flange-only expression based on b, tf and h, and records that the approximation is unverified.

### Problem

The approximation is not independently verified as the Clause 9.2.2 Mfd. It may omit or misrepresent the permitted shear area and actual plastic resistance distribution. The branch also evaluates Mdv when Vu exceeds Vd, although shear has already failed.

### Required inputs

Verified major-axis plastic resistance, exact geometry or authoritative Mfd, web shear area, governing yielding/buckling Vd, flange/web yield strengths, Ze, gamma_m0, and an explicit Vu greater than Vd policy.

### Proposed correction

Resolve the exact Clause 9.2.2 interpretation from the supplied standard and an authoritative worked example before coding. Then either use directly tabulated Mfd, or calculate the strength of the cross-sectional area excluding shear area from exact verified geometry under a documented method. Use governing Vd from Clause 8.4.1 or 8.4.2. If Vu exceeds Vd, report verified shear failure and do not present Mdv as a passing result.

### Tests required

Test low shear, intermediate high shear, Vu greater than Vd, plastic/compact and semi-compact branches, missing Mfd verification, and regression of the existing low-shear result.

## 6. Priority 3 — Section classification

### Applicable clauses

IS 800:2007 Clause 3.7.2 and Table 2, using the actual rolled-section width/thickness definitions.

### Current implementation

[classify_section](../calculations/beam_design.py:91) uses flange ratio (b/2)/tf and web depth h minus 2tf, divided by tw.

### Problem

The simplified web depth does not account for rolled root radius or exact clear-web definition if required by Table 2. The active schema lacks this geometry, so the classification cannot be claimed exact for every ISMB row.

### Required inputs

Exact h, b, tf, tw, root radius or exact clear-web depth, clear flange outstand definition, fy and epsilon, plus a documented rolled-I convention.

### Proposed correction

Confirm the exact definitions from IS 800 and the authoritative section source. Add only the needed geometry. If unavailable, retain the simplified check as NOT VERIFIED and block final design rather than treating it as exact.

### Tests required

Boundary cases for every classification class, root-radius included/omitted fixtures, fy 250/345/410 cases, slender-section blocking, and trace verification of the dimensions used.

## 7. Priority 4 — Shear buckling, Clause 8.4.2

### Applicable clauses

IS 800:2007 Clause 8.4.2, Clause 8.2.1.1 for webs susceptible to shear buckling before yielding, and Clause 9.2 for use of the governing yielding or buckling Vd.

### Current implementation

The code flags web_shear_buckling_required when web ratio exceeds 67 epsilon, but continues to use the yielding-style capacity and only appends an unverified warning.

### Problem

This is not a completed Clause 8.4.2 branch. A warning does not replace the governing buckling resistance.

### Required inputs

Exact clear web depth and thickness, web yield strength, panel/support dimensions, transverse stiffener spacing and condition, end restraint assumptions, and any coefficient or tension-field/stiffener data required by the selected Clause 8.4.2 method.

### Proposed correction

Determine applicability for all supported ISMB sections using the exact definitions. For applicable cases, implement one verified Clause 8.4.2 method with explicit inputs. Otherwise fail closed as NOT VERIFIED and prevent final selection. Do not retain yielding Vd as governing when buckling applies.

### Tests required

Test below-threshold web yielding, above-threshold missing-input rejection, a complete independently benchmarked buckling fixture, missing stiffener data, and consistency between Clause 8.4.2 Vd and Clause 9.2.

## 8. Priority 5 — Result status logic

### Current implementation

The current logic makes overall status PROVISIONAL whenever any unverified item exists, before checking failed. It excludes the restraint assumption from blocking_unverified, allowing calculation_passed to be true while overall status is PROVISIONAL.

### Problem

A failed applicable check can be hidden by a PROVISIONAL headline. Candidate selection can return a provisional restrained candidate because the restraint assumption is excluded from the blocking set.

### Proposed correction

Use explicit check states:

- PASS: verified and satisfied.
- FAIL: verified and not satisfied.
- NOT VERIFIED: required formula, property, input or assumption unresolved.
- NOT APPLICABLE: only when demonstrably outside the selected branch.
- PROVISIONAL: optional overall label for no verified failure but unresolved required items.

Recommended overall precedence:

1. Any applicable verified failure → overall FAIL, with unresolved items additionally listed.
2. No verified failure but unresolved required data → NOT VERIFIED or PROVISIONAL, preferably NOT VERIFIED for engineering output.
3. All applicable checks verified and satisfied → PASS.
4. Never show PASS while required data or checks are unresolved.

Only an overall PASS may be returned as a final selected section. A study-only candidate must be labelled PROVISIONAL CANDIDATE.

### Tests required

Verified shear failure → FAIL; verified deflection failure plus missing property → FAIL with qualification; missing Zp → NOT VERIFIED; restraint declaration only → NOT VERIFIED/PROVISIONAL; complete verified passing case → PASS; candidate scan excludes non-PASS final candidates.

## 9. Priority 6 — Compression-flange restraint assumption

### Applicable clauses

IS 800:2007 Clauses 8.2.1 and 8.3, including restraint conditions and effective-length concepts.

### Current implementation

The UI requires Yes/No. Yes runs the restrained branch and records ASSUMPTION; No stops the current scope. No LTB PASS is shown.

### Problem

A declaration is not evidence that the flange has adequate lateral displacement and torsional restraint. The engine cannot verify deck/bracing stiffness, connection restraint, restraint force path or support torsional restraint.

### Required evidence

For future independent verification: restraint locations, flange restraint detail, torsional support detail, connection/deck/bracing stiffness and strength, load-transfer path, and external engineering sign-off.

### Proposed correction

Keep the mandatory declaration and include this report text:

> The compression flange is assumed to be adequately restrained against lateral displacement and twist throughout the beam span. This declaration is not an independent structural verification.

Yes must run only the restrained branch and remain provisional/not verified unless independent evidence is supplied. No must stop final selection and state that LTB design is outside current scope. Never show LTB PASS.

### Tests required

Missing declaration blocks; No stops selection; Yes cannot produce final PASS solely from declaration; report contains declaration and assumption; no path emits LTB PASS.

## 10. Implementation sequence

### Phase A — Data and gates

Complete the 14-row Ze reconciliation, obtain or mark Zp missing, confirm classification geometry, add per-property verification metadata, and keep design blocked.

**Exit criterion:** auditable property matrix exists and unresolved active properties remain blocked.

### Phase B — Classification and shear applicability

Confirm rolled geometry definitions, determine Clause 8.4.2 applicability, define stiffener/panel inputs, and fail closed where buckling cannot be verified.

**Exit criterion:** no section uses yielding-only Vd when Clause 8.4.2 governs.

### Phase C — High shear

Resolve Mfd interpretation, replace the flange-only approximation only after independent verification, guard Vu greater than Vd, and add hand-calculation benchmarks.

**Exit criterion:** high-shear results are verified or explicitly NOT VERIFIED.

### Phase D — Status and selection

Implement status precedence, separate final selection from provisional study candidates, and preserve restraint warnings.

**Exit criterion:** only fully verified and satisfied candidates report PASS.

### Phase E — Independent validation

Validate every completed branch against independent hand calculations and relevant worked examples before changing production database status or claiming code compliance.

## Final recommendation

Do not enable production design selection yet. The next engineering action should be source reconciliation for Ze and Zp, followed by exact classification geometry and Clause 8.4.2 applicability. High-shear Mfd and status changes should follow only after their definitions are independently verified.

# Final Design Verification and Status

## Verification boundary

Production ISMB 100–600 section properties remain verified against IS 808:2021, Table 1 – Medium Flange Beams. The preserved comparison contains 168 property comparisons with 0 mismatches. This is section-property verification only; it does not certify the design engine or establish full IS 800:2007 compliance.

## Status rules

- `PASS`: every applicable implemented design check is evaluated, verified, and satisfied.
- `FAIL`: at least one evaluated design check fails. A known failure takes precedence over unrelated unresolved items.
- `PASS – SUBJECT TO DECLARED RESTRAINT ASSUMPTION`: all supported calculations pass; the result remains conditional on the user's restraint declaration.
- `NOT VERIFIED`: a required calculation cannot be completed from verified data or supported provisions.

The restraint declaration is mandatory. `Yes` permits the laterally restrained calculation branch but remains a user-declared assumption and yields `PASS – SUBJECT TO DECLARED RESTRAINT ASSUMPTION` when it is the only condition. `No` stops design selection. No LTB design is claimed by the restrained workflow.

## Audited checks

| Check | Current behavior | Status boundary |
|---|---|---|
| Section database | Production rows load from the verified ISMB CSV, row by row | IS 808:2021 property status is separate from design status |
| Inputs and support | Rejects non-finite/invalid loads, span, grade, deflection divisor, unsupported support type, and missing restraint declaration | Only simply supported beams with the current UDL input model are supported |
| Load assembly and actions | Adds database self-weight, external dead load and imposed load; applies the current stated load factor and simply supported UDL reactions/moment | These equations were not changed in this status correction |
| Classification | Uses IS 800:2007 Table 2 limits and the clear flange outstand `(b - tw)/2`; least-favourable flange/web class governs | Web depth uses nominal `h - 2tf`; exact rolled root radii are not stored |
| Shear | Uses the hot-rolled major-axis shear area `Av = h tw`; checks shear utilization and the `0.6Vd` threshold | `V >= Vd` fails; when the web shear-buckling threshold applies, Clause 8.4.2 remains unsupported and is `NOT VERIFIED` |
| Normal bending | Uses the existing Clause 8.2.1.2 expression and verified `Ze`/`Zp` | Unchanged formula; status requires the relevant shear branch to be resolved |
| High-shear, plastic/compact | Production rows do not publish a numeric Mdv because verified Mfd for the area excluding shear area is unavailable; the calculation path accepts Zfd only when its value, verification status and source are all present | Production Clause 9.2.2(a) remains `NOT VERIFIED`; no nominal-geometry estimate is treated as verified |
| High-shear, semi-compact | Retains the Clause 9.2.2(b) `Ze fy/gamma_m0` branch | Reported as a check result and compared with demand |
| Deflection | Uses service load and the selected span divisor | Fails when calculated deflection exceeds the selected limit |
| Candidate scan | Evaluates each section independently and retains a per-section status/reason when its data gate fails | One invalid candidate no longer aborts or masks the remaining scan |
| PDF/Markdown | Reports selected-section status, section source, unresolved checks, and design-compliance boundary | Mirrors the same overall status as the selected calculation |

## Known unresolved items

- Compression-flange adequacy is user-declared, not independently verified; therefore a passing restrained calculation is provisional.
- LTB design is not implemented as a verified feature. Unrestrained beams cannot receive a final recommendation.
- Compact/plastic high-shear interaction remains unresolved until Mfd can be determined from verified section geometry or another accepted source.
- Clause 8.4.2 web shear-buckling resistance remains unsupported where its applicability criterion is reached.
- Exact rolled root-radius geometry and checks outside the current simply supported UDL scope (including support bearing, point loads, connections and broader member stability) are not covered.

These limitations are not removed by the verified IS 808 section database. No claim of complete IS 800:2007 compliance or certification is made.

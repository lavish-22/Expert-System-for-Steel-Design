# ISMB LTB Property Verification Report (Backend/Future Scope)

## Scope

This report records the investigation of the missing `Iy`, `It` and `Iw`
properties for the 14 supported hot-rolled ISMB sections. No LTB calculation
was enabled or made more permissive by this change.

## Source inspection

- Supplied source: `D:\New folder\is.sp.6.1.1964.pdf`
- The PDF is readable and contains 212 pages.
- The relevant source is **SP 6(1), Table I — Rolled Steel Beams, Dimensions
  and Properties** (the table spans PDF pages 15–16 in the supplied file).
- The workspace did not contain a separate IS 808:1989 or SP 6(1) reference
  document. The supplied SP 6(1) PDF was therefore the source used for this
  revision.

## Values retrieved

`Iy (cm4)` is the table's weak-axis second moment of inertia (`Iyy`). The
following values were transcribed without interpolation or geometric
estimation:

| Section | Iy (cm4) | Status |
|---|---:|---|
| ISMB 100 | 40.8 | verified_against_SP6(1) |
| ISMB 125 | 43.7 | verified_against_SP6(1) |
| ISMB 150 | 52.6 | verified_against_SP6(1) |
| ISMB 175 | 85.0 | verified_against_SP6(1) |
| ISMB 200 | 150.0 | verified_against_SP6(1) |
| ISMB 225 | 218.3 | verified_against_SP6(1) |
| ISMB 250 | 334.5 | verified_against_SP6(1) |
| ISMB 300 | 453.9 | verified_against_SP6(1) |
| ISMB 350 | 537.7 | verified_against_SP6(1) |
| ISMB 400 | 622.1 | verified_against_SP6(1) |
| ISMB 450 | 834.0 | verified_against_SP6(1) |
| ISMB 500 | 1369.8 | verified_against_SP6(1) |
| ISMB 550 | 1833.8 | verified_against_SP6(1) |
| ISMB 600 | 2651.0 | verified_against_SP6(1) |

## Missing properties

- `It (cm4)`: unavailable for **all 14 sections**. It was not tabulated in
  the relevant SP 6(1) Table I extract, and no other authoritative source was
  available in the workspace or supplied with this task.
- `Iw (cm6)`: unavailable for **all 14 sections** for the same reason.

The CSV stores both missing values as blank and records
`missing_unverified` plus the reason in the per-property source columns. No
values were estimated from dimensions, interpolated, or copied from an
unverified web/database source.

The current section-by-section restrained-beam database audit is recorded in
[ISMB_section_database_audit.md](./ISMB_section_database_audit.md). The main
Beam Design UI intentionally does not display the LTB-only fields.

## LTB safety status

Each row is aggregate `partial_verified`: `Iy` is source-transcribed, while
`It` and `Iw` are missing. The beam design engine requires all three
properties to be present and verified before entering its LTB calculation.
Consequently, a laterally unrestrained beam remains `NOT VERIFIED` and cannot
produce a final PASS or select a section based on incomplete LTB data.

## Validation and tests

- CSV schema now requires value, source and verification status columns for
  each LTB property.
- Loader checks numeric positivity, missing values, duplicate designations,
  and consistency between a value and its verification status.
- Automated tests: **17 passed, 0 failed**.

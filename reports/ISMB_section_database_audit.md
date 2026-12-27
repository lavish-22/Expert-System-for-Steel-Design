# ISMB Section Database Audit

> **Status update:** This earlier SP 6(1) audit is a historical snapshot and is superseded for the production ISMB 100–600 section database by [the IS 808:2021 Table 1 comparison](./ISMB_IS808_2021_comparison.md). The accepted comparison records 168 property comparisons with 0 current mismatches. Production CSV rows are `VERIFIED` for stored section properties against **IS 808:2021, Table 1 – Medium Flange Beams**. This does not verify the beam-design implementation or establish full IS 800:2007 compliance. The historical notes and values below are retained as-is for traceability, not as current production status.

## Source and scope

- Source inspected: `D:\New folder\is.sp.6.1.1964.pdf`
- File status: readable; 212 pages; 11,018,258 bytes.
- Reference: **SP 6(1), Table I, Rolled Steel Beams - Dimensions and Properties**.
- Relevant extracted table pages: PDF pages 15-17. The table contains dimensions,
  mass, area, major/minor-axis moments of inertia and elastic section moduli.
- This audit does not use estimated, interpolated or geometry-derived values.

## Active restrained-beam properties

The active calculation engine reads `h`, `tw`, mass, `Ixx`, `Ze` and `Zp`; it
also uses `b` and `tf` for classification and the high-shear branch. `Area` is
retained as a verified database property for inspection and future checks.

| Property | Database status | Source/status note |
|---|---|---|
| h, b, tf, tw | VERIFIED | Directly tabulated in SP 6(1) Table I, PDF pp. 15-17 |
| Mass | VERIFIED | Directly tabulated in SP 6(1) Table I, PDF pp. 15-17 |
| Area | VERIFIED | Directly tabulated in SP 6(1) Table I, PDF pp. 15-17 |
| Ixx | VERIFIED after correction | Directly tabulated; ISMB 500 corrected from 48727.6 to 45218.3 cm4 |
| Iy | VERIFIED | Directly tabulated as the minor-axis/Iyy moment in SP 6(1) Table I |
| Ze | UNVERIFIED | Present in the project database, but the complete 14-row reconciliation to the source table has not been independently validated in the application |
| Zp | MISSING | Not directly tabulated in the inspected SP 6(1) Table I extract; no source-verified value is promoted |

Because `Ze`/`Zp` are required by the active bending-capacity calculation and
the complete property set is not independently verified, the production engine
continues to block calculations for `UNVERIFIED` records.

## Section-level cross-check record

For each of the following sections, `h`, `b`, `tf`, `tw`, mass, area, Ixx and
Iy were checked against the corresponding SP 6(1) Table I row. Units are mm,
kg/m, cm2 and cm4 respectively.

| Section | h | b | tf | tw | Mass | Area | Ixx | Iy | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| ISMB 100 | 100 | 75 | 7.2 | 4.0 | 11.5 | 14.60 | 257.5 | 40.8 | VERIFIED |
| ISMB 125 | 125 | 75 | 7.6 | 4.4 | 13.0 | 16.60 | 449.0 | 43.7 | VERIFIED |
| ISMB 150 | 150 | 80 | 7.6 | 4.8 | 14.9 | 19.00 | 726.4 | 52.6 | VERIFIED |
| ISMB 175 | 175 | 90 | 8.6 | 5.5 | 19.3 | 24.62 | 1272.0 | 85.0 | VERIFIED |
| ISMB 200 | 200 | 100 | 10.8 | 5.7 | 25.4 | 32.33 | 2235.4 | 150.0 | VERIFIED |
| ISMB 225 | 225 | 110 | 11.8 | 6.5 | 31.2 | 39.72 | 3441.8 | 218.3 | VERIFIED |
| ISMB 250 | 250 | 125 | 12.5 | 6.9 | 37.3 | 47.55 | 5131.6 | 334.5 | VERIFIED |
| ISMB 300 | 300 | 140 | 13.1 | 7.5 | 44.2 | 56.26 | 8603.6 | 453.9 | VERIFIED |
| ISMB 350 | 350 | 140 | 14.2 | 8.1 | 52.4 | 66.71 | 13630.3 | 537.7 | VERIFIED |
| ISMB 400 | 400 | 140 | 16.0 | 8.9 | 61.6 | 78.46 | 20458.4 | 622.1 | VERIFIED |
| ISMB 450 | 450 | 150 | 17.4 | 9.4 | 72.4 | 92.27 | 30390.8 | 834.0 | VERIFIED |
| ISMB 500 | 500 | 180 | 17.2 | 10.2 | 86.9 | 110.74 | 45218.3 | 1369.8 | VERIFIED |
| ISMB 550 | 550 | 190 | 19.3 | 11.2 | 103.7 | 132.10 | 64893.6 | 1833.8 | VERIFIED |
| ISMB 600 | 600 | 210 | 20.8 | 12.0 | 122.6 | 156.21 | 91813.0 | 2651.0 | VERIFIED |

## Preserved future-only data

`It`, `Iw`, their source/status fields, aggregate LTB metadata and the
fail-closed LTB calculation scaffolding remain in the backend. They are not
shown in the restrained-beam table or inspection panel. Both `It` and `Iw` are
recorded as `MISSING` because they were not directly available in the inspected
SP 6(1) Table I extract.

## Limitations

- `Zp` is not source-verified and remains a blocking property for the active
  bending calculation.
- The complete `Ze` reconciliation requires a separate row-by-row source audit.
- This is not a declaration of full IS 800:2007 compliance or certification.

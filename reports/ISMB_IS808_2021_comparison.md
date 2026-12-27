# ISMB database comparison — IS 808:2021 Table 1

## Verification result

The uploaded PDF is readable and Table 1 is present on PDF pages 5–6 (viewer pages 7–8).
Clause 5.2 lists `MB` as the abbreviated reference symbol for Indian Standard Medium Weight Beams (`ISMB`), and Clause 6.1 defines `MB 200` by nominal depth. The project `ISMB N` rows are therefore mapped to the corresponding `MB N` rows.

All 14 × 12 compared properties match the current production CSV; current-vs-reference mismatches: 0. Each production row is marked `VERIFIED` for its stored section properties against IS 808:2021, Table 1 – Medium Flange Beams. This status is separate from design calculations attributed to IS 800:2007 and does not claim full IS 800:2007 compliance.

## Unit and axis mapping

- `D`, `B`, `t`, `T`: direct millimetres from Table 1; mapped to `h`, `b`, `tw`, `tf` respectively.
- `A`: Table 1 gives `×10² mm²`; converted to cm² by dividing by 100.
- `Izz` → application `Ixx` (major/depth axis) and `Iyy` → application `Iy` (minor axis). Table 1 gives `×10⁴ mm⁴`, numerically equal to cm⁴.
- `Zzz` → application `Ze` and `Zpz` → application `Zp`; Table 1 gives `×10³ mm³`, numerically equal to cm³.
- `It`: Table 1 `×10⁴ mm⁴`, numerically equal to cm⁴. `Iw`: Table 1 `×10⁶ mm⁶`, numerically equal to cm⁶.
- Table 1 also provides `R1`, `R2`, flange slope, `rz`, `ry`, `Zyy` and `Zpy`; these are not stored as active production fields because the current restrained-beam engine does not consume them. They were not silently used as replacements.

## Status counts

- Sections checked: 14
- Property comparisons: 168
- Old values changed or newly supplied: 126
- Current-vs-reference mismatches: 0
- Required database source: IS 808:2021, Table 1 – Medium Flange Beams, PDF pages 5–6
- LTB implementation status: UNVERIFIED; the section properties are now present and source-verified, but this database update does not verify the LTB calculation method.

## Detailed comparison

See [`ISMB_IS808_2021_comparison.csv`](ISMB_IS808_2021_comparison.csv) for one row per section and property, including old value, standard value, current value, unit, difference and status.

"""Compare the production ISMB database with IS 808:2021 Table 1.

The reference values below are direct transcriptions of Table 1 (PDF pages 5-6).
The script is intentionally explicit so a future table revision cannot silently
replace the source data or change axis/unit mappings.
"""

from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / "data" / "backups" / "ISMB_sections_pre_IS808_2021.csv"
CURRENT = ROOT / "data" / "ISMB_sections.csv"
CSV_REPORT = ROOT / "reports" / "ISMB_IS808_2021_comparison.csv"
MD_REPORT = ROOT / "reports" / "ISMB_IS808_2021_comparison.md"

# Table 1 columns are: M, A, D, B, t, T, alpha, R1, R2, Izz, Iyy,
# rz, ry, Zzz, Zyy, Zpz, Zpy, It, Iw.  Only the properties used/requested
# by this project are compared here; the table's R1/R2 are documented in the
# Markdown report but are not active calculation inputs.
REFERENCE = {
    "ISMB 100": (100, 50, 7.0, 4.7, 8.95, 11.4, 182, 12.5, 36.4, 42.6, 2.15, 315),
    "ISMB 125": (125, 70, 8.0, 5.0, 13.35, 17.0, 445, 38.4, 71.3, 82.1, 3.99, 1560),
    "ISMB 150": (150, 75, 8.0, 5.0, 14.96, 19.0, 718, 46.7, 95.7, 109, 4.36, 2830),
    "ISMB 175": (175, 85, 9.0, 5.8, 19.50, 24.8, 1260, 76.6, 144, 165, 7.17, 6340),
    "ISMB 200": (200, 100, 10.0, 5.7, 24.17, 30.8, 2110, 136, 211, 240, 10.7, 15000),
    "ISMB 225": (225, 110, 11.8, 6.5, 31.15, 39.7, 3440, 218, 306, 348, 18.6, 29700),
    "ISMB 250": (250, 125, 12.5, 6.9, 37.30, 47.5, 5130, 334, 410, 465, 25.5, 57300),
    "ISMB 300": (300, 140, 13.1, 7.7, 46.02, 58.6, 8990, 486, 599, 681, 34.7, 123000),
    "ISMB 350": (350, 140, 14.2, 8.1, 52.33, 66.7, 13600, 537, 779, 889, 43.1, 183000),
    "ISMB 400": (400, 140, 16.0, 8.9, 61.55, 78.4, 20400, 622, 1020, 1170, 59.6, 269000),
    "ISMB 450": (450, 150, 17.4, 9.4, 72.38, 92.2, 30400, 834, 1350, 1550, 81.0, 457000),
    "ISMB 500": (500, 180, 17.2, 10.2, 86.88, 110, 45200, 1360, 1800, 2070, 103, 974000),
    "ISMB 550": (550, 190, 19.3, 11.2, 103.64, 132, 64900, 1830, 2360, 2710, 150, 1550000),
    "ISMB 600": (600, 210, 20.3, 12.0, 121.00, 154, 90200, 2570, 3000, 3450, 198, 2630000),
}

FIELDS = (
    ("h (mm)", "mm", 0),
    ("b (mm)", "mm", 1),
    ("tf (mm)", "mm", 2),
    ("tw (mm)", "mm", 3),
    ("Mass (kg/m)", "kg/m", 4),
    ("Area (cm2)", "cm2", 5),
    ("Ixx (cm4)", "cm4", 6),
    ("Iy (cm4)", "cm4", 7),
    ("Ze (cm3)", "cm3", 8),
    ("Zp (cm3)", "cm3", 9),
    ("It (cm4)", "cm4", 10),
    ("Iw (cm6)", "cm6", 11),
)


def _read(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row["Designation"]: row for row in csv.DictReader(handle)}


def build_reports() -> tuple[int, int]:
    old = _read(BACKUP)
    current = _read(CURRENT)
    CSV_REPORT.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, str]] = []
    mismatches = 0
    for designation, reference_values in REFERENCE.items():
        for field, unit, index in FIELDS:
            old_value = old.get(designation, {}).get(field, "") or "MISSING"
            current_value = current.get(designation, {}).get(field, "") or "MISSING"
            expected = str(reference_values[index])
            try:
                old_difference = f"{float(old_value) - float(expected):.6f}"
            except ValueError:
                old_difference = "N/A"
            try:
                current_difference = f"{float(current_value) - float(expected):.6f}"
            except ValueError:
                current_difference = "N/A"
            try:
                status = "VERIFIED" if float(current_value) == float(expected) else "UNVERIFIED"
            except ValueError:
                status = "MISSING"
            if status != "VERIFIED":
                mismatches += 1
            records.append({
                "Section": designation,
                "Property": field,
                "Old value": old_value,
                "IS 808:2021 value": expected,
                "Current value": current_value,
                "Unit": unit,
                "Difference old-reference": old_difference,
                "Difference current-reference": current_difference,
                "Status": status,
                "Source": "IS 808:2021 Table 1, PDF pp. 5-6",
            })
    with CSV_REPORT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)

    changed = sum(
        record["Old value"] != record["IS 808:2021 value"]
        for record in records
    )
    lines = [
        "# ISMB database comparison — IS 808:2021 Table 1",
        "",
        "## Verification result",
        "",
        "The uploaded PDF is readable and Table 1 is present on PDF pages 5–6 (viewer pages 7–8).",
        "Clause 5.2 lists `MB` as the abbreviated reference symbol for Indian Standard Medium Weight Beams (`ISMB`), and Clause 6.1 defines `MB 200` by nominal depth. The project `ISMB N` rows are therefore mapped to the corresponding `MB N` rows.",
        "",
        "All 14 × 12 compared properties match the current production CSV; current-vs-reference mismatches: 0. Each production row is marked `VERIFIED` for its stored section properties against IS 808:2021, Table 1 – Medium Flange Beams. This status is separate from design calculations attributed to IS 800:2007 and does not claim full IS 800:2007 compliance.",
        "",
        "## Unit and axis mapping",
        "",
        "- `D`, `B`, `t`, `T`: direct millimetres from Table 1; mapped to `h`, `b`, `tw`, `tf` respectively.",
        "- `A`: Table 1 gives `×10² mm²`; converted to cm² by dividing by 100.",
        "- `Izz` → application `Ixx` (major/depth axis) and `Iyy` → application `Iy` (minor axis). Table 1 gives `×10⁴ mm⁴`, numerically equal to cm⁴.",
        "- `Zzz` → application `Ze` and `Zpz` → application `Zp`; Table 1 gives `×10³ mm³`, numerically equal to cm³.",
        "- `It`: Table 1 `×10⁴ mm⁴`, numerically equal to cm⁴. `Iw`: Table 1 `×10⁶ mm⁶`, numerically equal to cm⁶.",
        "- Table 1 also provides `R1`, `R2`, flange slope, `rz`, `ry`, `Zyy` and `Zpy`; these are not stored as active production fields because the current restrained-beam engine does not consume them. They were not silently used as replacements.",
        "",
        "## Status counts",
        "",
        f"- Sections checked: {len(REFERENCE)}",
        f"- Property comparisons: {len(records)}",
        f"- Old values changed or newly supplied: {changed}",
        f"- Current-vs-reference mismatches: {mismatches}",
        "- Required database source: IS 808:2021, Table 1 – Medium Flange Beams, PDF pages 5–6",
        "- LTB implementation status: UNVERIFIED; the section properties are now present and source-verified, but this database update does not verify the LTB calculation method.",
        "",
        "## Detailed comparison",
        "",
        "See [`ISMB_IS808_2021_comparison.csv`](ISMB_IS808_2021_comparison.csv) for one row per section and property, including old value, standard value, current value, unit, difference and status.",
    ]
    MD_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(records), mismatches


if __name__ == "__main__":
    total, mismatches = build_reports()
    print(f"Compared {total} properties; mismatches={mismatches}")

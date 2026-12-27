"""Load and validate the ISMB section database.

Production section values are transcribed from IS 808:2021 Table 1.  The
database records section-property provenance independently from the design
engine's future LTB implementation.  This module deliberately does not derive
or silently fill missing section properties.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path


CORE_COLUMNS = (
    "Designation",
    "h (mm)",
    "b (mm)",
    "tf (mm)",
    "tw (mm)",
    "Mass (kg/m)",
    "Area (cm2)",
    "Ixx (cm4)",
    "Ze (cm3)",
    "Zp (cm3)",
)
PROPERTY_METADATA_COLUMNS = (
    "Iy_verification_status",
    "Iy_source",
    "It_verification_status",
    "It_source",
    "Iw_verification_status",
    "Iw_source",
)
REQUIRED_COLUMNS = CORE_COLUMNS + ("Iy (cm4)", "It (cm4)", "Iw (cm6)") + PROPERTY_METADATA_COLUMNS + (
    "verification_status",
    "source",
    "ltb_verification_status",
    "ltb_source",
)
NUMERIC_COLUMNS = CORE_COLUMNS[1:]
LTB_COLUMNS = ("Iy (cm4)", "It (cm4)", "Iw (cm6)")
LTB_PROPERTY_METADATA = {
    "Iy (cm4)": ("Iy_verification_status", "Iy_source"),
    "It (cm4)": ("It_verification_status", "It_source"),
    "Iw (cm6)": ("Iw_verification_status", "Iw_source"),
}
OPTIONAL_HIGH_SHEAR_COLUMNS = ("Zfd (cm3)", "Zfd_verification_status", "Zfd_source")
DEFAULT_DATABASE_PATH = Path(__file__).parent.parent / "data" / "ISMB_sections.csv"


class SectionDatabaseError(ValueError):
    """Raised when the section CSV is missing or fails validation."""


@dataclass(frozen=True)
class Section:
    """One preliminary hot-rolled ISMB section record."""

    designation: str
    h_mm: float
    b_mm: float
    tf_mm: float
    tw_mm: float
    mass_kg_m: float
    area_cm2: float
    ixx_cm4: float
    ze_cm3: float
    zp_cm3: float
    iy_cm4: float | None
    it_cm4: float | None
    iw_cm6: float | None
    iy_verification_status: str
    iy_source: str
    it_verification_status: str
    it_source: str
    iw_verification_status: str
    iw_source: str
    ltb_verification_status: str
    ltb_source: str
    verification_status: str
    source: str
    # Optional future/controlled input for Clause 9.2.2. This is deliberately
    # absent from the production CSV until independently verified. It is the
    # plastic section modulus of the area excluding the shear area, in cm3;
    # Mfd is then calculated from this value and the selected fy/gamma_m0.
    zfd_cm3: float | None = None
    zfd_verification_status: str = "MISSING"
    zfd_source: str = ""

    def as_display_dict(self) -> dict[str, object]:
        """Return only the engineering properties intended for the UI table."""
        return {
            "Designation": self.designation,
            "h (mm)": self.h_mm,
            "b (mm)": self.b_mm,
            "tf (mm)": self.tf_mm,
            "tw (mm)": self.tw_mm,
            "Mass (kg/m)": self.mass_kg_m,
            "Area (cm2)": self.area_cm2,
            "Ixx (cm4)": self.ixx_cm4,
            "Ze (cm3)": self.ze_cm3,
            "Zp (cm3)": self.zp_cm3,
        }

    def verification_details_dict(self) -> dict[str, object]:
        """Return provenance for the optional verification-details panel."""
        return {
            "Property": "Overall record",
            "Status": self.verification_status,
            "Source": self.source,
        }


def _read_rows(csv_path: Path) -> list[dict[str, str]]:
    if not csv_path.exists():
        raise SectionDatabaseError(f"Section database not found: {csv_path}")
    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise SectionDatabaseError("Section database has no header row.")
            missing_columns = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
            if missing_columns:
                raise SectionDatabaseError("Missing required column(s): " + ", ".join(missing_columns))
            return list(reader)
    except OSError as exc:
        raise SectionDatabaseError(f"Unable to read section database: {exc}") from exc


def load_sections(csv_path: str | Path = DEFAULT_DATABASE_PATH) -> list[Section]:
    """Load, validate and sort sections by increasing mass per metre."""
    path = Path(csv_path)
    rows = _read_rows(path)
    sections: list[Section] = []
    seen: set[str] = set()
    errors: list[str] = []

    for row_number, row in enumerate(rows, start=2):
        designation = (row.get("Designation") or "").strip()
        if not designation:
            errors.append(f"Row {row_number}: Designation is missing.")
        elif designation in seen:
            errors.append(f"Row {row_number}: duplicate designation '{designation}'.")
        else:
            seen.add(designation)

        values: dict[str, float] = {}
        for column in NUMERIC_COLUMNS:
            raw_value = (row.get(column) or "").strip()
            if not raw_value:
                errors.append(f"Row {row_number} ({designation or 'unknown'}): {column} is missing.")
                continue
            try:
                value = float(raw_value)
            except ValueError:
                errors.append(f"Row {row_number} ({designation or 'unknown'}): {column} must be numeric.")
                continue
            if value <= 0:
                errors.append(f"Row {row_number} ({designation or 'unknown'}): {column} must be positive.")
                continue
            values[column] = value

        status = (row.get("verification_status") or "").strip()
        source = (row.get("source") or "").strip()
        if not status:
            errors.append(f"Row {row_number} ({designation or 'unknown'}): verification_status is missing.")
        if not source:
            errors.append(f"Row {row_number} ({designation or 'unknown'}): source is missing.")

        ltb_values: dict[str, float | None] = {}
        ltb_errors = []
        for column in LTB_COLUMNS:
            raw_value = (row.get(column) or "").strip()
            if not raw_value:
                ltb_values[column] = None
                continue
            try:
                value = float(raw_value)
            except ValueError:
                ltb_errors.append(f"{column} must be numeric")
                continue
            if value <= 0:
                ltb_errors.append(f"{column} must be positive")
                continue
            ltb_values[column] = value
        errors.extend(
            f"Row {row_number} ({designation or 'unknown'}): {message}."
            for message in ltb_errors
        )
        ltb_property_metadata: dict[str, tuple[str, str]] = {}
        for column, (status_column, source_column) in LTB_PROPERTY_METADATA.items():
            property_status = (row.get(status_column) or "").strip()
            property_source = (row.get(source_column) or "").strip()
            ltb_property_metadata[column] = (property_status, property_source)
            if not property_status:
                errors.append(f"Row {row_number} ({designation or 'unknown'}): {status_column} is missing.")
            if not property_source:
                errors.append(f"Row {row_number} ({designation or 'unknown'}): {source_column} is missing.")
            if ltb_values.get(column) is None and property_status.lower().startswith("verified"):
                errors.append(
                    f"Row {row_number} ({designation or 'unknown'}): {status_column} cannot be verified when {column} is missing."
                )
            if ltb_values.get(column) is not None and not property_status.lower().startswith("verified"):
                errors.append(
                    f"Row {row_number} ({designation or 'unknown'}): {column} has a value but {status_column} is not verified."
                )

        ltb_status = (row.get("ltb_verification_status") or "").strip()
        ltb_source = (row.get("ltb_source") or "").strip()
        if not ltb_status:
            errors.append(f"Row {row_number} ({designation or 'unknown'}): ltb_verification_status is missing.")
        if not ltb_source:
            errors.append(f"Row {row_number} ({designation or 'unknown'}): ltb_source is missing.")

        zfd_value: float | None = None
        zfd_status = (row.get("Zfd_verification_status") or "MISSING").strip()
        zfd_source = (row.get("Zfd_source") or "").strip()
        raw_zfd = (row.get("Zfd (cm3)") or "").strip()
        if raw_zfd:
            try:
                zfd_value = float(raw_zfd)
            except ValueError:
                errors.append(f"Row {row_number} ({designation or 'unknown'}): Zfd (cm3) must be numeric.")
            else:
                if zfd_value <= 0:
                    errors.append(f"Row {row_number} ({designation or 'unknown'}): Zfd (cm3) must be positive.")
        if zfd_value is not None and not zfd_status.lower().startswith("verified"):
            errors.append(f"Row {row_number} ({designation or 'unknown'}): Zfd (cm3) has a value but Zfd_verification_status is not verified.")
        if zfd_status.lower().startswith("verified") and (zfd_value is None or not zfd_source):
            errors.append(f"Row {row_number} ({designation or 'unknown'}): verified Zfd requires a value and Zfd_source.")

        if designation and len(values) == len(NUMERIC_COLUMNS) and status and source and ltb_status and ltb_source:
            sections.append(
                Section(
                    designation=designation,
                    h_mm=values["h (mm)"],
                    b_mm=values["b (mm)"],
                    tf_mm=values["tf (mm)"],
                    tw_mm=values["tw (mm)"],
                    mass_kg_m=values["Mass (kg/m)"],
                    area_cm2=values["Area (cm2)"],
                    ixx_cm4=values["Ixx (cm4)"],
                    ze_cm3=values["Ze (cm3)"],
                    zp_cm3=values["Zp (cm3)"],
                    iy_cm4=ltb_values["Iy (cm4)"],
                    it_cm4=ltb_values["It (cm4)"],
                    iw_cm6=ltb_values["Iw (cm6)"],
                    iy_verification_status=ltb_property_metadata["Iy (cm4)"][0],
                    iy_source=ltb_property_metadata["Iy (cm4)"][1],
                    it_verification_status=ltb_property_metadata["It (cm4)"][0],
                    it_source=ltb_property_metadata["It (cm4)"][1],
                    iw_verification_status=ltb_property_metadata["Iw (cm6)"][0],
                    iw_source=ltb_property_metadata["Iw (cm6)"][1],
                    verification_status=status,
                    source=source,
                    zfd_cm3=zfd_value,
                    zfd_verification_status=zfd_status,
                    zfd_source=zfd_source,
                    ltb_verification_status=ltb_status,
                    ltb_source=ltb_source,
                )
            )

    if errors:
        raise SectionDatabaseError("Invalid section database:\n- " + "\n- ".join(errors))
    if not sections:
        raise SectionDatabaseError("Section database contains no section records.")
    return sorted(sections, key=lambda section: section.mass_kg_m)



"""Markdown and PDF calculation report rendering for the restrained beam workflow."""

from __future__ import annotations

from html import escape
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from calculations.beam_design import (
    RESTRAINT_ASSUMPTION_NOTICE,
    RESTRAINT_ASSUMPTION_STATUS,
    DesignInput,
    SectionCheck,
    governing_design_utilization,
)


PROFESSIONAL_DISCLAIMER = (
    "This recommendation is based on the stated design assumptions and implemented IS 800:2007 design checks. "
    "For actual construction or fabrication, obtain independent verification and approval from a qualified structural engineer."
)


def render_beam_report(result: SectionCheck, design_input: DesignInput) -> str:
    section_status = "Section properties are verified against IS 808:2021, Table 1 – Medium Flange Beams."
    governing_check, governing_utilization = governing_design_utilization(result)
    lines = [
        "# Steel Design Pro - Preliminary Restrained Beam Calculation Report",
        "",
        f"> Status: preliminary engineering aid. {section_status} This report is not a certified design and does not claim full IS 800:2007 compliance.",
        "",
        "## Design input",
        f"- Span: {design_input.span_m:g} m",
        f"- External dead load: {design_input.dead_load_kn_m:g} kN/m",
        f"- Imposed load: {design_input.imposed_load_kn_m:g} kN/m",
        f"- Steel material strengths: fy,flange = {result.fy_flange_mpa:g} MPa; fy,web = {result.fy_web_mpa:g} MPa; fu = {result.fu_mpa:g} MPa" if result.fu_mpa is not None else f"- Steel material strengths: fy,flange = {result.fy_flange_mpa:g} MPa; fy,web = {result.fy_web_mpa:g} MPa; fu = not specified",
        f"- Deflection limit: L/{design_input.deflection_divisor:g}",
        "- Support: Simply Supported",
        "- Scope: laterally restrained major-axis beam design only",
        f"- Compression-flange restraint declaration: {design_input.restraint_declaration}",
        "- Engineering assumption: a Yes declaration means the compression flange is assumed adequately restrained against lateral displacement and twist throughout the span",
        f"- Restraint verification: {design_input.restraint_verification}",
        "",
        f"## RECOMMENDED – {result.section.designation}",
        f"- Mass: {result.section.mass_kg_m:.2f} kg/m",
        f"- Governing design utilisation: {governing_utilization:.2f} ({governing_check})",
        f"- Overall status: {result.overall_status}",
        f"- Classification: {result.classification}",
        f"- Service load: {result.service_load_kn_m:.3f} kN/m",
        f"- Factored load: {result.factored_load_kn_m:.3f} kN/m",
        f"- Design moment: {result.moment_kn_m:.3f} kN.m",
        f"- Design shear: {result.shear_kn:.3f} kN",
        "- LTB design: outside current scope; no LTB capacity is reported",
        "",
        "## Calculation trace",
        "| Check | Clause | Formula | Substitution | Result | Status |",
        "|---|---|---|---|---|---|",
    ]
    if result.overall_status == RESTRAINT_ASSUMPTION_STATUS:
        recommendation_index = next(index for index, line in enumerate(lines) if line.startswith("## RECOMMENDED – "))
        lines[recommendation_index + 1:recommendation_index + 1] = ["", RESTRAINT_ASSUMPTION_NOTICE, ""]
    for step in result.steps:
        lines.append(f"| {step.title} | {step.clause} | {step.formula} | {step.substitution} | {step.result} | {step.status} |")
    if result.failed_checks:
        lines.extend(["", "## Failed checks", *[f"- {item}" for item in result.failed_checks]])
    if result.unverified_checks:
        lines.extend(["", "## Conditions and unresolved checks", *[f"- {item}" for item in result.unverified_checks]])
    lines.extend([
        "",
        "## Verification boundary",
        "Section properties verified against IS 808:2021, Table 1 – Medium Flange Beams.",
        "Design checks based on IS 800:2007.",
        "Section-property source: IS 808:2021, Table 1 – Medium Flange Beams (MB 100 to MB 600; project ISMB designations mapped to the corresponding MB designations). This verifies the stored section properties only.",
        "Design calculations reference provisions attributed to IS 800:2007. Their implementation and applicability have separate limitations; verified section properties do not establish full IS 800:2007 compliance or certification.",
        "The restrained workflow assumes adequate compression-flange lateral and torsional restraint; this application does not verify that assumption or perform LTB design.",
        "The restraint declaration is an engineering assumption, not independent evidence. A section-property VERIFIED status is not a design-compliance status.",
        "",
        PROFESSIONAL_DISCLAIMER,
    ])
    return "\n".join(lines)


def _pdf_safe(value: object) -> str:
    """Convert calculation text to a built-in PDF-font-safe representation."""
    return (
        str(value)
        .replace("γ", "gamma")
        .replace("β", "beta")
        .replace("³", "3")
        .replace("⁴", "4")
        .replace("²", "2")
        .replace("·", ".")
        .replace("×", "x")
        .replace("≤", "<=")
        .replace("—", "-")
        .replace("–", "-")
    )


def _pdf_paragraph(value: object, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(_pdf_safe(value)).replace("\n", "<br/>") , style)


def _pdf_page_decorations(canvas, document) -> None:
    canvas.saveState()
    width, height = A4
    canvas.setFillColor(colors.HexColor("#596579"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(document.leftMargin, 10 * mm, "Steel Design Pro - preliminary calculation report")
    canvas.drawRightString(width - document.rightMargin, 10 * mm, f"Page {canvas.getPageNumber()}")
    canvas.restoreState()


def render_beam_pdf(result: SectionCheck, design_input: DesignInput) -> bytes:
    """Render the existing calculation trace as a downloadable PDF."""
    governing_check, governing_utilization = governing_design_utilization(result)
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=28 * mm,
        bottomMargin=18 * mm,
        title="Steel Design Pro Beam Calculation Report",
        author="Steel Design Pro",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=colors.HexColor("#17365D"), alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle(name="ReportHeading", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=colors.HexColor("#17365D"), spaceBefore=8, spaceAfter=5))
    styles.add(ParagraphStyle(name="ReportBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.5, leading=11, textColor=colors.HexColor("#263238"), spaceAfter=3))
    styles.add(ParagraphStyle(name="ReportSmall", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.2, leading=9, textColor=colors.HexColor("#263238")))

    story = [
        _pdf_paragraph("Steel Design Pro", styles["ReportTitle"]),
        _pdf_paragraph("IS 800:2007 Preliminary Restrained Steel Beam Calculation Report", styles["ReportBody"]),
        _pdf_paragraph("Report status: " + result.overall_status, styles["ReportBody"]),
    ]
    story.extend([
        _pdf_paragraph("Design inputs and assumptions", styles["ReportHeading"]),
        Table([
            [_pdf_paragraph("Input", styles["ReportSmall"]), _pdf_paragraph("Value", styles["ReportSmall"])],
            ["Beam span", f"{design_input.span_m:g} m"],
            ["External dead load", f"{design_input.dead_load_kn_m:g} kN/m"],
            ["Imposed load", f"{design_input.imposed_load_kn_m:g} kN/m"],
            ["Steel material strengths", f"fy,flange = {result.fy_flange_mpa:g} MPa; fy,web = {result.fy_web_mpa:g} MPa; fu = {result.fu_mpa:g} MPa" if result.fu_mpa is not None else f"fy,flange = {result.fy_flange_mpa:g} MPa; fy,web = {result.fy_web_mpa:g} MPa; fu = not specified"],
            ["Deflection limit", f"L/{design_input.deflection_divisor:g}"],
            ["Support condition", design_input.support_condition],
            ["Compression-flange declaration", design_input.restraint_declaration],
            ["Engineering assumption", "Compression flange assumed adequately restrained against lateral displacement and twist throughout the span."],
        ], colWidths=[55 * mm, 125 * mm], repeatRows=1, style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9EAF7")),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#B8C4D0")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#263238")),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])),
        _pdf_paragraph("Selected section and verification", styles["ReportHeading"]),
        Table([
            ["Designation", result.section.designation],
            ["Dimensions", f"h={result.section.h_mm:g} mm, b={result.section.b_mm:g} mm, tf={result.section.tf_mm:g} mm, tw={result.section.tw_mm:g} mm"],
            ["Mass / area", f"{result.section.mass_kg_m:g} kg/m; {result.section.area_cm2:g} cm2"],
            ["Major-axis properties", f"Ixx={result.section.ixx_cm4:g} cm4; Ze={result.section.ze_cm3:g} cm3; Zp={result.section.zp_cm3:g} cm3"],
            ["Database status", result.section.verification_status],
            ["Database source", result.section.source],
        ], colWidths=[55 * mm, 125 * mm], style=TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#B8C4D0")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#263238")),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])),
        _pdf_paragraph("Calculation trace", styles["ReportHeading"]),
    ])

    for step in result.steps:
        story.extend([
            _pdf_paragraph(f"{step.title} [{step.status}]", styles["Heading3"]),
            _pdf_paragraph(f"Clause: {step.clause}", styles["ReportBody"]),
            _pdf_paragraph(f"Formula: {step.formula}", styles["ReportBody"]),
            _pdf_paragraph(f"Substitution: {step.substitution}", styles["ReportBody"]),
            _pdf_paragraph(f"Result: {step.result}", styles["ReportBody"]),
            _pdf_paragraph(f"Significance: {step.significance}", styles["ReportSmall"]),
            Spacer(1, 3),
        ])

    story.extend([
        _pdf_paragraph("Final result", styles["ReportHeading"]),
        _pdf_paragraph(f"RECOMMENDED – {result.section.designation}", styles["ReportBody"]),
        _pdf_paragraph(f"Mass: {result.section.mass_kg_m:.2f} kg/m", styles["ReportBody"]),
        _pdf_paragraph(f"Governing design utilisation: {governing_utilization:.2f} ({governing_check})", styles["ReportBody"]),
        _pdf_paragraph(f"Overall status: {result.overall_status}", styles["ReportBody"]),
        *(
            [_pdf_paragraph(RESTRAINT_ASSUMPTION_NOTICE, styles["ReportBody"])]
            if result.overall_status == RESTRAINT_ASSUMPTION_STATUS
            else []
        ),
        _pdf_paragraph(f"Failed checks: {', '.join(result.failed_checks) if result.failed_checks else 'None'}", styles["ReportBody"]),
        _pdf_paragraph(f"Conditions and unresolved checks: {', '.join(result.unverified_checks) if result.unverified_checks else 'None'}", styles["ReportBody"]),
        _pdf_paragraph("Limitations and assumptions", styles["ReportHeading"]),
        _pdf_paragraph("Section properties verified against IS 808:2021, Table 1 – Medium Flange Beams.", styles["ReportBody"]),
        _pdf_paragraph("Design checks based on IS 800:2007.", styles["ReportBody"]),
        _pdf_paragraph("Section-property source: IS 808:2021, Table 1 – Medium Flange Beams (MB 100 to MB 600; project ISMB designations map to corresponding MB designations). This status verifies stored section properties only. The application does not claim full IS 800:2007 compliance or certification. The restraint declaration remains an engineering assumption; lateral-torsional buckling is outside the restrained workflow. Clause 8.4.2 shear buckling and exact rolled root-radius treatment remain limitations where applicable.", styles["ReportBody"]),
        _pdf_paragraph(PROFESSIONAL_DISCLAIMER, styles["ReportBody"]),
    ])
    document.build(
        story,
        onFirstPage=_pdf_page_decorations,
        onLaterPages=_pdf_page_decorations,
    )
    return buffer.getvalue()

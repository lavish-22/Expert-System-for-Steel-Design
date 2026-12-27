# High-Shear Bending Implementation Report

> **Current status correction:** Ze and Zp are included in the accepted IS 808:2021 Table 1 section-property comparison with 0 current mismatches; see [the comparison report](./ISMB_IS808_2021_comparison.md). The current engine no longer publishes a compact/plastic Clause 9.2.2(a) Mdv from the unverified nominal Mfd estimate; that check is `NOT VERIFIED` until Mfd is source-supported. This does not claim full IS 800:2007 compliance.

## Scope

This implementation covers laterally restrained, simply supported, major-axis ISMB beams under the existing full-span UDL model. LTB was not added.

## IS 800:2007 provisions

The supplied standard was read before implementation:

- Clause 8.2.1.2: when V does not exceed 0.6 Vd, use the normal laterally supported bending strength Md.
- Clause 8.2.1.3: when V exceeds 0.6 Vd, use the high-shear strength Mdv from Clause 9.2.
- Clause 9.2.1: no moment reduction for V <= 0.6 Vd.
- Clause 9.2.2(a): plastic/compact interaction.
- Clause 9.2.2(b): semi-compact interaction.
- Clauses 8.4.1 and 8.4.2: governing web-yielding or web-buckling Vd.
- Clause 8.2.1.1: applicable web-buckling effects.

## Implemented calculation

### Normal bending strength

For V <= 0.6 Vd:

    Md = beta_b * Zp * fy / gamma_m0
    Md <= 1.2 * Ze * fy / gamma_m0 for simply supported beams

beta_b is 1.0 for plastic and compact sections, and Ze/Zp for semi-compact sections. This existing normal-bending branch is unchanged.

### Plastic and compact high shear

For V > 0.6 Vd:

    p = (2V/Vd - 1)^2
    Mdv_raw = Mfd - p * (Mfd - 1.2 * Ze * fy / gamma_m0)
    Mdv = min(Mdv_raw, 1.2 * Ze * fy / gamma_m0, Md)

The applied factored moment Mu is compared with Mdv. Mu > Mdv adds a bending failure. The additional `Mdv <= Md` cap prevents the high-shear branch from exceeding the normal laterally-supported bending strength.

### Semi-compact high shear

Clause 9.2.2(b) is used without the plastic/compact beta expression:

    Mdv = Ze * fy / gamma_m0

### Shear strength

For the supported web-yielding case:

    Av = h * tw
    Vd = Av * fyw / (sqrt(3) * gamma_m0)

If the web shear-buckling applicability condition is reached, Clause 8.4.2 is not silently replaced by the yielding expression. Vd and the dependent high-shear result remain NOT VERIFIED.

## Mfd and Zfd

Clause 9.2.2(a) defines Mfd as the plastic design strength of the cross-sectional area excluding the shear area. For this rolled-I workflow, Clause 8.4.1.1 uses the nominal web shear area Av = h*tw; the remaining nominal area is the two flanges. The production path derives Zfd dynamically from the existing checked dimensions and calculates:

    Mfd = Zfd * fy / gamma_m0

This is a code-definition-based nominal geometry derivation, not a stored Mfd value. Rolled fillet/root-radius effects are not separately represented, so full IS 800 compliance is not claimed. The production CSV and manually checked ISMB values were not changed.

## Numerical test fixture

This is a controlled in-memory unit-test fixture using the existing ISMB 300 database row. The imposed load is derived from the stored section properties to target V/Vd = 0.75; the CSV is not modified.

For ISMB 300, fy = 250 MPa, gamma_m0 = 1.10 and span = 5 m:

    imposed load = 58.613585 kN/m
    Vd      = 295.235933 kN
    V/Vd    = 0.750000
    0.6 Vd  = 177.141560 kN
    Md      = 151.522727 kN.m
    Zfd     = 140 * 13.1 * (300 - 13.1) / 1000 = 526.174600 cm3
    Mfd     = 526.174600 * 250 / 1.10 / 1000 = 119.585136 kN.m
    p       = (2 * 0.75 - 1)^2 = 0.250000
    Mdv_raw = 119.585136 - 0.25 * (119.585136 - 156.436364)
            = 128.797943 kN.m
    Mdv     = min(Mdv_raw, 156.436364, 151.522727)
            = 128.797943 kN.m
    Mu      = 276.783687 kN.m

Because Mu > Mdv, the bending check fails. The test confirms that Mu is compared with Mdv, not Mfd.

## Status logic

- Any applicable shear or bending failure produces overall FAIL.
- Mfd is calculated from the checked nominal geometry; unresolved section/database properties still prevent a final PASS.
- The engine additionally bounds Mdv by normal Md so the high-shear branch cannot increase the normal laterally-supported bending strength. This is an implementation safety bound in addition to the explicit Clause 9.2.2 elastic limit.
- A PASS requires all applicable inputs and checks to be verified and satisfied.
- The restraint declaration remains an assumption and does not independently verify lateral/torsional restraint.

## Tests

The complete unittest suite completed with:

- 34 tests passed.
- 0 tests failed.

Coverage includes V below, equal to and above 0.6 Vd; V equal to and above Vd; plastic/compact and semi-compact branches; missing/unverified Mfd; upper-limit behavior; failed reduced bending; Clause 8.4.2 applicability; and existing regressions.

## Remaining limitations

- Production Zfd/Mfd is not independently verified from an authoritative section source.
- Production Ze/Zp reconciliation remains unresolved.
- Clause 8.4.2 shear-buckling resistance is not implemented.
- Exact rolled root-radius/clear-web treatment remains unresolved.
- Independent validation against worked examples is still required.
- Full IS 800:2007 compliance is not claimed.

# Dynamic Mfd Audit

> **Current status correction:** Stored production section properties are marked `VERIFIED` against IS 808:2021, Table 1 – Medium Flange Beams; see [the comparison report](./ISMB_IS808_2021_comparison.md). The dynamic Mfd estimate described below is historical and is not used to publish a compact/plastic high-shear design capacity. Clause 9.2.2(a) remains `NOT VERIFIED` until Mfd is source-supported. Full IS 800:2007 compliance is not claimed.

## Why production Mfd was previously NOT VERIFIED

The production CSV has no source-verified Mfd or Zfd field. The previous engine therefore required optional zfd_cm3 metadata and intentionally blocked the high-shear branch when it was absent.

The supplied IS 800:2007 Clause 9.2.2(a) defines Mfd as the plastic design strength of the cross-sectional area excluding the shear area. It does not provide a complete numeric Mfd table for the 14 supported ISMB sections. The current database also lacks verified root-radius or clear-web geometry for an exact rolled-section area treatment.

## Dynamic calculation now used

For the nominal rolled-I model used with Clause 8.4.1 web shear area:

Av = h * tw

The idealised area remaining after excluding the web shear area is the two flanges. Its nominal major-axis plastic modulus is:

Zfd = b * tf * (h - tf) / 1000   [cm3]

The corresponding design strength is:

Mfd = Zfd * fy / gamma_m0          [kN.m]

This is a CALCULATED value, not a source-VERIFIED value. Root-radius and fillet effects are explicitly unverified, so the high-shear result remains NOT VERIFIED for production use.

## High-shear branch

For V <= 0.6 Vd, the normal Clause 8.2.1.2 Md is unchanged.

For V > 0.6 Vd and Plastic/Compact sections:

beta = (2V/Vd - 1)^2

Mdv = Md - beta * (Md - Mfd)

Mdv = min(Mdv, 1.2 * Ze * fy / gamma_m0)

For Semi-compact sections, Clause 9.2.2(b) is used:

Mdv = Ze * fy / gamma_m0

Vd is calculated from Clause 8.4.1 only when Clause 8.4.2 shear buckling is not applicable. Otherwise the engine reports NOT VERIFIED.

## Numerical test case

Existing ISMB 100 geometry, fy = 250 MPa, gamma_m0 = 1.10, span = 5 m, imposed UDL = 10 kN/m:

    V       = 37.923056 kN
    Vd      = 52.486388 kN
    V/Vd    = 0.722531
    0.6 Vd  = 31.491833 kN
    Md      = 13.045455 kN.m
    Zfd     = 75*7.2*(100-7.2)/1000 = 50.112000 cm3
    Mfd     = 50.112*250/1.10/1000 = 11.389091 kN.m
    beta    = (2*0.722531 - 1)^2 = 0.198081
    Mdv     = 12.262136 kN.m
    Mu      = 47.403820 kN.m

Since Mu > Mdv, the bending comparison fails. The result remains non-final because the dynamically calculated Mfd is not independently verified for rolled-section fillets/root radii.

## Verification status

- Formula verification: CALCULATED under the nominal web-shear/two-flange idealisation; not fully source-verified for rolled fillets.
- Section database verification: production rows remain UNVERIFIED for the complete active resistance property set.
- Engine tests: 29 passed, 0 failed.
- Remaining limitations: exact rolled geometry, Clause 8.4.2 shear buckling, verified Ze/Zp reconciliation, and independent IS 800 validation.

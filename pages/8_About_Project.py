import streamlit as st

from ui import apply_theme, render_brand_header, render_footer


apply_theme()
render_brand_header("About Project", "Steel Design Pro project scope and engineering boundary")

with st.container(border=True):
    st.markdown("### Current scope")
    st.markdown(
        "Steel Design Pro currently focuses exclusively on simply supported, hot-rolled ISMB 100 to ISMB 600 beams under a uniformly distributed imposed load. The compression flange is assumed to be adequately restrained against lateral displacement and twist throughout the span."
    )
    st.warning(
        "ISMB 100–600 section properties are verified against IS 808:2021, Table 1 – Medium Flange Beams. The restraint assumption is not independently verified by this application. This section-property verification is distinct from validation of design calculations attributed to IS 800:2007 and does not establish full code compliance."
    )

with st.container(border=True):
    st.markdown("### Included restrained-beam workflow")
    st.markdown(
        "- Self-weight and service/factored load assembly\n"
        "- Simply supported reactions, shear and bending moment\n"
        "- Section classification\n"
        "- Laterally supported bending-capacity check\n"
        "- Shear-capacity and applicable high-shear branch\n"
        "- Service-load deflection check\n"
        "- Candidate scan and calculation report generation"
    )

with st.container(border=True):
    st.markdown("### Deliberately outside this release")
    st.markdown(
        "Lateral-torsional buckling design, laterally unrestrained input, support bearing, point loads, continuous beams and connection/member design are not user-facing features in this release. Existing LTB database fields and calculation scaffolding are preserved for future work after authoritative properties, provisions and benchmark validation are available."
    )
    st.info("This project is a preliminary engineering software foundation and does not claim full IS 800:2007 compliance or certification.")

render_footer()

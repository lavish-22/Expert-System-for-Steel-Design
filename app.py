"""Steel Design Pro navigation shell.

The entry point owns the application navigation and shared shell only. Design
calculations remain isolated from Streamlit and are not executed here.
"""

import streamlit as st

from ui import apply_theme


st.set_page_config(
    page_title="Steel Design Pro",
    page_icon="S",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-mark">SD</div>
            <div>
                <div class="sidebar-brand-name">Steel Design Pro</div>
                <div class="sidebar-brand-subtitle">IS 800:2007 workspace</div>
            </div>
        </div>
        <div class="sidebar-project-label">PROJECT MODULES</div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div style="margin:.65rem .35rem 1rem; padding:.75rem .7rem; background:#173c5c;
                    border:1px solid #47759d; border-radius:10px; color:#e5eff7;
                    font-size:.73rem; line-height:1.42; overflow-wrap:anywhere;">
          <div style="margin:0 0 .55rem; color:#80d4ff; font-size:.69rem; font-weight:800;
                      letter-spacing:.07em;">CONTACT &amp; PROJECT TEAM</div>
          <p style="margin:0 0 .5rem; color:#e5eff7;"><strong>Developed by:</strong><br>
             Pawan Kumar Jha<br>Rahul Pal<br>Nitin Verma</p>
          <p style="margin:0 0 .5rem; color:#e5eff7;">
             <strong>Project Guide:</strong> Prof. Alok Verma<br>
             <strong>Department:</strong> Civil Engineering<br>
             <strong>Institution:</strong> Delhi Technological University</p>
          <p style="margin:0; color:#e5eff7;"><strong>Contact Email:</strong><br>
             <a href="mailto:lavishjha2004@gmail.com"
                style="color:#9be0ff; text-decoration:underline; overflow-wrap:anywhere;">
                lavishjha2004@gmail.com</a></p>
        </div>
        """,
        unsafe_allow_html=True,
    )

pages = {
    "BEAM DESIGN WORKFLOW": [
        st.Page("pages/0_Dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
        st.Page("pages/1_Beam_Design.py", title="Beam Design", icon=":material/straighten:"),
        st.Page("pages/7_Design_Reports.py", title="Design Reports", icon=":material/description:"),
    ],
    "PROJECT INFORMATION": [
        st.Page("pages/8_About_Project.py", title="About Project", icon=":material/info:"),
    ],
    "FUTURE MODULES": [
        st.Page("pages/2_Column_Design.py", title="Column Design", icon=":material/view_column:"),
        st.Page("pages/3_Tension_Member.py", title="Tension Member", icon=":material/vertical_align_center:"),
        st.Page("pages/4_Compression_Member.py", title="Compression Member", icon=":material/expand:"),
        st.Page("pages/5_Bolted_Connection.py", title="Bolted Connection", icon=":material/bolt:"),
        st.Page("pages/6_Welded_Connection.py", title="Welded Connection", icon=":material/merge_type:"),
    ],
}

navigation = st.navigation(pages)
navigation.run()

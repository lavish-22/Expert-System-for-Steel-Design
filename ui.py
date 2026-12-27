"""Shared presentation helpers for Steel Design Pro."""

from pathlib import Path

import streamlit as st


_CSS_PATH = Path(__file__).parent / "assets" / "style.css"


def apply_theme() -> None:
    """Load the shared blue-and-white application theme."""
    st.markdown(f"<style>{_CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def render_brand_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"<p class='page-kicker'>STEEL DESIGN PRO</p><h2 class='page-title'>{title}</h2><p class='page-subtitle'>{subtitle}</p>",
        unsafe_allow_html=True,
    )


def render_placeholder(module_name: str, scope: str) -> None:
    """Render a safe placeholder for an unfinished engineering module."""
    apply_theme()
    render_brand_header(module_name, scope)
    st.markdown(
        f"""
        <div class="placeholder-card">
            <div class="placeholder-icon">◌</div>
            <h2>{module_name} module</h2>
            <p>This module is part of the Steel Design Pro roadmap and is not implemented in the foundation release.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info(
        "The calculation interface will be added after the applicable IS 800:2007 clauses, design assumptions, "
        "material data and validation cases have been documented."
    )
    st.markdown("**Planned workflow**")
    st.markdown("1. Define inputs  \n2. Validate units and ranges  \n3. Run a verified calculation service  \n4. Present checks and governing results  \n5. Generate a design report")
    st.warning("Placeholder only — no engineering result is produced by this page.")
    render_footer()


def render_footer() -> None:
    st.markdown("<div class='footer'>Steel Design Pro · Foundation release · IS 800:2007 workflow shell</div>", unsafe_allow_html=True)

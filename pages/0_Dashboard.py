"""Project dashboard for the beam design foundation release."""

import streamlit as st
from base64 import b64encode
from pathlib import Path

from ui import apply_theme, render_footer


apply_theme()

visual_dir = Path(__file__).resolve().parents[1] / "assets" / "dashboard"
visuals = {
    "beam": b64encode((visual_dir / "steel_ibeam.png").read_bytes()).decode("ascii"),
    "connection": b64encode((visual_dir / "beam_connection.png").read_bytes()).decode("ascii"),
    "report": b64encode((visual_dir / "calculation_report.png").read_bytes()).decode("ascii"),
}

st.html(
    f"""
    <style>
      .hero-shell, .hero-shell * {{ box-sizing: border-box; }}
      .hero-shell {{ font-family: 'Segoe UI', Arial, sans-serif; }}
      .hero {{ min-height: 380px; overflow: hidden; position: relative; display: grid;
        grid-template-columns: minmax(270px, .9fr) minmax(320px, 1.1fr); align-items: center;
        gap: 24px; padding: 34px 38px; border: 1px solid #d7e0e8; border-radius: 22px;
        background: linear-gradient(120deg, #f8fbff 0%, #eaf3fc 56%, #dfeefa 100%);
        box-shadow: 0 16px 38px rgba(18, 59, 96, .10); }}
      .hero-copy {{ position: relative; z-index: 2; }}
      .hero .eyebrow {{ margin: 0 0 12px; color: #168bdb; font-size: 11px; font-weight: 800;
        letter-spacing: .18em; }}
      .hero h1 {{ margin: 0; color: #17365d; font-size: clamp(30px, 4vw, 50px); line-height: 1.04;
        letter-spacing: -.035em; }}
      .hero .tagline {{ max-width: 540px; margin: 16px 0 0; color: #28608a; font-size: clamp(18px, 2.15vw, 25px);
        font-weight: 650; line-height: 1.28; }}
      .hero .accent {{ display: block; width: 58px; height: 4px; margin-top: 24px; border-radius: 4px;
        background: linear-gradient(90deg, #168bdb, #52b5ec); }}
      .carousel {{ min-width: 0; position: relative; height: 300px; overflow: hidden;
        border-radius: 16px; background: linear-gradient(135deg, #173a5d, #081c31);
        box-shadow: 0 12px 28px rgba(16, 42, 67, .22); }}
      .slide {{ position: absolute; inset: 0; opacity: 0; transform: scale(1.025);
        transition: opacity .8s ease, transform 1.25s ease; pointer-events: none; }}
      .slide.active {{ opacity: 1; transform: scale(1); }}
      .slide-image {{ display: block; width: 100%; height: 100%; object-fit: cover; object-position: center;
        background: linear-gradient(135deg, #204d70, #0c243b); }}
      .slide-fallback {{ display: none; position: absolute; inset: 0; place-content: center; text-align: center;
        padding: 28px; color: #eaf6ff; background: radial-gradient(ellipse at center, #285c7f, #102a43 75%); }}
      .slide-failed .slide-image {{ display: none; }}
      .slide-failed .slide-fallback {{ display: grid; }}
      .slide-fallback strong {{ display: block; margin-bottom: 8px; color: #fff; font-size: 21px; }}
      .slide-fallback span {{ color: #c7e3f5; font-size: 14px; }}
      .slide-label {{ position: absolute; left: 20px; bottom: 39px; color: #fff; font-size: 14px;
        font-weight: 700; letter-spacing: .02em; text-shadow: 0 1px 5px rgba(0,0,0,.55); }}
      .dots {{ position: absolute; z-index: 3; right: 18px; bottom: 15px; display: flex; gap: 8px; }}
      .dot {{ width: 9px; height: 9px; padding: 0; border: 1px solid rgba(255,255,255,.85);
        border-radius: 50%; background: rgba(255,255,255,.38); cursor: pointer; transition: all .2s ease; }}
      .dot.active {{ width: 24px; border-radius: 8px; background: #fff; }}
      .dot:focus-visible {{ outline: 2px solid #8ed4ff; outline-offset: 3px; }}
      @media (max-width: 760px) {{ .hero {{ grid-template-columns: 1fr; gap: 22px; padding: 27px 24px; }}
        .carousel {{ height: 245px; }} }}
      @media (prefers-reduced-motion: reduce) {{ .slide, .dot {{ transition: none; }} }}
    </style>
    <div class="hero-shell">
      <section class="hero" aria-label="Steel Design Pro introduction">
        <div class="hero-copy">
          <p class="eyebrow">ACADEMIC STEEL DESIGN WORKSPACE</p>
          <h1>EXPERT SYSTEM<br>FOR STEEL DESIGN</h1>
          <p class="tagline">Automated Steel Beam Design. Clear Inputs. Traceable Outputs.</p>
          <span class="accent" aria-hidden="true"></span>
        </div>
        <div class="carousel" aria-label="Steel design project visuals">
          <div class="slide active" aria-hidden="false">
            <img class="slide-image" src="data:image/png;base64,{visuals['beam']}" alt="Structural steel I-beam and ISMB section illustration">
            <div class="slide-fallback"><strong>Structural steel I-beam / ISMB section</strong><span>Original project illustration unavailable</span></div>
            <span class="slide-label">Structural steel ? I-section form</span>
          </div>
          <div class="slide" aria-hidden="true">
            <img class="slide-image" src="data:image/png;base64,{visuals['connection']}" alt="Steel beam design and bolted structural connection illustration">
            <div class="slide-fallback"><strong>Steel beam and connection design</strong><span>Original project illustration unavailable</span></div>
            <span class="slide-label">Beam framing ? bolted connection detail</span>
          </div>
          <div class="slide" aria-hidden="true">
            <img class="slide-image" src="data:image/png;base64,{visuals['report']}" alt="Engineering calculation report and design workflow illustration">
            <div class="slide-fallback"><strong>Engineering calculation report</strong><span>Original project illustration unavailable</span></div>
            <span class="slide-label">Calculation trace ? report output</span>
          </div>
          <div class="dots" role="group" aria-label="Choose carousel slide">
            <button class="dot active" aria-label="Slide 1" aria-pressed="true"></button>
            <button class="dot" aria-label="Slide 2" aria-pressed="false"></button>
            <button class="dot" aria-label="Slide 3" aria-pressed="false"></button>
          </div>
        </div>
      </section>
    </div>
    <script>
      (() => {{
        const slides = Array.from(document.querySelectorAll('.slide'));
        const dots = Array.from(document.querySelectorAll('.dot'));
        let current = 0;
        const show = (index) => {{
          current = index;
          slides.forEach((slide, i) => {{
            slide.classList.toggle('active', i === current);
            slide.setAttribute('aria-hidden', i === current ? 'false' : 'true');
            dots[i].classList.toggle('active', i === current);
            dots[i].setAttribute('aria-pressed', i === current ? 'true' : 'false');
          }});
        }};
        slides.forEach((slide) => {{
          const image = slide.querySelector('.slide-image');
          image.addEventListener('error', () => slide.classList.add('slide-failed'));
          image.addEventListener('load', () => slide.classList.remove('slide-failed'));
          if (image.complete && image.naturalWidth === 0) slide.classList.add('slide-failed');
        }});
        dots.forEach((dot, i) => dot.addEventListener('click', () => show(i)));
        window.setInterval(() => show((current + 1) % slides.length), 4600);
      }})();
    </script>
    """,
    unsafe_allow_javascript=True,
)

st.markdown(
    """
    <section class="scope-card" style="margin: 1.2rem 0 1.5rem; padding: 1.5rem 1.7rem;">
      <div class="card-kicker">INTRODUCTION</div>
      <h2 style="margin:.35rem 0 .5rem; font-size:1.35rem;">A focused academic design workspace</h2>
      <p style="margin:0; max-width:1050px; line-height:1.65;">
        Steel Design Pro is an academic steel beam design automation project focused on simply supported,
        laterally restrained beams using hot-rolled ISMB sections. It provides design checks, candidate
        section selection and downloadable calculation reports.
      </p>
    </section>
    """,
    unsafe_allow_html=True,
)

st.markdown("### Project Team & Mentorship")
st.caption("Civil Engineering · Delhi Technological University")
team = st.columns(3, gap="medium")
developers = ["Pawan Kumar Jha", "Rahul Pal", "Nitin Verma"]
for column, name in zip(team, developers):
    with column:
        st.markdown(
            f"""
            <div class="workflow-card" style="min-height:118px; border-top:3px solid #168bdb;">
              <div class="card-kicker">DEVELOPED BY</div>
              <h3 style="font-size:1.08rem; margin-top:.65rem;">{name}</h3>
            </div>
            """,
            unsafe_allow_html=True,
        )
with st.container(border=True):
    guide, affiliation = st.columns([1, 1.4], gap="large")
    with guide:
        st.markdown(
            """
            <div style="padding:.35rem .25rem;">
              <div class="card-kicker">PROJECT GUIDE</div>
              <h3 style="margin:.4rem 0 0;">Prof. Alok Verma</h3>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with affiliation:
        st.markdown(
            """
            <div style="padding:.35rem .25rem;">
              <div class="card-kicker">DEPARTMENT</div><p style="margin:.3rem 0 .7rem;">Civil Engineering</p>
              <div class="card-kicker">INSTITUTION</div><p style="margin:.3rem 0 0;">Delhi Technological University</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("### Beam Workflow at a Glance")
workflow = st.columns(4, gap="medium")
steps = [
    ("01", "Define inputs", "Span, imposed UDL, steel grade and deflection limit"),
    ("02", "Select sections", "Search the reviewed ISMB 100–ISMB 600 section database"),
    ("03", "Run checks", "Demand, capacity, classification and deflection checks"),
    ("04", "Report result", "Recommended section, utilisation and calculation record"),
]
for column, (number, title, description) in zip(workflow, steps):
    with column:
        st.markdown(
            f"<div class='workflow-card'><div class='module-number'>{number}</div><h3>{title}</h3><p>{description}</p></div>",
            unsafe_allow_html=True,
        )

st.markdown("### Current Project Scope")
scope_columns = st.columns([1.25, 1, 1], gap="medium")
with scope_columns[0]:
    st.markdown(
        """
        <div class="scope-card">
            <div class="card-kicker">BEAM MODEL</div>
            <h3>Simply supported beam</h3>
            <p>Uniformly distributed imposed load with a laterally restrained compression flange.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with scope_columns[1]:
    st.markdown(
        """
        <div class="scope-card">
            <div class="card-kicker">SECTION RANGE</div>
            <h3>ISMB 100 to ISMB 600</h3>
            <p>Verified section properties are sourced from IS 808:2021, Table 1 – Medium Flange Beams.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with scope_columns[2]:
    st.markdown(
        """
        <div class="scope-card">
            <div class="card-kicker">STATUS</div>
            <h3>Preliminary workflow</h3>
            <p>Outcomes remain provisional when declared flange restraint is not independently verified.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("### Engineering Assurance Boundary")
st.warning(
    "ISMB 100–600 section properties are verified against IS 808:2021, Table 1 – Medium Flange Beams. "
    "The application's preliminary beam calculations use provisions attributed to IS 800:2007; this workflow "
    "is not a claim of complete IS 800:2007 compliance or certification."
)

left, right = st.columns([1, 1], gap="medium")
with left:
    st.markdown("#### Ready next")
    st.markdown("- Review remaining design-check limitations  \n- Validate calculation branches against authoritative worked examples  \n- Expand supported beam and loading cases")
with right:
    st.markdown("#### Open the primary workflow")
    st.page_link("pages/1_Beam_Design.py", label="Open Beam Design", icon=":material/arrow_forward:")

render_footer()

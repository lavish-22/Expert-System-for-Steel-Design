# Steel Design Pro

**IS 800:2007 Steel Design Automation System** — B.Tech final-year project foundation.

## Run locally

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Start the app: `streamlit run app.py`
4. Open the local URL shown by Streamlit, usually `http://localhost:8501`.

## Project layout

```text
Steel_Design_Pro/
├── app.py                 # Streamlit entry point and dashboard
├── ui.py                  # Shared presentation helpers
├── pages/                 # Streamlit navigation pages
├── calculations/          # Future verified engineering calculation services
├── data/                  # Material, section and project data
├── assets/                # Shared CSS and visual assets
├── reports/               # Future report templates and generated outputs
└── requirements.txt
```

## Current project scope

The current release focuses exclusively on simply supported, hot-rolled ISMB 100 to ISMB 600 beams subject to a uniformly distributed imposed load. The user must explicitly declare whether the compression flange is adequately restrained against lateral displacement and twist throughout the span. Only `Yes` permits the restrained checks; `No` stops final selection because LTB design is outside the current project scope. The workflow retains section classification, self-weight, factored loading, bending, shear and deflection checks, but it does not verify the restraint system or perform lateral-torsional buckling design.

The section database contains preliminary project-report properties. Calculations are blocked until the selected section record is independently marked `verified`; no code-compliant design claim is made by the application. The previous LTB calculation framework and database fields are preserved for a future verified implementation, but laterally unrestrained inputs are not exposed in this release.

Run `python -m unittest discover -v` to execute the database, restrained-beam, validation and regression tests.

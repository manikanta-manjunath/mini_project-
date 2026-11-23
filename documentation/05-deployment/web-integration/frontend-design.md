---
title: Frontend Design Work Brief
created: 2026-11-15
updated: 2026-11-15
tags: [frontend, design, implementation-brief]
sources: ["../../../README.md", "../../../src/models/krr.py", "../../../src/predict.py"]
status: draft
---

# Frontend Design Work Brief

## Purpose

Design and implement the user-facing interface for the battery recovery project. This brief assigns the frontend work. Another group member owns the API, model loading, database, and cloud deployment.

## Frontend scope

- Build the interface with HTML, CSS, and browser JavaScript.
- Provide a clear form for entering the input values required by a selected model.
- Submit the user's values to the backend API and display its response.
- Make the page usable on desktop and mobile screens, with clear labels, readable errors, and accessible controls.

Do not implement model inference, database connections, credentials, or cloud infrastructure in browser code.

## Recommended page sections

1. **Header:** Project name and a short description that the tool estimates recovery from battery leaching conditions.
2. **Model selection/status:** Show the available metal/model when supplied by the backend. If the service reports that no model is configured, show a clear unavailable state.
3. **Input form:** Render only the fields supported by the selected model. Put the unit in each visible label.
4. **Prediction action:** A prominent submit button, disabled while the request is in progress.
5. **Result panel:** Show predicted recovery as a percentage, selected metal/model version, and any warnings returned by the backend.
6. **Help and limitation text:** Explain input units and that results are estimates requiring experimental validation.

## Input-field guidance

The backend/model contract determines the required input fields. Candidate feature names in the current code include:

- Numeric: `temperature_C`, `reaction_time_min`, `acid_concentration_mol_L`, `h2o2_concentration_vol_pct`, `solid_to_liquid_ratio_g_L`.
- Categorical: `battery_chemistry`, `leachant_category`, `acid_name`, `canonical_smiles`.

The feature allowlist contains these inputs, but each model may use a different subset. Follow the selected model's schema and units. Do not invent numeric limits or convert units without documenting the conversion. Source: `src/models/krr.py`.

## API handoff

Coordinate the exact API contract with the backend owner. Proposed request:

```json
{
  "metal": "Li",
  "model_version": "selected-version",
  "inputs": {
    "temperature_C": 80,
    "reaction_time_min": 60
  }
}
```

Proposed response:

```json
{
  "prediction_id": "server-generated-id",
  "metal": "Li",
  "predicted_recovery_pct": 82.4,
  "model_version": "selected-version",
  "warnings": []
}
```

The example values are illustrative, not model results. Before finishing the interface, agree with the backend owner on the endpoint URL, schema discovery, validation errors, and behavior when no model is available. The existing command-line inference reads CSV and outputs predictions (`src/predict.py`).

## Interaction requirements

- Validate required entries and basic data types in the browser for usability; backend validation remains authoritative.
- Present field-specific validation messages where the API provides them.
- Show loading, success, no-model/unavailable, and general-error states.
- Do not show a prediction as a certainty or invent confidence intervals. Current inference clips values to 0–100 but does not estimate uncertainty or detect extrapolation (`src/models/krr.py`, `README.md`).
- Escape/render user-controlled values safely; do not inject them as raw HTML.

## Design and accessibility requirements

- Use semantic HTML, keyboard-accessible controls, visible focus states, and sufficient text/background contrast.
- Associate every input with a label and unit; do not rely on placeholder text as the only label.
- Keep the page responsive and avoid color-only error/status indicators.
- Use plain, understandable language appropriate for a student/research demo.

## Deliverables

- Frontend source files (for example, `index.html`, `styles.css`, and `app.js`) in the location agreed with the backend owner.
- A short note describing the API contract the frontend expects and any unresolved integration assumptions.
- A screenshot or brief walkthrough showing the form, loading state, validation/error state, and result state. Use sample values clearly marked as illustrative.

## Not included in this frontend assignment

- Selecting, training, or approving a production model.
- Creating API routes or loading model artifacts.
- Creating or managing PostgreSQL/SQLite databases.
- Configuring cloud services, secrets, authentication, or deployment.

Those pieces must be coordinated with the teammate responsible for backend/database work. The project has multiple exploratory model artifacts; model selection and release evidence remain separate decisions (`README.md`).

---
title: Web Integration Overview
created: 2026-11-15
updated: 2026-11-15
tags: [deployment, web-integration]
sources: ["../../../README.md", "../../../src/predict.py", "../../../src/models/krr.py", "../../../src/artifacts.py", "../../00-project/Development and Deployment Roadmap.md"]
status: draft
---

# Web Integration Overview

## Frontend prototype

The current static website prototype is in [`site/`](site/). From the repository root, run:

```bash
python -m http.server 8000
```

Then visit `http://localhost:8000/documentation/05-deployment/web-integration/site/`. Serving from the repository root keeps the links to project documentation available. The working title is set in [`site/site-config.js`](site/site-config.js) and can be replaced when the project title is confirmed. The prototype includes the project overview and exploratory model results; it does not call a prediction API or database yet. The hero image was created for this project. The layout follows the supplied Santalarch reference, using project content and original imagery.

The guides in this folder cover the browser interface, Python API and model service, and database and cloud storage:

- [Frontend guide](frontend.md) — HTML, CSS, and browser JavaScript form and result flow.
- [Backend guide](backend.md) — FastAPI API, model loading, validation, and cloud deployment.
- [Database guide](database.md) — PostgreSQL schema, cloud connection, and data handling.

## Recommended first version

Build the browser interface with HTML, CSS, and JavaScript. Use Python with FastAPI for the backend and managed PostgreSQL for prediction records. Store model artifacts in private object storage or package them with the backend release. The current model and preprocessing code use Python, scikit-learn, and `.joblib` artifacts (`src/predict.py`, `src/models/krr.py`, `src/artifacts.py`), so inference can stay in the existing runtime.

```text
Browser -- HTTPS JSON --> FastAPI -- loads --> private model artifact
                              |
                              +-------------> managed PostgreSQL
```

The browser communicates only with the API. It must not hold database credentials or connect to the database directly.

## Current project boundary

The inference path loads a trusted `.joblib` pipeline, selects its expected feature columns, predicts, and clips output to 0–100 (`src/predict.py`, `src/models/krr.py`). Follow the names and units in the selected artifact. Before releasing a model publicly or for production, choose a metal and artifact and record its training and validation evidence (`../../../README.md`, `../../00-project/Development and Deployment Roadmap.md`).

The example values in these guides are illustrative. No API, database, cloud resource, or deployment has been created yet.

## Proposed implementation sequence

1. Select the first model, target metal, dataset family, and input contract.
2. Implement backend validation and prediction endpoint.
3. Build the frontend form and connect it to the endpoint.
4. Add PostgreSQL persistence and migrations.
5. Compare API outputs against local predictions using the same model and inputs.
6. Deploy the API, managed database, and private artifact access; configure secrets and HTTPS.
7. Document backup, model update, and rollback procedures.

See the individual guides for details and open decisions.

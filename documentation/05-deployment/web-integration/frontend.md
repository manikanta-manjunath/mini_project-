---
title: Web Integration Frontend Guide
created: 2026-11-15
updated: 2026-11-15
tags: [frontend, html, javascript]
sources: ["../../../src/models/krr.py", "../../../README.md"]
status: draft
---

# Frontend Guide

## Stack and files

Use plain HTML, CSS, and browser JavaScript for the first version. Suggested static files:

```text
web/static/
  index.html
  styles.css
  app.js
```

Serve these files from FastAPI initially so the browser and API share one origin. A separate static hosting service can be added later.

## Form fields

Build the form from the reviewed model's feature manifest. Each input should have a clear label and unit, such as `Temperature (°C)`. Use number controls for numeric features and dropdowns for categorical features. The repository's candidate feature names include `temperature_C`, `reaction_time_min`, `acid_concentration_mol_L`, `h2o2_concentration_vol_pct`, `solid_to_liquid_ratio_g_L`, `battery_chemistry`, `leachant_category`, and `acid_name` (`src/models/krr.py`). The selected artifact determines which of these are required and their units.

Do not invent acceptable numeric bounds: establish them from the training data and domain review. Never send target values, post-leach measurements, or arbitrary user-supplied feature names as model inputs.

## Submit to the backend

Send a JSON request to `POST /api/v1/predictions`:

```javascript
const response = await fetch("/api/v1/predictions", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    metal: "Li",
    model_version: "rf-li-2026-11-15",
    inputs: {
      temperature_C: 80,
      reaction_time_min: 60,
      acid_concentration_mol_L: 2.0,
      acid_name: "HCl"
    }
  })
});
```

The field values and model version are placeholders. The API should return a server-generated prediction ID, the metal, estimated recovery percentage, model version, and any warnings. A value such as `82.4` is only an example, not a project result.

## User experience

1. Display the selected metal and model version.
2. Require the model's expected fields and catch blank or non-numeric values.
3. Show a loading state while the request is running.
4. Display field-level validation errors for rejected input and a general message for service errors.
5. Present the result as an estimated recovery percentage, with model version and backend warnings.
6. Explain that the estimate requires experimental validation before operational use.

Do not present unsupported confidence intervals or claim that the current model detects out-of-domain inputs. The current inference helper clips output but does not estimate uncertainty or detect extrapolation (`README.md`, `src/models/krr.py`).

## Frontend security

Do not put database credentials, object-storage credentials, or model files in browser code. Do not render user-provided strings as raw HTML. Use HTTPS in cloud deployment and let the backend enforce all validation; browser checks are for usability, not the security boundary.

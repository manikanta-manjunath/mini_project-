---
title: "Chapter 4 System Requirements Specifications"
created: 2026-11-15
updated: 2026-11-15
tags: [student-guide, battery-recovery]
sources:
  - "mini-project_synopsis.docx, Sections 4.1\u20134.2"
  - "REVIEW-1.pptx, slide 12"
  - "../../requirements.txt"
  - "../../README.md"
status: documented
---

# Chapter 4 System Requirements Specifications

## 4.1 Hardware requirements

The synopsis proposes an Intel Core i5 or equivalent, 8 GB RAM minimum with 16 GB recommended, and 20 GB free storage. These are planning figures. Kernel methods and multiple grouped runs can increase memory or run time. The basic Python workflow is CPU-based. Use a display for charts and network access for dependency installation and research sources. [Synopsis, Section 4.1](07-references.md#project-materials) · [Repository setup](../../README.md)

| Laboratory capability | Role in the proposed work |
|---|---|
| Analytical balance and suitable glassware | Document feed and reagent quantities according to the approved procedure. |
| Heating, stirring, and temperature measurement | Maintain and record the study’s conditions. |
| Filtration and pH measurement | Separate liquid from solids and record pH when required by the protocol. |
| Metal assay instrumentation, such as ICP-OES or AAS | Measure target-metal concentrations with a documented analytical method. |
| Fume hood, approved handling facilities, and PPE | Support supervised laboratory work under the institution’s approved procedure. |

The final equipment, sample handling, and analytical methods depend on the institution and the approved study protocol. [Synopsis, Section 4.1.B](07-references.md#project-materials)

## 4.2 Software requirements

| Tool | Role |
|---|---|
| Python and a compatible 64-bit operating system | Run the repository’s scripts from an isolated environment. |
| pandas and NumPy | Validate tables and work with numerical arrays. |
| scikit-learn and SciPy | Build preprocessing pipelines and regressors and calculate evaluation results. |
| Matplotlib | Produce diagnostic plots. |
| Joblib | Save trained models and load trusted pipeline files. |
| VS Code or Jupyter | Optional environments for development and exploratory work. |
| SHAP, XGBoost, GA/NSGA-II libraries, Streamlit, TensorFlow/Keras, or Seaborn | Options from the proposal. Add only what your follow-up implementation uses. The current ANN uses scikit-learn. |

[Current dependency file](../../requirements.txt) · [ANN builder](../../src/models/ann.py) · [Synopsis, Section 4.2](07-references.md#project-materials)

### Set up the project

Run these commands from the repository root. After creating the virtual environment, activate it for your shell, then use its Python and pip.

```bash
python -m venv .venv
# Linux or macOS
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.prepare_experiments --help
python -m src.train --help
python -m src.predict --help
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1` or use `.venv\Scripts\python.exe` directly. Keep a record of Python and dependency versions alongside the run settings. The repository excludes local inputs under `data/` and outputs under `artifacts/`. Obtain the reviewed inputs from their source or the project team before running preparation and fitting. [Repository instructions](../../README.md) · [Ignore rules](../../.gitignore)

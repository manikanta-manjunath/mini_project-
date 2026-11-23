const datasetResults = {
  paper01: {
    note: "907 prepared rows · 266 held-out labels per metal · Feed-composition groups are proxies",
    rows: [
      ["Li", "Random Forest", "15.77", "52.6%", 52.6],
      ["Co", "Random Forest", "14.44", "48.1%", 48.1],
      ["Ni", "Random Forest", "13.46", "48.5%", 48.5],
      ["Mn", "Random Forest", "13.30", "46.2%", 46.2]
    ]
  },
  paper18: {
    note: "4,315 measured outcomes · 274 held-out labels per metal · Citation blocks are inferred",
    rows: [
      ["Li", "ANN", "20.43", "21.9%", 21.9],
      ["Co", "KRR", "19.00", "16.8%", 16.8],
      ["Ni", "ANN", "22.37", "23.4%", 23.4],
      ["Mn", "SVR", "17.95", "36.1%", 36.1]
    ]
  }
};

const setSiteTitle = () => {
  const title = window.SITE_CONFIG?.title || "Battery Recovery Lab";
  document.title = `${title} | Metal recovery research`;
  document.querySelectorAll("[data-site-title]").forEach((node) => {
    node.textContent = title;
  });
  document.querySelector(".site-header .wordmark")?.setAttribute("aria-label", `${title} home`);
};

const renderResults = (dataset) => {
  const selected = datasetResults[dataset] || datasetResults.paper01;
  const body = document.querySelector("#results-body");
  body.innerHTML = selected.rows.map(([metal, model, mae, rate, value]) => `
    <tr>
      <th scope="row"><span class="metal-mark">${metal}</span></th>
      <td>${model}</td>
      <td class="numeric">${mae}</td>
      <td><div class="rate-cell"><span class="rate-track"><i style="width:${value}%"></i></span><span class="numeric">${rate}</span></div></td>
    </tr>`).join("");
  document.querySelector("#results-note").textContent = selected.note;
};

setSiteTitle();
renderResults("paper01");

document.querySelectorAll(".result-tab").forEach((button) => {
  const selectTab = (selected) => {
    document.querySelectorAll(".result-tab").forEach((tab) => {
      const active = tab === selected;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
    });
    document.querySelector("#results-content").setAttribute("aria-labelledby", selected.id);
    renderResults(selected.dataset.dataset);
  };
  button.addEventListener("click", () => selectTab(button));
  button.addEventListener("keydown", (event) => {
    const tabs = [...document.querySelectorAll(".result-tab")];
    const index = tabs.indexOf(button);
    const next = event.key === "ArrowRight" ? (index + 1) % tabs.length : event.key === "ArrowLeft" ? (index - 1 + tabs.length) % tabs.length : event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 : -1;
    if (next >= 0) {
      event.preventDefault();
      tabs[next].focus();
      selectTab(tabs[next]);
    }
  });
});

const scopeCopy = {
  data: {
    index: "01 / Work area",
    title: "Start with the record",
    text: "Review units, target definitions, feed chemistry, source provenance, and experiment grouping before training. Keep incompatible studies separate.",
    link: "../../../01-data/Data%20and%20Targets.md",
    label: "Data and targets"
  },
  models: {
    index: "02 / Work area",
    title: "Compare like with like",
    text: "Evaluate five regressors and a median baseline on the same held-out groups within each source-specific dataset.",
    link: "../../../02-modeling/Model%20Comparison%20Plan.md",
    label: "Model comparison plan"
  },
  evaluation: {
    index: "03 / Work area",
    title: "Keep uncertainty visible",
    text: "Read MAE, RMSE, R², and within-tolerance rates by metal. Current proxy groups are exploratory and do not establish independent batches.",
    link: "../../../02-modeling/Model%20Evaluation%20Plan.md",
    label: "Evaluation plan"
  },
  web: {
    index: "04 / Work area",
    title: "Connect the interface in stages",
    text: "The frontend, API, and database have separate briefs. This static page shows the intended direction; it does not run model inference.",
    link: "../README.md",
    label: "Web integration guides"
  }
};

document.querySelectorAll(".scope-tab").forEach((button) => {
  const selectTab = (selected) => {
    document.querySelectorAll(".scope-tab").forEach((tab) => {
      const active = tab === selected;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
    });
    const content = scopeCopy[selected.dataset.scope];
    const panel = document.querySelector(".scope-content");
    panel.setAttribute("aria-labelledby", selected.id);
    panel.querySelector(".scope-index").textContent = content.index;
    panel.querySelector("h3").textContent = content.title;
    panel.querySelector(".scope-copy").textContent = content.text;
    const link = panel.querySelector(".under-link");
    link.href = content.link;
    link.innerHTML = `${content.label} <span aria-hidden="true">↗</span>`;
  };
  button.addEventListener("click", () => selectTab(button));
  button.addEventListener("keydown", (event) => {
    const tabs = [...document.querySelectorAll(".scope-tab")];
    const index = tabs.indexOf(button);
    const next = event.key === "ArrowRight" ? (index + 1) % tabs.length : event.key === "ArrowLeft" ? (index - 1 + tabs.length) % tabs.length : event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 : -1;
    if (next >= 0) {
      event.preventDefault();
      tabs[next].focus();
      selectTab(tabs[next]);
    }
  });
});

const menuButton = document.querySelector(".menu-toggle");
const mobileNav = document.querySelector(".mobile-nav");
menuButton.addEventListener("click", () => {
  const open = menuButton.getAttribute("aria-expanded") !== "true";
  menuButton.setAttribute("aria-expanded", String(open));
  menuButton.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
  mobileNav.hidden = !open;
});
mobileNav.querySelectorAll("a").forEach((link) => {
  link.addEventListener("click", () => {
    mobileNav.hidden = true;
    menuButton.setAttribute("aria-expanded", "false");
    menuButton.setAttribute("aria-label", "Open navigation");
  });
});

document.querySelectorAll(".process-item").forEach((item) => {
  item.addEventListener("toggle", () => {
    item.querySelector(".summary-icon").textContent = item.open ? "−" : "+";
  });
});

/* ==========================================================================
   Prediction Lab Interactive Controller (Web Integration)
   ========================================================================== */
const initPredictionLab = () => {
  const apiBase = window.SITE_CONFIG?.apiPrefix || "/api/v1";
  let activeMetal = "Li";
  let registeredModels = [];

  const defaultModels = {
    Li: "rf-li-2026-11-15",
    Co: "krr-co-v1",
    Ni: "krr-ni-v1",
    Mn: "krr-mn-v1"
  };

  const modelSelect = document.getElementById("input-model-version");
  const predictionForm = document.getElementById("prediction-form");
  const statusIndicator = document.getElementById("status-indicator");
  const generalError = document.getElementById("general-error");
  const submitBtn = document.getElementById("btn-submit-prediction");
  const btnText = document.getElementById("btn-text");

  const recoveryVal = document.getElementById("result-recovery-val");
  const meterFill = document.getElementById("result-meter-fill");
  const statusBadge = document.getElementById("result-status-badge");
  const resultTimestamp = document.getElementById("result-timestamp");
  const resultMetal = document.getElementById("result-metal-val");
  const resultModel = document.getElementById("result-model-val");
  const resultId = document.getElementById("result-id-val");
  const warningsPanel = document.getElementById("result-warnings-panel");
  const historyTableBody = document.getElementById("history-table-body");
  const refreshHistoryBtn = document.getElementById("btn-refresh-history");

  const updateModelDropdown = () => {
    if (!modelSelect) return;
    modelSelect.innerHTML = "";

    const filtered = registeredModels.filter((m) => m.metal === activeMetal);
    if (filtered.length > 0) {
      filtered.forEach((m) => {
        const opt = document.createElement("option");
        opt.value = m.model_version;
        opt.textContent = `${m.model_version} (${m.algorithm})`;
        modelSelect.appendChild(opt);
      });
    } else {
      const defaultVer = defaultModels[activeMetal] || `krr-${activeMetal.toLowerCase()}-v1`;
      const opt = document.createElement("option");
      opt.value = defaultVer;
      opt.textContent = `${defaultVer} (Pre-calibrated)`;
      modelSelect.appendChild(opt);
    }
  };

  const fetchModels = async () => {
    try {
      const res = await fetch(`${apiBase}/models`);
      if (res.ok) {
        registeredModels = await res.json();
      }
    } catch (err) {
      console.warn("Backend API not reachable at runtime or offline; using local defaults.", err);
    } finally {
      updateModelDropdown();
    }
  };

  const fetchHistory = async () => {
    if (!historyTableBody) return;
    try {
      const res = await fetch(`${apiBase}/predictions?limit=6`);
      if (res.ok) {
        const records = await res.json();
        if (records.length === 0) {
          historyTableBody.innerHTML = `<tr><td colspan="4" class="empty-state">No predictions recorded yet in this session.</td></tr>`;
          return;
        }
        historyTableBody.innerHTML = records.map((r) => {
          const inp = r.inputs || {};
          const timeStr = r.created_at ? new Date(r.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : "Just now";
          const acid = inp.acid_name || "Acid";
          const temp = inp.temperature_C !== undefined ? `${inp.temperature_C}°C` : "";
          return `
            <tr>
              <td><span class="metal-mark">${r.metal}</span></td>
              <td>${acid} ${temp ? '· ' + temp : ''}</td>
              <td class="numeric" style="color:var(--accent-light); font-weight:600;">${r.predicted_recovery_pct.toFixed(1)}%</td>
              <td style="color:var(--muted);">${timeStr}</td>
            </tr>
          `;
        }).join("");
      }
    } catch (err) {
      console.warn("Could not query prediction history from database:", err);
    }
  };

  // Metal selection tabs
  document.querySelectorAll(".metal-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".metal-tab").forEach((t) => t.classList.remove("is-active"));
      tab.classList.add("is-active");
      activeMetal = tab.dataset.metal || "Li";
      updateModelDropdown();
    });
  });

  // History refresh button
  if (refreshHistoryBtn) {
    refreshHistoryBtn.addEventListener("click", () => fetchHistory());
  }

  // Clear errors helper
  const clearErrors = () => {
    if (generalError) {
      generalError.hidden = true;
      generalError.textContent = "";
    }
    document.querySelectorAll(".field-error").forEach((el) => {
      el.textContent = "";
    });
    document.querySelectorAll(".form-control").forEach((el) => {
      el.classList.remove("is-invalid");
    });
  };

  // Handle Form Submission
  if (predictionForm) {
    predictionForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      clearErrors();

      // Read form data
      const formData = new FormData(predictionForm);
      const selectedModel = formData.get("model_version") || defaultModels[activeMetal];
      const temperature = parseFloat(formData.get("temperature_C"));
      const reactionTime = parseFloat(formData.get("reaction_time_min"));
      const acidConc = parseFloat(formData.get("acid_concentration_mol_L"));
      const acidName = formData.get("acid_name") || "HCl";
      const h2o2 = parseFloat(formData.get("h2o2_concentration_vol_pct") || "0");
      const slRatio = parseFloat(formData.get("solid_to_liquid_ratio_g_L") || "50");
      const chemistry = formData.get("battery_chemistry") || "NMC";

      // Client-side quick range checks
      let hasClientError = false;
      const checkRange = (val, min, max, fieldId, name) => {
        if (isNaN(val) || val < min || val > max) {
          const errEl = document.getElementById(`error-${fieldId}`);
          if (errEl) errEl.textContent = `${name} must be between ${min} and ${max}.`;
          const inputEl = document.getElementById(`input-${fieldId.replace(/_/g, "-")}`);
          if (inputEl) inputEl.classList.add("is-invalid");
          hasClientError = true;
        }
      };

      checkRange(temperature, 20.0, 100.0, "temperature_C", "Temperature");
      checkRange(reactionTime, 10.0, 300.0, "reaction_time_min", "Reaction Time");
      checkRange(acidConc, 0.2, 5.0, "acid_concentration_mol_L", "Acid Concentration");
      checkRange(h2o2, 0.0, 10.0, "h2o2_concentration_vol_pct", "H₂O₂ Concentration");
      checkRange(slRatio, 5.0, 150.0, "solid_to_liquid_ratio_g_L", "Solid-to-Liquid Ratio");

      if (hasClientError) {
        return;
      }

      // Prepare request payload matching backend schemas
      const payload = {
        metal: activeMetal,
        model_version: selectedModel,
        inputs: {
          temperature_C: temperature,
          reaction_time_min: reactionTime,
          acid_concentration_mol_L: acidConc,
          acid_name: acidName,
          h2o2_concentration_vol_pct: h2o2,
          solid_to_liquid_ratio_g_L: slRatio,
          battery_chemistry: chemistry
        }
      };

      // Set loading UI state
      if (submitBtn) submitBtn.disabled = true;
      if (btnText) btnText.textContent = "Calculating...";
      if (statusIndicator) {
        statusIndicator.className = "status-indicator loading";
        statusIndicator.textContent = "Running model pipeline...";
      }

      try {
        const response = await fetch(`${apiBase}/predictions`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Request-ID": `web-ui-${Date.now()}`
          },
          body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (response.ok) {
          // Prediction succeeded
          const pct = Number(data.predicted_recovery_pct);
          if (recoveryVal) recoveryVal.textContent = pct.toFixed(1);
          if (meterFill) meterFill.style.width = `${Math.min(100, Math.max(0, pct))}%`;

          if (statusBadge) {
            statusBadge.className = "result-status-badge success";
            statusBadge.textContent = "Prediction Complete";
          }
          if (resultTimestamp) {
            resultTimestamp.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
          }
          if (resultMetal) resultMetal.textContent = data.metal;
          if (resultModel) resultModel.textContent = data.model_version;
          if (resultId) resultId.textContent = data.prediction_id;

          // Warnings display
          if (warningsPanel) {
            if (data.warnings && data.warnings.length > 0) {
              warningsPanel.hidden = false;
              warningsPanel.innerHTML = `<strong>Model Warnings:</strong><br>${data.warnings.join("<br>")}`;
            } else {
              warningsPanel.hidden = true;
              warningsPanel.innerHTML = "";
            }
          }

          if (statusIndicator) {
            statusIndicator.className = "status-indicator";
            statusIndicator.textContent = "Saved to database.";
          }

          // Refresh prediction history
          fetchHistory();
        } else {
          // Handle error response (422, 404, 500)
          const errEnvelope = data.error || {};
          const msg = errEnvelope.message || data.detail || "Prediction request could not be processed.";
          if (generalError) {
            generalError.hidden = false;
            generalError.textContent = `Error: ${msg}`;
          }

          // Highlight any field-level issues
          if (Array.isArray(errEnvelope.details)) {
            errEnvelope.details.forEach((issue) => {
              const fieldName = issue.field?.replace(/^inputs\./, "");
              const errEl = document.getElementById(`error-${fieldName}`);
              if (errEl) errEl.textContent = issue.issue || "Invalid value";
            });
          }

          if (statusIndicator) {
            statusIndicator.className = "status-indicator";
            statusIndicator.textContent = "Failed.";
          }
        }
      } catch (networkErr) {
        if (generalError) {
          generalError.hidden = false;
          generalError.textContent = `Network / Service error: Unable to connect to ${apiBase}/predictions. Make sure the backend server is running.`;
        }
        if (statusIndicator) {
          statusIndicator.className = "status-indicator";
          statusIndicator.textContent = "Connection offline.";
        }
      } finally {
        if (submitBtn) submitBtn.disabled = false;
        if (btnText) btnText.textContent = "Run Recovery Prediction";
      }
    });
  }

  // Initial load
  fetchModels();
  fetchHistory();
};

// Initialize Prediction Lab when DOM is ready
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initPredictionLab);
} else {
  initPredictionLab();
}


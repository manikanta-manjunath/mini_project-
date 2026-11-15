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

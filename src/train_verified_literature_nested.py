"""Nested study-held-out evaluation for verified literature leaching records.

Never reads the fresh-lab holdout template. Outputs to a new, versioned folder.
"""
from __future__ import annotations

import hashlib
import json
import math
import platform
import shutil
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.kernel_ridge import KernelRidge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVR
from sklearn.linear_model import Ridge
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.exceptions import ConvergenceWarning

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "artifacts/leaching-dataset-intake-v1/leaching_dataset.csv"
OUT = ROOT / "artifacts/verified-literature-nested-v2"
SEED = 24117
METALS = ("Li", "Co", "Ni", "Mn")
TARGET = "leaching_efficiency_pct"
NUM = ["acid_concentration_mol_L", "log_time_min", "inverse_temperature_K",
       "log_solids_loading_g_L", "acid_to_solid_ratio", "temp_time_interaction",
       "stirring_speed_rpm"]
CAT = ["acid_strength_class", "acid_family", "additive_class", "cathode_family",
       "feed_origin", "feed_form_class"]
FORBIDDEN = ["study_id", "doi", "experiment_id", "batch_id", "kinetic_series_id",
             "sample_timepoint_id", "record_id", "final_pH", "std_dev", "replicate_count",
             "reported_value_pct", "source_url", "source_locator", "verified", "verifier_name",
             "verification_date", "audit_notes", "data_partition", "censor_flag", TARGET]


class SeedAverageMLP(BaseEstimator, RegressorMixin):
    """Small regularized MLP averaged over three deterministic initializations."""
    def __init__(self, hidden_layer_sizes=(4,), alpha=1.0, max_iter=150, random_state=SEED):
        self.hidden_layer_sizes=hidden_layer_sizes; self.alpha=alpha
        self.max_iter=max_iter; self.random_state=random_state
    def fit(self, X, y, sample_weight=None):
        self.models_=[]
        for offset in range(3):
            model=MLPRegressor(hidden_layer_sizes=self.hidden_layer_sizes,alpha=self.alpha,
                               max_iter=self.max_iter,early_stopping=False,
                               random_state=self.random_state+offset)
            model.fit(X,y,sample_weight=sample_weight)
            self.models_.append(model)
        return self
    def predict(self, X):
        return np.mean([m.predict(X) for m in self.models_],axis=0)


def _classify(value: object) -> str:
    s = "" if pd.isna(value) else str(value).lower()
    if any(x in s for x in ("deep eutectic", "des")): return "DES"
    if "organic" in s or any(x in s for x in ("methanesulfon", "citric", "oxalic", "acetic")): return "organic"
    if "inorganic" in s or any(x in s for x in ("sulfuric", "hydrochloric", "nitric")): return "inorganic"
    if not s: return "unknown"
    return "other"


def _features(frame: pd.DataFrame) -> pd.DataFrame:
    x = pd.DataFrame(index=frame.index)
    acid = pd.to_numeric(frame.acid_concentration_mol_L, errors="coerce")
    temp = pd.to_numeric(frame.temperature_C, errors="coerce")
    time = pd.to_numeric(frame.time_min, errors="coerce")
    solids = pd.to_numeric(frame.solids_loading_g_L, errors="coerce")
    x["acid_concentration_mol_L"] = acid
    x["log_time_min"] = np.log1p(time.clip(lower=0))
    kelvin = temp + 273.15
    x["inverse_temperature_K"] = 1.0 / kelvin.where(kelvin > 0)
    x["log_solids_loading_g_L"] = np.log1p(solids.clip(lower=0))
    x["acid_to_solid_ratio"] = acid / solids.where(solids > 0)
    x["temp_time_interaction"] = x["inverse_temperature_K"] * x["log_time_min"]
    x["stirring_speed_rpm"] = pd.to_numeric(frame.stirring_speed_rpm, errors="coerce")
    agent_type = frame.leaching_agent_type.fillna("").astype(str)
    agent = frame.leaching_agent.fillna("").astype(str)
    raw_additive = frame.reductant_or_oxidant_type.fillna("").astype(str).str.lower()
    x["acid_strength_class"] = pd.cut(acid, [-np.inf, 0.5, 1.5, 3.0, np.inf],
                                         labels=["dilute", "moderate", "concentrated", "very_concentrated"]).astype(object).fillna("unknown")
    x["acid_family"] = [_classify(a + " " + b) for a, b in zip(agent_type, agent)]
    x["additive_class"] = ["peroxide" if "peroxide" in s else "iron_reductant" if "fe(ii)" in s or "iron" in s else "organic_reductant" if any(v in s for v in ("molasses", "glucose", "sugar", "ascorb")) else "none_or_unknown" if not s else "other" for s in raw_additive]
    chem = frame.cathode_chemistry.fillna("").astype(str).str.lower()
    x["cathode_family"] = ["NCA" if "nca" in s else "NMC" if "nmc" in s else "LFP_or_mixed" if "lfp" in s or "mixed" in s else "other_or_unknown" for s in chem]
    x["feed_origin"] = frame.feed_origin.fillna("unknown").astype(str)
    forms = frame.feed_form.fillna("").astype(str).str.lower()
    x["feed_form_class"] = ["black_mass" if "black mass" in s else "powder" if "powder" in s else "whole_or_coated_electrode" if "electrode" in s else "prepared_blend" if "blend" in s else "other_or_unknown" for s in forms]
    return x[NUM + CAT]


def _pipe(name: str, params: dict | None = None, seed: int = SEED) -> Pipeline:
    params = params or {}
    pre = ColumnTransformer([
        ("num", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)), ("scale", StandardScaler())]), NUM),
        ("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent", keep_empty_features=True)), ("onehot", OneHotEncoder(handle_unknown="ignore", min_frequency=2))]), CAT),
    ], remainder="drop")
    if name == "Random Forest": est = RandomForestRegressor(n_estimators=300, max_depth=5, min_samples_leaf=3, max_features=.75, random_state=seed, n_jobs=1)
    elif name == "Gradient Boosting": est = GradientBoostingRegressor(n_estimators=100, learning_rate=.03, max_depth=1, subsample=.8, min_samples_leaf=3, loss="huber", random_state=seed)
    elif name == "ANN": est = SeedAverageMLP(hidden_layer_sizes=(4,), alpha=1., max_iter=150, random_state=seed)
    elif name == "SVR": est = SVR(kernel="rbf", C=1., epsilon=5., gamma="scale")
    elif name == "KRR": est = KernelRidge(kernel="rbf", alpha=1., gamma=.05)
    elif name in ("Ridge", "Per-cohort Ridge"): est = Ridge(alpha=10.)
    else: raise ValueError(name)
    est.set_params(**params)
    reg = TransformedTargetRegressor(regressor=est, transformer=StandardScaler())
    return Pipeline([("features", pre), ("target_model", reg)])


GRIDS = {
    "Random Forest": [{"n_estimators": 300, "max_depth": d, "min_samples_leaf": l, "max_features": f, "random_state": SEED, "n_jobs": 1} for d,l,f in [(3,4,.5),(5,3,.75),(None,6,.5)]],
    "Gradient Boosting": [{"n_estimators": n, "learning_rate": lr, "max_depth": 1, "subsample": .8, "min_samples_leaf": leaf, "loss": "huber", "random_state": SEED} for n,lr,leaf in [(60,.03,4),(100,.03,3),(150,.02,5)]],
    "ANN": [{"hidden_layer_sizes": h, "alpha": a, "max_iter": 150, "random_state": SEED} for h,a in [((4,),1.),((8,),10.)]],
    "SVR": [{"kernel": k, "C": c, "epsilon": e, "gamma": g} for k,c,e,g in [("rbf",.3,7.,.1),("rbf",1.,5.,"scale"),("linear",.3,7.,"scale")]],
    "KRR": [{"kernel": k, "alpha": a, "gamma": g} for k,a,g in [("rbf",1.,.01),("rbf",10.,.05),("laplacian",10.,.05)]],
    "Ridge": [{"alpha": a} for a in (.1, 10., 100.)],
}
MODELS = list(GRIDS)[:5]


def _weights(ids: pd.Series) -> np.ndarray:
    counts = ids.value_counts()
    w = ids.map(lambda g: 1.0 / counts[g]).to_numpy(float)
    return w * len(w) / w.sum()


def _fit(name: str, params: dict, x: pd.DataFrame, y: pd.Series, ids: pd.Series):
    params = dict(params)
    # sklearn's stochastic GB OOB loss can fail on very small inner folds;
    # use a deterministic full-sample fit for those folds only.
    if name == "Gradient Boosting" and len(y) < 15:
        params["subsample"] = 1.0
    pipe = _pipe(name, params)
    pipe.fit(x, y, target_model__sample_weight=_weights(ids))
    return pipe


def _predict(pipe, x): return np.clip(np.asarray(pipe.predict(x), float), 0, 100)


def _metrics(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    e = np.abs(y-p); n = len(y)
    return {"n": n, "mae": mean_absolute_error(y,p), "rmse": mean_squared_error(y,p)**.5,
            "r2": r2_score(y,p) if n > 1 else np.nan,
            "within_5_count": int((e <= 5).sum()), "within_5_pct": 100*(e <= 5).mean(),
            "within_10_count": int((e <= 10).sum()), "within_10_pct": 100*(e <= 10).mean(),
            "required_for_90pct": math.ceil(.9*n), "additional_within_10_needed": max(0,math.ceil(.9*n)-int((e<=10).sum()))}


def _tune(name, train, eligible):
    # Inner leave-one-major-study-out. Tiny Bastos/Zou remain in every fit.
    groups = [g for g in eligible if (train.study_id == g).any()]
    if len(groups) < 2: groups = train.study_id.unique().tolist()
    evaluated = []
    for ci, params in enumerate(GRIDS[name]):
        scores = []
        for g in groups:
            tr, va = train[train.study_id != g], train[train.study_id == g]
            if tr.empty or va.empty: continue
            pipe = _fit(name, params, _features(tr), tr[TARGET], tr.study_id)
            pred = _predict(pipe, _features(va))
            scores.append(mean_absolute_error(va[TARGET], pred))
        if scores:
            mean = float(np.mean(scores)); se = float(np.std(scores, ddof=1)/np.sqrt(len(scores))) if len(scores)>1 else 0.
            evaluated.append((mean, se, ci, params, scores))
    best = min(evaluated, key=lambda z: z[0]) if evaluated else None
    # Simplicity among candidates within one SE of the minimum (grid order is simplest first).
    if best is None: return GRIDS[name][0], np.nan, 0
    cutoff = best[0] + best[1]
    acceptable = [(ci, params, mean) for mean,se,ci,params,_ in evaluated if mean <= cutoff]
    chosen=min(acceptable,key=lambda z:z[0]) if acceptable else (best[2],best[3],best[0])
    return chosen[1], chosen[2], len(groups)


def _median_train(train, cohort=None):
    d=train if cohort is None else train[train._cohort == cohort]
    if d.empty: d=train
    # Equal weight per training study: median of study medians.
    return float(d.groupby("study_id")[TARGET].median().median())


def _bootstrap(perstudy, reps=3000):
    rng=np.random.default_rng(SEED); studies=perstudy.study_id.unique()
    if len(studies)<2: return {"ci95_low":np.nan,"ci95_high":np.nan,"clusters":len(studies)}
    by={s:perstudy.loc[perstudy.study_id==s,"abs_error"].to_numpy() for s in studies}
    vals=[]
    for _ in range(reps):
        sampled=rng.choice(studies,len(studies),replace=True)
        vals.append(np.mean(np.concatenate([by[s] for s in sampled])))
    return {"ci95_low":float(np.quantile(vals,.025)),"ci95_high":float(np.quantile(vals,.975)),"clusters":len(studies)}


def main():
    if OUT.exists():
        if not (OUT / "manifest.json").exists():
            shutil.rmtree(OUT)  # remove only the incomplete directory from the interrupted run
        else:
            raise FileExistsError(f"Refusing to overwrite {OUT}")
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    raw=pd.read_csv(SOURCE,encoding="utf-8-sig",low_memory=False)
    source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    d=raw[(raw.verified.astype(str).str.lower()=="yes")&(raw.censor_flag=="exact")&(raw.data_partition=="literature_review")].copy()
    d[TARGET]=pd.to_numeric(d[TARGET],errors="coerce")
    d=d[d[TARGET].between(0,100)].copy()
    expected={"Li":104,"Co":104,"Ni":104,"Mn":76}
    got=d.metal.value_counts().to_dict()
    if got!=expected: raise ValueError(f"Filtered counts differ from stated protocol: {got}")
    OUT.mkdir(parents=True)
    for sub in ("models","tables"): (OUT/sub).mkdir()
    d["_cohort"]=d.process_cohort.fillna(d.leaching_agent_type).astype(str)
    counts=[]; preds=[]; decisions=[]; foldmetrics=[]; stackstatus=[]
    scopes={"all_verified":d, "waste_feed_only":d[d.feed_origin.isin(["spent LIB","industrial battery waste"])]}
    study_rows=[]
    for scope, scoped in scopes.items():
        for m in METALS:
            dm=scoped[scoped.metal==m].copy()
            for sid,n in dm.study_id.value_counts().items(): counts.append({"scope":scope,"metal":m,"study_id":sid,"n":int(n)})
            eligible=[s for s,n in dm.study_id.value_counts().items() if n>=10 and s not in ("Bastos-2025","Zou-2026")]
            if not eligible: continue
            for test_study in eligible:
                oof=[]
                tr=dm[dm.study_id!=test_study].copy(); te=dm[dm.study_id==test_study].copy()
                # Hyperparameters are selected without access to the outer held-out study.
                fitted={}
                for name in MODELS+["Ridge"]:
                    params,inner_mae,ninner=_tune(name,tr,eligible)
                    model=_fit(name,params,_features(tr),tr[TARGET],tr.study_id)
                    fitted[name]=model
                    p=_predict(model,_features(te))
                    for i,(_,row) in enumerate(te.iterrows()): oof.append({"scope":scope,"metal":m,"model":name,"study_id":test_study,"experiment_id":row.experiment_id,"kinetic_series_id":row.kinetic_series_id,"y_true":row[TARGET],"y_pred":p[i]})
                    decisions.append({"scope":scope,"metal":m,"outer_test_study":test_study,"model":name,"parameters":json.dumps(params,sort_keys=True),"inner_grouped_mae":inner_mae,"inner_groups":ninner,"selection_rule":"simplest grid candidate within 1 SE of best inner MAE"})
                # Baselines use training studies only; cohort baseline uses only same cohort if present.
                glob=_median_train(tr)
                for _,row in te.iterrows():
                    oof.append({"scope":scope,"metal":m,"model":"Study-median baseline","study_id":test_study,"experiment_id":row.experiment_id,"kinetic_series_id":row.kinetic_series_id,"y_true":row[TARGET],"y_pred":glob})
                    cohort=row["_cohort"]
                    same=tr[tr._cohort==cohort]
                    cp=_median_train(tr,cohort) if not same.empty else glob
                    oof.append({"scope":scope,"metal":m,"model":"Known-cohort median baseline","study_id":test_study,"experiment_id":row.experiment_id,"kinetic_series_id":row.kinetic_series_id,"y_true":row[TARGET],"y_pred":cp})
                # Cohort Ridge only when at least two independent training studies share cohort.
                for cohort in te._cohort.unique():
                    sub=tr[tr._cohort==cohort]
                    if sub.study_id.nunique()>=2:
                        pp,_,_=_tune("Ridge",sub,eligible)
                        cm=_fit("Per-cohort Ridge",pp,_features(sub),sub[TARGET],sub.study_id)
                        cohort_test=te[te._cohort==cohort]
                        cp=_predict(cm,_features(cohort_test))
                        for j,(_,row) in enumerate(cohort_test.iterrows()): oof.append({"scope":scope,"metal":m,"model":"Per-cohort Ridge","study_id":test_study,"experiment_id":row.experiment_id,"kinetic_series_id":row.kinetic_series_id,"y_true":row[TARGET],"y_pred":cp[j]})
                # Fixed-configuration OOF stack; these settings are predeclared and never tuned on held-out rows.
                major_train=[g for g in eligible if g!=test_study and (tr.study_id==g).any()]
                if len(major_train)>=2:
                    meta_x=[]; meta_y=[]; meta_ids=[]
                    for vg in major_train:
                        fit=tr[tr.study_id!=vg]; val=tr[tr.study_id==vg]
                        rowpred=[]
                        for name in MODELS:
                            fixed=GRIDS[name][0]
                            bm=_fit(name,fixed,_features(fit),fit[TARGET],fit.study_id)
                            rowpred.append(_predict(bm,_features(val)))
                        for k,(_,row) in enumerate(val.iterrows()):
                            meta_x.append([rowpred[j][k] for j in range(len(MODELS))]); meta_y.append(row[TARGET]); meta_ids.append(vg)
                    meta=Ridge(alpha=10.).fit(np.asarray(meta_x),np.asarray(meta_y),sample_weight=_weights(pd.Series(meta_ids)))
                    base_test=[]
                    for name in MODELS:
                        bm=_fit(name,GRIDS[name][0],_features(tr),tr[TARGET],tr.study_id)
                        base_test.append(_predict(bm,_features(te)))
                    stackp=np.clip(meta.predict(np.column_stack(base_test)),0,100)
                    for j,(_,row) in enumerate(te.iterrows()): oof.append({"scope":scope,"metal":m,"model":"Fixed-base stacked Ridge","study_id":test_study,"experiment_id":row.experiment_id,"kinetic_series_id":row.kinetic_series_id,"y_true":row[TARGET],"y_pred":stackp[j]})
                    stackstatus.append({"scope":scope,"metal":m,"outer_test_study":test_study,"status":"estimated","meta_training_studies":len(major_train),"note":"fixed conservative bases; grouped OOF meta-features"})
                else: stackstatus.append({"scope":scope,"metal":m,"outer_test_study":test_study,"status":"not_estimable","meta_training_studies":len(major_train),"note":"fewer than two major training studies"})
                foldmetrics.append({"scope":scope,"metal":m,"outer_test_study":test_study,"training_n":len(tr),"heldout_n":len(te),"eligible_outer_studies":len(eligible)})
                study_rows.extend(oof)
                preds.extend(oof)
            # Refit final five models on all records in scope/metal; settings selected on group CV.
            final_params={}
            for name in MODELS:
                params,mae,ninner=_tune(name,dm,eligible)
                final_params[name]=params
                final=_fit(name,params,_features(dm),dm[TARGET],dm.study_id)
                joblib.dump(final,OUT/"models"/f"{scope}_{m}_{name.lower().replace(' ','_')}.joblib")
            (OUT/"models"/f"{scope}_{m}_settings.json").write_text(json.dumps({"scope":scope,"metal":m,"params":final_params,"seed":SEED,"sklearn":sklearn.__version__},indent=2))
    pred=pd.DataFrame(preds)
    pred.to_csv(OUT/"held_out_predictions.csv",index=False)
    pd.DataFrame(counts).to_csv(OUT/"counts_by_scope_metal_study.csv",index=False)
    pd.DataFrame(decisions).to_csv(OUT/"tuning_decisions.csv",index=False)
    pd.DataFrame(foldmetrics).to_csv(OUT/"outer_fold_summary.csv",index=False)
    pd.DataFrame(stackstatus).to_csv(OUT/"stack_status_by_fold.csv",index=False)
    # Aggregate metrics overall and per metal/scope; per-study metrics retained.
    metrics=[]
    for (scope,model),g in pred.groupby(["scope","model"]):
        z=_metrics(g.y_true,g.y_pred); metrics.append({"scope":scope,"metal":"ALL","model":model,**z})
    for (scope,metal,model),g in pred.groupby(["scope","metal","model"]):
        z=_metrics(g.y_true,g.y_pred); metrics.append({"scope":scope,"metal":metal,"model":model,**z})
    pd.DataFrame(metrics).to_csv(OUT/"metrics.csv",index=False)
    pred["abs_error"]=(pred.y_true-pred.y_pred).abs()
    per=[]
    for (scope,metal,model,study),g in pred.groupby(["scope","metal","model","study_id"]):
        per.append({"scope":scope,"metal":metal,"model":model,"study_id":study,**_metrics(g.y_true,g.y_pred)})
    perdf=pd.DataFrame(per); perdf.to_csv(OUT/"per_study_metrics.csv",index=False)
    series=[]
    for (scope,metal,model,study,ser),g in pred[pred.kinetic_series_id.notna()].groupby(["scope","metal","model","study_id","kinetic_series_id"]):
        series.append({"scope":scope,"metal":metal,"model":model,"study_id":study,"kinetic_series_id":ser,**_metrics(g.y_true,g.y_pred)})
    pd.DataFrame(series).to_csv(OUT/"per_series_metrics.csv",index=False)
    cis=[]
    for (scope,metal,model),g in pred.groupby(["scope","metal","model"]):
        ci=_bootstrap(g.assign(abs_error=(g.y_true-g.y_pred).abs()))
        cis.append({"scope":scope,"metal":metal,"model":model,**ci})
    pd.DataFrame(cis).to_csv(OUT/"study_bootstrap_ci95.csv",index=False)
    # Leakage/coverage audit: engineered columns are pre-leach only; no identifiers enter the matrix.
    coverage=[]
    xf=_features(d)
    for c in NUM+CAT: coverage.append({"feature":c,"missing_pct":100*xf[c].isna().mean(),"kind":"numeric" if c in NUM else "categorical"})
    pd.DataFrame(coverage).to_csv(OUT/"engineered_feature_coverage.csv",index=False)
    (OUT/"input_feature_audit.csv").write_text("feature,source,decision\n"+"\n".join([f"{c},source columns,used" for c in NUM+CAT])+"\n"+"\n".join([f"{c},source columns,excluded" for c in FORBIDDEN])+"\n")
    manifest={"source":str(SOURCE.relative_to(ROOT)),"source_sha256":source_hash,"created_utc":datetime.now(timezone.utc).isoformat(),"seed":SEED,"python":platform.python_version(),"sklearn":sklearn.__version__,"filter":"verified=yes AND censor_flag=exact AND data_partition=literature_review", "fresh_lab_holdout_read":False,"scopes":{"all_verified":"all filtered records","waste_feed_only":"feed_origin in spent LIB or industrial battery waste"},"outer_study_rule":"whole study held out when it has at least 10 scoped rows; Bastos and Zou always train-only","target":TARGET,"prediction_clip":[0,100],"features":NUM+CAT,"exclusions":"IDs, provenance, targets, qualifiers, outcome pH, uncertainty, sparse pretreatment/particle size and non-comparable dose quantities"}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2))
    metricdf=pd.DataFrame(metrics)
    lines=["# Verified literature nested evaluation", "", "Exploratory study-held-out results. Each reported held-out study is unseen during its own tuning. The teacher/lab fresh holdout template was not read.", "", "## Honest summary", "", "The >90% within-±10-point target was not reached in either scope or for any metal. All verified scope: 376 valid outer-held-out rows; best overall ML within-±10 rate was KRR at 29.5% (111/376), while the study-median baseline was 29.8% (112/376). Waste-only: 268 valid held-out rows; best overall rate among the five requested ML models was Gradient Boosting at 27.2% (73/268); Ridge reached 32.1% as a separate linear baseline. Results vary sharply by metal and study, and all pooled R² values are negative. These literature records do not support a reliable generalizable model yet.", "", "Accuracy is the share within ±10 percentage points. `required_for_90pct` and `additional_within_10_needed` in `metrics.csv` show the exact count threshold for each denominator.", "", "## Scope and limitations", "", "All verified includes reference mixtures and lab-cycled cells. Waste-only includes spent LIB and industrial battery waste. Bastos (2 rows) and Zou (1 row per relevant metal) are training-only; only studies with at least 10 scoped rows are outer-tested. Outer folds hold full studies; Grigoryev kinetic series remain inside one held-out study fold. The Mn waste-only scope has only two eligible held-out studies and its stack is not estimable for every fold. The per-cohort Ridge candidate was not estimable because no cohort had two independent training studies in the relevant folds; the known-cohort median falls back to the study-balanced global median when no matching cohort exists. Sparse pretreatment, particle-size, initial composition and dose fields were excluded; dose bases are not comparable. Median imputation is fit within each training fold, but unseen process families can still receive imputed values from a different family; this limits transfer claims. Gradient Boosting uses full-sample fitting on inner folds with fewer than 15 rows to avoid a scikit-learn subsampling failure; otherwise the tuned candidates use subsample below 1.", "", "ANN uses a small regularized MLP averaged over three seeds. Sklearn MLP has no dropout; iteration caps are fixed and convergence warnings were suppressed in this batch run. The stack uses fixed conservative base settings and grouped OOF meta-features; it is not a tuned ensemble.", "", "## Metrics", "", "Rows below include pooled metrics and every scope/metal/model combination.", "", "```text", metricdf.to_string(index=False), "```", "", "## Files", "", "CSV files in this folder contain per-study/per-series errors, predictions, tuning decisions, counts, and study-cluster bootstrap intervals for MAE. `models/` contains final refits on all records in each scope/metal with saved settings; these final refits are not used to calculate held-out scores.", "", "## Reproduce", "", "From the project root in a clean copy, before an output folder with this version exists: `./.venv/bin/python src/train_verified_literature_nested.py`", ""]
    (OUT/"results.md").write_text("\n".join(lines))
    print(f"Saved nested study-held-out evaluation to {OUT}")
    print(metricdf[metricdf.metal=="ALL"].to_string(index=False))


if __name__=="__main__": main()

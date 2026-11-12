"""Exploratory grouped evaluation combining Paper 01 and teacher-verified reagent rows.

Paper 18 and fresh-lab holdout files are never read by this script.
"""
from __future__ import annotations
import hashlib, json, math
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold
from sklearn.exceptions import ConvergenceWarning
import warnings
from src.models.recovery import candidates
from src.models.krr import predict_krr

ROOT=Path(__file__).resolve().parents[1]
PAPER01=ROOT/"data/exploratory-v1/paper01.csv"
REAGENT=ROOT/"artifacts/reagent-literature-regularized-v1/prepared_observations.csv"
OUT=ROOT/"artifacts/paper01-reagent-combined-v2"
METALS=("Li","Co","Ni","Mn")
NUM=["acid_concentration_mol_L","temperature_C","reaction_time_min","solid_to_liquid_ratio_g_L","h2o2_concentration_vol_pct"]
CAT=["acid_name"]
SEED=42

def acid_class(v):
    s="" if pd.isna(v) else str(v).lower()
    for needles,label in [(("des","choline chloride"),"DES"),(("hydrochlor","hcl"),"HCl"),(("sulfur","h2so4"),"H2SO4"),(("nitric","hno3"),"HNO3"),(("phosph","h3po4"),"H3PO4"),(("acetic",),"acetic"),(("formic",),"formic"),(("citric",),"citric"),(("oxalic",),"oxalic"),(("lactic",),"lactic")]:
        if any(n in s for n in needles): return label
    return "other_acid" if s else "unknown"

def assemble():
    p=pd.read_csv(PAPER01,encoding="utf-8-sig",low_memory=False)
    r=pd.read_csv(REAGENT,encoding="utf-8-sig",low_memory=False)
    pieces=[]
    for metal in METALS:
        a=p[["source_row_index","experiment_group",*NUM,"acid_name",f"recovery_{metal}_pct"]].copy()
        a=a.rename(columns={f"recovery_{metal}_pct":"target_pct"}); a["metal"]=metal
        a["source_set"]="Paper 01"; a["source_record"]=a.source_row_index.astype(str)
        a["group_id"]="paper01_proxy_"+a.experiment_group.astype(str)
        pieces.append(a.drop(columns="experiment_group"))
    left=pd.concat(pieces,ignore_index=True)
    b=r.rename(columns={"reported_efficiency_pct":"target_pct","study_group":"group_id","reference":"source_record"}).copy()
    b["metal"]=b.metal.astype(str); b["source_set"]="Teacher-verified reagent records"; b["acid_name"]=b.reagent_system
    b["source_row_index"]=b.record_id
    cols=["source_row_index","group_id",*NUM,"acid_name","metal","target_pct","source_set","source_record"]
    d=pd.concat([left[cols],b[cols]],ignore_index=True)
    d["acid_name"]=d.acid_name.map(acid_class)
    for c in NUM+["target_pct"]: d[c]=pd.to_numeric(d[c],errors="coerce")
    d=d[d.target_pct.between(0,100)].copy(); d.group_id=d.group_id.astype(str)
    return d,p

def make_models():
    models=candidates(NUM,CAT,seed=SEED)
    models["ann"].set_params(model__regressor__hidden_layer_sizes=(4,),model__regressor__alpha=2.,model__regressor__solver="lbfgs",model__regressor__max_iter=1000)
    models["gradient_boosting"].set_params(model__regressor__max_depth=1,model__regressor__min_samples_leaf=4,model__regressor__n_estimators=50,model__regressor__learning_rate=.05,model__regressor__subsample=.8)
    models["random_forest"].set_params(model__regressor__min_samples_leaf=2)
    models["svr"].set_params(model__regressor__C=1.,model__regressor__epsilon=.2)
    baseline=clone(models["krr"]); baseline.set_params(model__regressor=DummyRegressor(strategy="median")); models["median_baseline"]=baseline
    return models

def group_weights(groups):
    c=groups.value_counts(); w=groups.map(lambda g:1/c[g]).to_numpy(float); return w*len(w)/w.sum()

def calc(y,p,w=None):
    y=np.asarray(y,float); p=np.clip(np.asarray(p,float),0,100); e=np.abs(y-p); n=len(y)
    z={"n":n,"mae_pp":mean_absolute_error(y,p),"rmse_pp":mean_squared_error(y,p)**.5,"r2":r2_score(y,p) if n>1 else np.nan,"within_10_count":int((e<=10).sum()),"within_10_pct":100*(e<=10).mean(),"required_for_90pct":math.ceil(.9*n)}
    if w is not None: z["group_balanced_within_10_pct"]=100*np.average(e<=10,weights=w)
    return z

def main():
    if OUT.exists(): raise FileExistsError(f"Refusing to overwrite {OUT}")
    warnings.filterwarnings("ignore",category=ConvergenceWarning)
    d,p1=assemble(); OUT.mkdir(parents=True); (OUT/"models").mkdir()
    d.to_csv(OUT/"combined_observations.csv",index=False)
    key=["metal","acid_concentration_mol_L","temperature_C","reaction_time_min","solid_to_liquid_ratio_g_L","h2o2_concentration_vol_pct","target_pct"]
    left=d[d.source_set=="Paper 01"][key].dropna(subset=["metal","target_pct"])
    right=d[d.source_set!="Paper 01"][key].dropna(subset=["metal","target_pct"])
    exact=int(left.merge(right,on=key,how="inner").shape[0])
    (OUT/"overlap_audit.json").write_text(json.dumps({"exact_numeric_condition_and_target_matches":exact,"rows_removed":0,"limitation":"Paper 01 has no underlying citation or experiment key per row; nonexact source overlap cannot be ruled out."},indent=2))
    templates=make_models(); predrows=[]; foldrows=[]; metricrows=[]
    for metal in METALS:
        dm=d[d.metal==metal].reset_index(drop=True); outer=GroupKFold(n_splits=5)
        for fold,(it,iv) in enumerate(outer.split(dm,dm.target_pct,groups=dm.group_id),1):
            tr,te=dm.iloc[it],dm.iloc[iv]; X=tr[NUM+CAT]; Xv=te[NUM+CAT]; y=tr.target_pct.to_numpy(); w=group_weights(tr.group_id)
            med=float(tr.groupby("group_id").target_pct.median().median())
            for name,template in templates.items():
                if name=="median_baseline": phat=np.full(len(te),med)
                else:
                    model=clone(template).fit(X,y,model__sample_weight=w)
                    phat=predict_krr(model,Xv)
                for j,(_,row) in enumerate(te.iterrows()):
                    predrows.append({"metal":metal,"model":name,"fold":fold,"source_set":row.source_set,"source_record":row.source_record,"group_id":row.group_id,"y_true":row.target_pct,"y_pred":float(phat[j])})
            foldrows.append({"metal":metal,"fold":fold,"train_rows":len(tr),"heldout_rows":len(te),"train_groups":tr.group_id.nunique(),"heldout_groups":te.group_id.nunique()})
        for name,template in templates.items():
            if name=="median_baseline": continue
            fitted=clone(template).fit(dm[NUM+CAT],dm.target_pct.to_numpy(),model__sample_weight=group_weights(dm.group_id))
            joblib.dump(fitted,OUT/"models"/f"{metal}_{name}.joblib")
    pred=pd.DataFrame(predrows); pred.to_csv(OUT/"held_out_predictions.csv",index=False)
    pd.DataFrame(foldrows).to_csv(OUT/"fold_summary.csv",index=False)
    for (metal,name),g in pred.groupby(["metal","model"]): metricrows.append({"scope":"combined","metal":metal,"model":name,**calc(g.y_true,g.y_pred,group_weights(g.group_id))})
    for name,g in pred.groupby("model"): metricrows.append({"scope":"combined","metal":"ALL","model":name,**calc(g.y_true,g.y_pred,group_weights(g.group_id))})
    m=pd.DataFrame(metricrows); m.to_csv(OUT/"metrics.csv",index=False)
    bysrc=[]
    for (s,metal,name),g in pred.groupby(["source_set","metal","model"]): bysrc.append({"source_set":s,"metal":metal,"model":name,**calc(g.y_true,g.y_pred)})
    pd.DataFrame(bysrc).to_csv(OUT/"metrics_by_source.csv",index=False)
    manifest={"paper01_path":str(PAPER01.relative_to(ROOT)),"paper01_sha256":hashlib.sha256(PAPER01.read_bytes()).hexdigest(),"reagent_prepared_path":str(REAGENT.relative_to(ROOT)),"reagent_sha256":hashlib.sha256(REAGENT.read_bytes()).hexdigest(),"teacher_verification":"User confirms the reagent records were verified by teacher research; input file retained unchanged.","created_utc":datetime.now(timezone.utc).isoformat(),"scikit_learn":sklearn.__version__,"seed":SEED,"rows_by_source":d.source_set.value_counts().to_dict(),"features":"Only shared process inputs: acid concentration, temperature, reaction time, solids loading, peroxide dose, normalized acid family.","evaluation":"5-fold GroupKFold; Paper 01 proxy groups and reagent cited-study groups are held whole; group-balanced training weights; fixed regularized model settings.","paper18_read":False,"fresh_lab_holdout_read":False,"limitation":"Paper 01 proxy groups are not verified batches; no row-level underlying citations are available to resolve source-study overlap with reagent rows."}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2))
    alltext=m[m.metal=="ALL"].to_string(index=False)
    lines=["# Combined Paper 01 and reagent-data evaluation","","Paper 01 and teacher-verified reagent observations were combined. Paper 18 and fresh lab holdout files were not read. Reagent verification is recorded from the user's confirmation; source files were not modified.","","## Evaluation and limitations","","Five-fold GroupKFold kept each Paper 01 proxy group and each reagent cited-study group inside one fold. Paper 01 experiment_group is a proxy, not a verified batch. An exact numeric-condition-and-target audit found "+str(exact)+" matching rows; no rows were removed. Paper 01 has no citation or experiment identifier per record, so nonexact overlap with reagent studies cannot be ruled out. Treat these pooled metrics as exploratory, not independent-study validation.","","Models used only shared pre-leach process features, with fold-local imputation/encoding/scaling, group-balanced training weights, and predictions clipped to [0,100]. Hyperparameters were fixed before scoring; no setting was selected to force an 80% score. `metrics_by_source.csv` separates source-level performance.","","## Pooled metrics across metals","","```text",alltext,"```","","See metrics.csv for each metal, held_out_predictions.csv for row-level predictions, and models/ for final fits on all combined data. Final fits do not produce the held-out scores.","","Reproduce in a clean project copy before this output version exists: `./.venv/bin/python -m src.train_paper01_reagent_combined`"]
    (OUT/"results.md").write_text("\n".join(lines)+"\n")
    print("Saved combined run to",OUT); print(m[m.metal=="ALL"].to_string(index=False))

if __name__=="__main__": main()

"""Train/evaluate five regressors on the Paper 01 teacher-review candidate table only."""
from __future__ import annotations
import hashlib, json, math, warnings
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
from src.models.recovery import candidates
from src.models.krr import predict_krr

ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/"data/paper01-teacher-review-v1"
TABLE=PACK/"model_candidate_for_teacher_review/paper01_core_inputs_and_targets.csv"
GROUP_FIELDS=PACK/"separate_fields_for_teacher_review/optional_feed_acid_and_state_fields.csv"
OUT=ROOT/"artifacts/paper01-core-training-v1"
METALS=("Li","Co","Ni","Mn")
NUM=["temperature_C","reaction_time_min","acid_concentration_mol_L","h2o2_concentration_vol_pct","solid_to_liquid_ratio_g_L"]
CAT=["battery_chemistry","leachant_category","acid_name"]
TARGETS={m:f"recovery_{m}_pct" for m in METALS}
SEED=42

def make_models():
    models=candidates(NUM,CAT,seed=SEED)
    models["ann"].set_params(model__regressor__hidden_layer_sizes=(4,),model__regressor__alpha=2.,model__regressor__solver="lbfgs",model__regressor__max_iter=1000)
    models["gradient_boosting"].set_params(model__regressor__max_depth=1,model__regressor__min_samples_leaf=4,model__regressor__n_estimators=50,model__regressor__learning_rate=.05,model__regressor__subsample=1.0)
    models["random_forest"].set_params(model__regressor__n_estimators=300,model__regressor__max_depth=8,model__regressor__min_samples_leaf=3)
    models["svr"].set_params(model__regressor__C=1.,model__regressor__epsilon=5.)
    models["median_baseline"]=clone(models["krr"])
    models["median_baseline"].set_params(model__regressor=DummyRegressor(strategy="median"))
    return models

def group_weights(groups):
    counts=groups.value_counts(); w=groups.map(lambda g:1.0/counts[g]).to_numpy(float)
    return w*len(w)/w.sum()

def make_group_ids(optional):
    # This reproduces the existing proxy definition; it is not a verified batch ID.
    cols=["inputNi","inputMn","inputCo","canonical_smiles"]
    proxy=optional.groupby(cols,dropna=False,sort=True).ngroup()
    return proxy.astype(str).map(lambda x:"proxy_"+x)

def score(y,p,w=None):
    y=np.asarray(y,float); p=np.clip(np.asarray(p,float),0,100); e=np.abs(y-p); n=len(y)
    result={"n":n,"mae_pp":mean_absolute_error(y,p),"rmse_pp":mean_squared_error(y,p)**.5,
            "r2":r2_score(y,p) if n>1 else np.nan,"within_5_count":int((e<=5).sum()),
            "within_5_pct":100*(e<=5).mean(),"within_10_count":int((e<=10).sum()),
            "within_10_pct":100*(e<=10).mean(),"required_for_80pct":math.ceil(.8*n),
            "additional_to_80pct":max(0,math.ceil(.8*n)-int((e<=10).sum())),
            "required_for_90pct":math.ceil(.9*n)}
    if w is not None:
        result["group_balanced_within_10_pct"]=100*np.average(e<=10,weights=w)
    return result

def main():
    if OUT.exists(): raise FileExistsError(f"Refusing to overwrite {OUT}")
    warnings.filterwarnings("ignore",category=ConvergenceWarning)
    d=pd.read_csv(TABLE,encoding="utf-8-sig",low_memory=False)
    g=pd.read_csv(GROUP_FIELDS,encoding="utf-8-sig",low_memory=False)
    if len(d)!=913 or len(g)!=913: raise ValueError("Expected all 913 Paper 01 rows, without row deletion")
    if not d.source_row_index.equals(g.source_row_index): raise ValueError("Source row mapping differs")
    groups=make_group_ids(g)
    if groups.nunique()!=30: raise ValueError(f"Expected 30 documented proxy groups, got {groups.nunique()}")
    for metal,target in TARGETS.items():
        y=pd.to_numeric(d[target],errors="raise")
        if y.isna().any() or not y.between(0,100).all(): raise ValueError(f"Invalid target values for {metal}")
    OUT.mkdir(parents=True); (OUT/"models").mkdir()
    x=d[NUM+CAT].copy(); models=make_models(); predictions=[]; fold_rows=[]; results=[]
    splitter=GroupKFold(n_splits=5)
    for metal,target in TARGETS.items():
        y=d[target].to_numpy(float)
        for fold,(itr,ite) in enumerate(splitter.split(x,y,groups),1):
            train_x,test_x=x.iloc[itr],x.iloc[ite]; train_y,test_y=y[itr],y[ite]
            train_groups=groups.iloc[itr]; test_groups=groups.iloc[ite]
            w=group_weights(train_groups)
            median=float(d.iloc[itr].assign(_y=train_y).groupby(train_groups.to_numpy())._y.median().median())
            fold_train_scores={}
            for name,template in models.items():
                if name=="median_baseline":
                    fitted=None; train_pred=np.full(len(itr),median); test_pred=np.full(len(ite),median)
                else:
                    fitted=clone(template).fit(train_x,train_y,model__sample_weight=w)
                    train_pred=predict_krr(fitted,train_x); test_pred=predict_krr(fitted,test_x)
                fold_train_scores[name]=score(train_y,train_pred,w)
                for j,row_pos in enumerate(ite):
                    predictions.append({"metal":metal,"model":name,"fold":fold,"source_row_index":int(d.iloc[row_pos].source_row_index),"proxy_group":test_groups.iloc[j],"y_true":float(test_y[j]),"y_pred":float(test_pred[j])})
                results.append({"metal":metal,"model":name,"fold":fold,"partition":"train_in_sample","proxy_groups":train_groups.nunique(),**fold_train_scores[name]})
                results.append({"metal":metal,"model":name,"fold":fold,"partition":"held_out_proxy_groups","proxy_groups":test_groups.nunique(),**score(test_y,test_pred,group_weights(test_groups))})
            fold_rows.append({"metal":metal,"fold":fold,"train_rows":len(itr),"heldout_rows":len(ite),"train_proxy_groups":train_groups.nunique(),"heldout_proxy_groups":test_groups.nunique()})
        # Save final deployable fit on the full candidate table; CV predictions remain separate.
        for name,template in models.items():
            if name=="median_baseline": continue
            final=clone(template).fit(x,y,model__sample_weight=group_weights(groups))
            joblib.dump(final,OUT/"models"/f"paper01_{metal}_{name}.joblib")
            (OUT/"models"/f"paper01_{metal}_{name}_settings.json").write_text(json.dumps({"seed":SEED,"fixed_predeclared_parameters":final.named_steps["model"].regressor.get_params(),"input_columns":NUM+CAT,"target":target},indent=2))
    pred=pd.DataFrame(predictions); pred.to_csv(OUT/"held_out_predictions.csv",index=False)
    pd.DataFrame(fold_rows).to_csv(OUT/"fold_summary.csv",index=False)
    pd.DataFrame(results).to_csv(OUT/"fold_train_vs_heldout_metrics.csv",index=False)
    summaries=[]
    for (metal,name),part in pred.groupby(["metal","model"]): summaries.append({"metal":metal,"model":name,"partition":"held_out_proxy_groups",**score(part.y_true,part.y_pred,group_weights(part.proxy_group))})
    for name,part in pred.groupby("model"): summaries.append({"metal":"ALL", "model":name,"partition":"held_out_proxy_groups",**score(part.y_true,part.y_pred,group_weights(part.proxy_group))})
    summary=pd.DataFrame(summaries); summary.to_csv(OUT/"metrics.csv",index=False)
    feature_audit={"numeric_inputs":NUM,"categorical_inputs":CAT,"targets":TARGETS,"not_features":["source_row_index","proxy_group","source_paper_id","doi","inputNi","inputMn","inputCo","pKa1","pKa2","pKa3","SMILES","canonical_smiles","nProtons","acidC","sLi","sNi","sMn","sCo","xLi","xCo","xNi","xMn"],"preprocessing":"Median numeric imputation with missing indicators, standardization, most-frequent categorical imputation, one-hot encoding; all inside sklearn pipelines and fitted per fold.","grouping":"30 proxy groups reproduced from inputNi/inputMn/inputCo/canonical_smiles, used only for split and sample weighting, never as model features."}
    (OUT/"feature_contract.json").write_text(json.dumps(feature_audit,indent=2))
    manifest={"source_table":str(TABLE.relative_to(ROOT)),"source_sha256":hashlib.sha256(TABLE.read_bytes()).hexdigest(),"source_rows":len(d),"retained_duplicates":6,"outer_evaluation":"5-fold GroupKFold using unverified experiment_group proxy","group_count":int(groups.nunique()),"models":"RF, Gradient Boosting, ANN, SVR, KRR; one model per metal","fresh_lab_holdout_read":False,"paper18_or_reagent_data_read":False,"scikit_learn":sklearn.__version__,"seed":SEED,"parameter_selection":"Fixed regularized settings specified before evaluation; no tuning to target score.","final_models":"refit on all 913 rows after grouped CV; not used to compute held-out metrics"}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2))
    all_rows=summary[(summary.metal=="ALL")].to_string(index=False)
    (OUT/"results.md").write_text("\n".join([
      "# Paper 01 core-feature model run","",
      "Paper 01 only. This run trains and evaluates five regressors on the candidate feature table. Reagent records, Paper 18, and the fresh lab holdout were not used.","",
      "## Evaluation limitations","",
      "Scores are five-fold GroupKFold results using 30 proxy groups derived from feed composition and canonical acid SMILES. These are not verified experiment or batch IDs, so the scores are exploratory and cannot establish new-batch performance. All 913 rows, including six known exact duplicates, were retained as requested; duplicates stay together when their proxy group is shared.","",
      "The reported accuracy-like metric is the percentage of held-out rows with absolute error <=10 percentage points. This is a regression tolerance score, not classification accuracy. Group-balanced rate is also reported because proxy groups have different row counts. Hyperparameters were fixed before evaluation; no rows or features were selected to force 80%. The final saved models refit on all 913 rows; use held-out metrics, not their training score, to judge generalization.","",
      "All transformations are inside the pipeline and fitted within each training fold. The proxy group, source row index, provenance, optional physical/chemical descriptors, and recovery aliases are not model inputs. Confirm the proxy group mapping and feature meanings with the teacher before citing this as verified group-based validation.","",
      "## Pooled held-out metrics","","```text",all_rows,"```","",
      "See metrics.csv for all metals, fold_train_vs_heldout_metrics.csv for in-sample versus held-out diagnostics, and held_out_predictions.csv for row-level results. Final pipelines are under models/."
    ])+"\n",encoding="utf-8")
    print(f"Saved Paper 01 core-feature evaluation to {OUT}")
    print(summary[summary.metal=="ALL"].to_string(index=False))

if __name__=="__main__": main()

"""Log exact TreeSHAP contributions for an already registered sklearn tree ensemble."""
import argparse
import json
from pathlib import Path
import mlflow
import pandas as pd
from mlflow import MlflowClient
from ml.preprocessing.features import features

def explain(name,version):
    import shap
    client=MlflowClient()
    model=client.get_model_version(name,str(version))
    run=client.get_run(model.run_id)
    if run.data.params.get("winner") not in {"forest","boost"}:
        raise ValueError("Cette explication exige une forêt ou un gradient boosting scikit-learn")
    frame=pd.read_parquet(Path("data/processed/4167")/model.tags["dataset"]/"indices.parquet")
    s=frame[frame.sector==model.tags["sector"]].set_index("month").value
    x=features(s,int(model.tags["horizon"])).tail(1)
    estimator=mlflow.sklearn.load_model(f"models:/{name}/{version}")
    explanation=shap.TreeExplainer(estimator)(x)
    contributions={col:float(v) for col,v in zip(x.columns,explanation.values[0])}
    baseline=float(explanation.base_values.flatten()[0])
    predicted=float(estimator.predict(x)[0])
    if abs(baseline+sum(contributions.values())-predicted)>1e-5:
        raise ValueError("La somme des contributions diverge de la prévision")
    detail=dict(model=name,version=str(version),origin=str(x.index[0].date()),baseline=baseline,prediction=predicted,contributions=contributions)
    client.log_dict(run.info.run_id,detail,"explanations/latest.json")
    print(json.dumps(detail,ensure_ascii=False,indent=2))
if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("name")
    cli.add_argument("version",type=int)
    args=cli.parse_args()
    explain(args.name,args.version)

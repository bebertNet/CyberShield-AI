"""Explain XGBoost with TreeSHAP on held-out benchmark sample (descriptive only)."""
from pathlib import Path
import argparse
import pandas as pd
import numpy as np
import joblib
import shap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from train import engineer, ROOT

def run(data_dir):
    bundle=joblib.load(ROOT/'models/xgboost.joblib')
    d=pd.read_csv(data_dir/'UNSW_NB15_testing-set.csv').sample(500,random_state=42)
    x=bundle['preprocessor'].transform(engineer(d));x=x.toarray() if hasattr(x,'toarray') else x
    names=bundle['preprocessor'].get_feature_names_out()
    explainer=shap.TreeExplainer(bundle['model']);values=explainer(x);values.feature_names=list(names)
    pd.DataFrame({'feature':names,'mean_abs_shap':np.abs(values.values).mean(axis=0)}).sort_values('mean_abs_shap',ascending=False).to_csv(ROOT/'reports/shap_importance.csv',index=False)
    shap.plots.beeswarm(values,max_display=12,show=False);plt.tight_layout();plt.savefig(ROOT/'reports/figures/shap_summary.png',dpi=140,bbox_inches='tight');plt.close()
    score=bundle['model'].predict_proba(x)[:,1];idx=int(np.argmax(score));shap.plots.waterfall(values[idx],max_display=12,show=False);plt.tight_layout();plt.savefig(ROOT/'reports/figures/shap_waterfall.png',dpi=140,bbox_inches='tight');plt.close()
    pd.DataFrame({'id':[d.iloc[idx].id],'label':[d.iloc[idx].label],'score':[score[idx]],'threshold':[bundle['threshold']]}).to_csv(ROOT/'reports/shap_example.csv',index=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data-dir',type=Path,default=ROOT/'data');run(p.parse_args().data_dir)

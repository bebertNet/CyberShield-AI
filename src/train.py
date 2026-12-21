"""Reproducible defensive network-flow classification benchmark."""
from pathlib import Path
import argparse, json, time, shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler, FunctionTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, confusion_matrix, roc_curve, precision_recall_curve
from xgboost import XGBClassifier
import joblib
ROOT=Path(__file__).resolve().parents[1]
DROP=['id','attack_cat','label']

def engineer(d):
    d=d.drop(columns=DROP,errors='ignore').copy().replace([np.inf,-np.inf],np.nan)
    d['total_bytes']=d.sbytes+d.dbytes
    d['total_packets']=d.spkts+d.dpkts
    d['avg_packet_bytes']=d.total_bytes/d.total_packets.clip(lower=1)
    d['source_byte_share']=d.sbytes/d.total_bytes.clip(lower=1)
    d['loss_ratio']=(d.sloss+d.dloss)/d.total_packets.clip(lower=1)
    d['total_load']=d.sload+d.dload
    d['duration_band']=pd.cut(d.dur,[-np.inf,.001,1,np.inf],labels=['very_short','short','long']).astype(object)
    return d

def metrics(y,s,t):
    p=(s>=t).astype(int); tn,fp,fn,tp=confusion_matrix(y,p,labels=[0,1]).ravel()
    return dict(accuracy=accuracy_score(y,p),precision=precision_score(y,p,zero_division=0),recall=recall_score(y,p,zero_division=0),f1=f1_score(y,p,zero_division=0),roc_auc=roc_auc_score(y,s),average_precision=average_precision_score(y,s),fpr=fp/(fp+tn),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp))

def threshold(y,s):
    fpr,tpr,ts=roc_curve(y,s,drop_intermediate=False); ok=np.where(fpr<=.05)[0];return float(ts[ok[np.argmax(tpr[ok])]])

def run(data_dir,root=ROOT):
    out=root/'reports'; figs=out/'figures'; models=root/'models'; figs.mkdir(parents=True,exist_ok=True);models.mkdir(exist_ok=True)
    tr=pd.read_csv(data_dir/'UNSW_NB15_training-set.csv');te=pd.read_csv(data_dir/'UNSW_NB15_testing-set.csv')
    cols=[c for c in tr if c not in DROP];ht=pd.util.hash_pandas_object(tr[cols],index=False);he=pd.util.hash_pandas_object(te[cols],index=False);unseen=~he.isin(ht)
    conflicts=tr.groupby(ht).label.nunique();bad=conflicts[conflicts>1].index
    clean=tr.loc[~ht.isin(bad)].drop_duplicates(subset=cols).copy();dev,val=train_test_split(clean,test_size=.25,random_state=42,stratify=clean.label)
    Xd,Xv,Xt=map(engineer,[dev,val,te]);yd,yv,yt=dev.label.to_numpy(),val.label.to_numpy(),te.label.to_numpy()
    audit=dict(train=len(tr),test=len(te),train_unique_predictors=int(ht.nunique()),test_unique_predictors=int(he.nunique()),overlap_test_rows=int((~unseen).sum()),conflicting_train_patterns=len(bad),clean_train=len(clean),development=len(dev),validation=len(val),unseen_test=int(unseen.sum()))
    (out/'audit.json').write_text(json.dumps(audit,indent=2));print(audit,flush=True)
    pd.concat([tr.attack_cat.value_counts().rename('train'),te.attack_cat.value_counts().rename('test')],axis=1).to_csv(out/'class_counts.csv')
    profile=[]
    for c in tr:
        s=tr[c]; row=dict(feature=c,dtype=str(s.dtype),missing=int(s.isna().sum()),unique=int(s.nunique()))
        if pd.api.types.is_numeric_dtype(s):
            q1,q3=s.quantile([.25,.75]);row.update(min=s.min(),max=s.max(),median=s.median(),iqr_outliers=int(((s<q1-1.5*(q3-q1))|(s>q3+1.5*(q3-q1))).sum()))
        else: row['categories']=' | '.join(sorted(s.astype(str).unique()))
        profile.append(row)
    pd.DataFrame(profile).to_csv(out/'data_profile.csv',index=False)
    def save(name):plt.tight_layout();plt.savefig(figs/name,dpi=140);plt.close()
    tr.attack_cat.value_counts().sort_values().plot.barh(figsize=(8,5));plt.xlabel('Training flows');plt.title('Training class distribution');save('class_distribution.png')
    plt.figure(figsize=(8,4))
    for lab in [0,1]:plt.hist(np.log1p(dev.loc[dev.label==lab,'sbytes']),bins=45,alpha=.55,density=True,label=['Normal','Attack'][lab])
    plt.legend();plt.xlabel('log(1 + source bytes)');plt.ylabel('Density');plt.title('Source bytes by class');save('bytes_distribution.png')
    fields=['dur','spkts','dpkts','sbytes','dbytes','rate','sttl','dttl','sload','dload'];cor=dev[fields].corr(method='spearman');plt.figure(figsize=(8,7));plt.imshow(cor,vmin=-1,vmax=1,cmap='coolwarm');plt.colorbar();plt.xticks(range(len(fields)),fields,rotation=60);plt.yticks(range(len(fields)),fields);plt.title('Spearman correlation');save('correlation.png')
    cats=['proto','service','state','duration_band'];nums=[c for c in Xd if c not in cats]
    pre=ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median')),('log',FunctionTransformer(np.log1p,feature_names_out='one-to-one')),('scale',StandardScaler())]),nums),('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('onehot',OneHotEncoder(handle_unknown='ignore',min_frequency=10))]),cats)])
    A=pre.fit_transform(Xd);B=pre.transform(Xv);C=pre.transform(Xt);names=pre.get_feature_names_out();print('encoded',A.shape,flush=True)
    dense=lambda x:x.toarray() if hasattr(x,'toarray') else np.asarray(x)
    rng=np.random.default_rng(42);ix=rng.choice(len(yd),8000,replace=False)
    pca=PCA(n_components=20,random_state=42);PA=pca.fit_transform(dense(A));PB=pca.transform(dense(B));PC=pca.transform(dense(C));plt.figure(figsize=(7,5))
    for lab in [0,1]:plt.scatter(PA[ix[yd[ix]==lab],0],PA[ix[yd[ix]==lab],1],s=4,alpha=.25,label=['Normal','Attack'][lab])
    plt.xlabel('PC1');plt.ylabel('PC2');plt.legend();plt.title(f'PCA: first two PCs {pca.explained_variance_ratio_[:2].sum():.1%} variance');save('pca.png')
    selector=SelectKBest(f_classif,k=min(60,A.shape[1]));SA=selector.fit_transform(A,yd);SB=selector.transform(B);SC=selector.transform(C);pd.DataFrame({'feature':names,'f_score':selector.scores_,'selected':selector.get_support()}).to_csv(out/'feature_selection.csv',index=False)
    configs={'logistic':[LogisticRegression(C=c,max_iter=300,class_weight='balanced',random_state=42) for c in [.1,1]],'random_forest':[RandomForestClassifier(n_estimators=60,max_depth=d,min_samples_leaf=2,n_jobs=4,class_weight='balanced_subsample',random_state=42) for d in [12,22]],'xgboost':[XGBClassifier(n_estimators=120,max_depth=d,learning_rate=.12,subsample=.85,colsample_bytree=.85,n_jobs=4,random_state=42,eval_metric='logloss',tree_method='hist') for d in [4,7]],'isolation_forest':[IsolationForest(n_estimators=80,max_samples=s,n_jobs=4,random_state=42) for s in [256,1024]],'logistic_selected':[LogisticRegression(C=1,max_iter=300,class_weight='balanced',random_state=42)],'logistic_pca':[LogisticRegression(C=1,max_iter=300,class_weight='balanced',random_state=42)]}
    results=[];trials=[];fitted={};scores={}
    for name,candidates in configs.items():
        a,b,c,transform=(SA,SB,SC,selector) if name.endswith('selected') else (PA,PB,PC,pca) if name.endswith('pca') else (A,B,C,None);iso=name=='isolation_forest';best=None
        for m in candidates:
            start=time.time();m.fit(a[yd==0] if iso else a,None if iso else yd);elapsed=time.time()-start
            v=-m.decision_function(b) if iso else m.predict_proba(b)[:,1];t=threshold(yv,v);vm=metrics(yv,v,t);rank=(vm['recall'],vm['average_precision']);trials.append(dict(model=name,params=str(m.get_params()),threshold=t,fit_seconds=elapsed,**vm));print(name,rank,elapsed,flush=True)
            if best is None or rank>best[0]:best=(rank,m,t,vm,elapsed)
        _,m,t,vm,elapsed=best;start=time.time();s=-m.decision_function(c) if iso else m.predict_proba(c)[:,1];predtime=time.time()-start;scores[name]=s;fitted[name]=(m,transform,t)
        for split,y,sc in [('validation',yv,(-m.decision_function(b) if iso else m.predict_proba(b)[:,1])),('official_test',yt,s),('unseen_test',yt[unseen],s[unseen])]:results.append(dict(model=name,split=split,threshold=t,fit_seconds=elapsed,predict_test_seconds=predtime,**metrics(y,sc,t)))
        joblib.dump(dict(preprocessor=pre,transform=transform,model=m,threshold=t,kind='isolation' if iso else 'classifier',raw_features=cols),models/f'{name}.joblib',compress=3)
    pd.DataFrame(trials).to_csv(out/'validation_trials.csv',index=False);R=pd.DataFrame(results);R.to_csv(out/'model_metrics.csv',index=False)
    winner=R[R.split=='validation'].sort_values(['recall','average_precision'],ascending=False).iloc[0].model;m,transform,t=fitted[winner];s=scores[winner];p=(s>=t).astype(int);shutil.copyfile(models/f'{winner}.joblib',models/'best_model.joblib');(out/'best_model.json').write_text(json.dumps(dict(model=winner,threshold=t,pca_20_variance=float(pca.explained_variance_ratio_.sum())),indent=2));print('WINNER',winner,flush=True)
    plt.figure(figsize=(7,5))
    for name,sc in scores.items():fpr,tpr,_=roc_curve(yt,sc);plt.plot(fpr,tpr,label=name)
    plt.plot([0,1],[0,1],'--',color='gray');plt.legend(fontsize=8);plt.xlabel('False positive rate');plt.ylabel('Recall');plt.title('Official test ROC');save('roc.png')
    plt.figure(figsize=(7,5))
    for name,sc in scores.items():pr,re,_=precision_recall_curve(yt,sc);plt.plot(re,pr,label=name)
    plt.legend(fontsize=8);plt.xlabel('Recall');plt.ylabel('Precision');plt.title('Official test precision–recall');save('pr.png')
    cm=confusion_matrix(yt,p);plt.figure(figsize=(5,4));plt.imshow(cm,cmap='Blues');plt.xticks([0,1],['Normal','Attack']);plt.yticks([0,1],['Normal','Attack']);plt.xlabel('Predicted');plt.ylabel('Actual')
    for i in range(2):
        for j in range(2):plt.text(j,i,str(cm[i,j]),ha='center',va='center',color='white' if cm[i,j]>cm.max()/2 else 'black')
    plt.title(winner+' — official test');save('confusion.png')
    rows=[];tmp=te.assign(pred=p,unseen=unseen.to_numpy());tmp['duration_band']=Xt.duration_band
    for split,frame in [('official_test',tmp),('unseen_test',tmp[tmp.unseen])]:
        for col in ['proto','service','duration_band','attack_cat']:
            for group,g in frame.groupby(col,observed=True):
                tn,fp,fn,tp=confusion_matrix(g.label,g.pred,labels=[0,1]).ravel();rows.append(dict(split=split,dimension=col,group=group,n=len(g),positive=int(tp+fn),negative=int(tn+fp),alert_rate=g.pred.mean(),tpr=tp/(tp+fn) if tp+fn else np.nan,fpr=fp/(fp+tn) if fp+tn else np.nan))
    G=pd.DataFrame(rows);G.to_csv(out/'group_audit.csv',index=False);gaps=[]
    for (split,dim),g in G[G.dimension!='attack_cat'].groupby(['split','dimension']):
        eligible=g[g.n>=100];both=eligible[(eligible.positive>=30)&(eligible.negative>=30)];mx=eligible.alert_rate.max();gaps.append(dict(split=split,dimension=dim,eligible_alert_groups=len(eligible),eligible_odds_groups=len(both),alert_rate_gap=eligible.alert_rate.max()-eligible.alert_rate.min(),disparate_impact=eligible.alert_rate.min()/mx if mx else np.nan,equal_opportunity_gap=both.tpr.max()-both.tpr.min() if len(both)>=2 else np.nan,equalized_odds_gap=max(both.tpr.max()-both.tpr.min(),both.fpr.max()-both.fpr.min()) if len(both)>=2 else np.nan))
    pd.DataFrame(gaps).to_csv(out/'fairness_gaps.csv',index=False)
    g=G[(G.split=='official_test')&(G.dimension=='attack_cat')&(G.positive>0)].sort_values('tpr');plt.figure(figsize=(7,5));plt.barh(g.group,g.tpr);plt.xlim(0,1);plt.xlabel('Attack recall');plt.title('Detection coverage by attack category');save('attack_recall.png')
    idx=rng.choice(len(Xv),2000,replace=False);base=Xv.iloc[idx].copy();yy=yv[idx]
    def eval_score(d):
        z=pre.transform(d);z=transform.transform(dense(z) if isinstance(transform,PCA) else z) if transform is not None else z;return -m.decision_function(z) if winner=='isolation_forest' else m.predict_proba(z)[:,1]
    baseline=average_precision_score(yy,eval_score(base));imp=[]
    for col in base:
        sh=base.copy();sh[col]=rng.permutation(sh[col].to_numpy());imp.append((col,baseline-average_precision_score(yy,eval_score(sh))))
    I=pd.DataFrame(imp,columns=['feature','ap_decrease']).sort_values('ap_decrease',ascending=False);I.to_csv(out/'permutation_importance.csv',index=False);plt.figure(figsize=(7,5));i=I.head(12).iloc[::-1];plt.barh(i.feature,i.ap_decrease);plt.xlabel('Average precision decrease');plt.title('Validation permutation importance');save('importance.png')
    print(R[['model','split','recall','fpr','f1','roc_auc']].to_string(index=False),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data-dir',type=Path,default=ROOT/'data');args=p.parse_args();run(args.data_dir)

import os,json,time,hashlib,datetime,uuid
from pathlib import Path
from functools import lru_cache
import joblib,numpy as np,pandas as pd
from sklearn.model_selection import train_test_split,KFold,cross_val_score
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.linear_model import LogisticRegression,LinearRegression
from sklearn.neighbors import KNeighborsClassifier,KNeighborsRegressor
from sklearn.tree import DecisionTreeClassifier,DecisionTreeRegressor
from sklearn.ensemble import RandomForestClassifier,RandomForestRegressor
from sklearn.metrics import accuracy_score,precision_recall_fscore_support,confusion_matrix,mean_absolute_error,mean_squared_error,r2_score
ROOT=Path(__file__).resolve().parents[1]; DS=ROOT/'datasets'; SAV=ROOT/'saved_models'; MET=ROOT/'metrics'; SEED=42
COLS=['District_Name','Soil_color','Nitrogen','Phosphorus','Potassium','pH','Rainfall','Temperature']
for p in (SAV,MET):p.mkdir(exist_ok=True)
def read_csv(which):
 p=DS/('crop_fertilizer.csv' if which in ('crop','fertilizer') else 'crop_yield.csv')
 if not p.exists():raise FileNotFoundError(f'Dataset missing: {p.name}; place it in backend/datasets/')
 d=pd.read_csv(p);d.columns=d.columns.str.strip()
 d=d.drop(columns=['Link'],errors='ignore')
 for c in d.select_dtypes('object'):d[c]=d[c].str.strip()
 return d,p

def prep(X):
 cat=list(X.select_dtypes(include=['object','category']).columns);num=[c for c in X if c not in cat]
 return ColumnTransformer([('categorical',Pipeline([('imputer',SimpleImputer(strategy='most_frequent')),('encoder',OneHotEncoder(handle_unknown='ignore'))]),cat),('numeric',Pipeline([('imputer',SimpleImputer(strategy='median')),('scaler',StandardScaler())]),num)])
def base_result(which,path,features,df):
 return {'task':which,'features':features,'options':{c:sorted(df[c].dropna().astype(str).unique().tolist()) for c in features if df[c].dtype=='object'},'bounds':{c:[float(df[c].min()),float(df[c].max())] for c in features if pd.api.types.is_numeric_dtype(df[c])},'checksum':hashlib.sha256(path.read_bytes()).hexdigest(),'rows':len(df),'updated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'dataset_duplicates':int(df.duplicated().sum())}
def commit(which,best,info):
 # write versioned artifacts first; replace pointers only once both are serialized
 v=uuid.uuid4().hex[:12]; model_file=SAV/f'{which}_{v}.joblib';metric_file=MET/f'{which}_{v}.json'
 joblib.dump(best,model_file);metric_file.write_text(json.dumps(info,indent=2,default=str),encoding='utf-8')
 # Publish the pointer last, atomically; readers then select matching model and metrics.
 tmp_meta=MET/f'{which}.json.tmp';tmp_meta.write_text(json.dumps(info,indent=2,default=str),encoding='utf-8')
 os.replace(tmp_meta,MET/f'{which}.json')
 tmp_pointer=SAV/f'{which}.pointer.tmp';tmp_pointer.write_text(model_file.name,encoding='utf-8')
 os.replace(tmp_pointer,SAV/f'{which}.pointer')
 return info

def train_classification(which):
 df,path=read_csv(which); target='Crop' if which=='crop' else 'Fertilizer';features=COLS+(['Crop'] if which=='fertilizer' else [])
 required=features+[target];missing=set(required)-set(df.columns)
 if missing:raise ValueError(f'Missing columns: {sorted(missing)}')
 df=df.dropna(subset=[target]).copy();X=df[features];y=df[target]
 counts=y.value_counts();strat=y if counts.min()>=2 else None
 xtr,xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=SEED,stratify=strat)
 models={'Logistic Regression':LogisticRegression(max_iter=1500),'KNN':KNeighborsClassifier(n_neighbors=5),'Decision Tree':DecisionTreeClassifier(random_state=SEED),'Random Forest':RandomForestClassifier(n_estimators=120,random_state=SEED,n_jobs=-1)}
 info=base_result(which,path,features,df);info.update({'classes':sorted(y.astype(str).unique()),'class_distribution':counts.to_dict(),'models':{},'selection_metric':'macro_f1'})
 winners=[]
 for name,algorithm in models.items():
  pipe=Pipeline([('preprocessor',prep(X)),('model',algorithm)]);start=time.perf_counter();pipe.fit(xtr,ytr);duration=time.perf_counter()-start
  pred=pipe.predict(xte);pr,re,f1,_=precision_recall_fscore_support(yte,pred,average='macro',zero_division=0)
  labels=sorted(y.unique().tolist());info['models'][name]={'accuracy':float(accuracy_score(yte,pred)),'precision':float(pr),'recall':float(re),'macro_f1':float(f1),'training_seconds':round(duration,4),'confusion_matrix':confusion_matrix(yte,pred,labels=labels).tolist(),'labels':labels}
  winners.append((float(f1),name,pipe))
 _,name,best=max(winners,key=lambda r:r[0]);info['best_model']=name;return commit(which,best,info)

def train_crop_models():return train_classification('crop')
def train_fertilizer_models():return train_classification('fertilizer')
def train_yield_models():
 df,path=read_csv('yield');target='Yield(production per unit area)'
 if target not in df:raise ValueError('Missing yield target')
 # Production mathematically determines yield. Fertilizer/Pesticide often encode applied amounts dependent on area; omit.
 features=[c for c in df.columns if c not in [target,'Production','Fertilizer','Pesticide']]; numeric=[c for c in features if pd.api.types.is_numeric_dtype(df[c])]
 for col in numeric:df[col]=pd.to_numeric(df[col],errors='coerce')
 df[target]=pd.to_numeric(df[target],errors='coerce');df=df.dropna(subset=[target]).copy();X=df[features];y=df[target]
 xtr,xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=SEED)
 # Runtime-limited baseline: cap training subset, keep untouched holdout unchanged.
 if len(xtr)>4500:
  xtr=xtr.sample(n=4500,random_state=SEED);ytr=ytr.loc[xtr.index]
 models={'Linear Regression':LinearRegression(),'KNN':KNeighborsRegressor(n_neighbors=5),'Decision Tree':DecisionTreeRegressor(random_state=SEED),'Random Forest':RandomForestRegressor(n_estimators=24,max_depth=18,random_state=SEED,n_jobs=-1)}
 info=base_result('yield',path,features,df);info.update({'models':{},'selection_metric':'cross_validated_rmse','target_unit':'unspecified in supplied dataset; check dataset provenance','excluded_leakage_features':['Production','Fertilizer','Pesticide'],'training_rows':len(xtr),'training_sampling_note':'Reproducible 4500-row training subset used for computational feasibility; untouched 20% holdout test covers full dataset.'})
 winners=[]
 for name,algorithm in models.items():
  pipe=Pipeline([('preprocessor',prep(X)),('model',algorithm)]);start=time.perf_counter()
  # use 3-fold CV for practical execution time, on training partition only
  scores=-cross_val_score(pipe,xtr,ytr,cv=KFold(n_splits=3,shuffle=True,random_state=SEED),scoring='neg_root_mean_squared_error',n_jobs=1)
  pipe.fit(xtr,ytr);pred=pipe.predict(xte);duration=time.perf_counter()-start
  mae=mean_absolute_error(yte,pred);mse=mean_squared_error(yte,pred)
  info['models'][name]={'mae':float(mae),'mse':float(mse),'rmse':float(np.sqrt(mse)),'r2':float(r2_score(yte,pred)),'cv_rmse':float(scores.mean()),'cv_rmse_folds':scores.tolist(),'training_seconds':round(duration,4)}
  winners.append((float(scores.mean()),name,pipe,pred))
 _,name,best,bestpred=min(winners,key=lambda r:r[0]);info['best_model']=name
 info['plots_data']={'actual':yte.iloc[:250].tolist(),'predicted':bestpred[:250].tolist(),'residual':(yte.to_numpy()[:250]-bestpred[:250]).tolist()}
 return commit('yield',best,info)
@lru_cache(maxsize=12)
def _load_artifacts(model_path,metrics_path):
 return joblib.load(model_path),json.loads(Path(metrics_path).read_text(encoding='utf-8'))

def load(which):
 pointer=SAV/f'{which}.pointer'
 if not pointer.exists():raise FileNotFoundError(f'{which} model not trained. Run python -m ml.train_all.')
 name=pointer.read_text(encoding='utf-8').strip()
 if not name.startswith(f'{which}_') or not name.endswith('.joblib') or Path(name).name!=name:
  raise ValueError('Invalid saved-model pointer')
 metadata=MET/(Path(name).stem+'.json')
 if not metadata.exists():metadata=MET/f'{which}.json'  # legacy checkpoints
 if not metadata.exists():raise FileNotFoundError(f'{which} model metrics are missing')
 return _load_artifacts(str(SAV/name),str(metadata))

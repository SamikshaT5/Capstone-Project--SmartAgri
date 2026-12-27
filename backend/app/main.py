import os,json,uuid,datetime,io,math
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Any
from fastapi import FastAPI,HTTPException,Depends,Header,BackgroundTasks,Request
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,Field,field_validator
from sqlalchemy import create_engine,Column,Integer,String,Text,DateTime,inspect,text
from sqlalchemy.orm import declarative_base,sessionmaker
from ml.training import load,read_csv,train_crop_models,train_fertilizer_models,train_yield_models,COLS,MET
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[2]/'.env')
load_dotenv(Path(__file__).resolve().parents[1]/'.env', override=True)
ROOT=Path(__file__).resolve().parents[1];engine=create_engine(os.getenv('DATABASE_URL',f'sqlite:///{ROOT}/agriculture.db'),connect_args={'check_same_thread':False});DB=sessionmaker(bind=engine);Base=declarative_base()
class Prediction(Base):
 __tablename__='prediction_history';owner=Column(String,index=True);id=Column(Integer,primary_key=True);kind=Column(String);inputs=Column(Text);result=Column(Text);created_at=Column(DateTime,default=datetime.datetime.utcnow)
class Report(Base):
 __tablename__='farm_reports';owner=Column(String,index=True);id=Column(Integer,primary_key=True);data=Column(Text);created_at=Column(DateTime,default=datetime.datetime.utcnow)
class TrainingJob(Base):
 __tablename__='model_training_jobs';id=Column(String,primary_key=True);kind=Column(String);status=Column(String);error=Column(Text);created_at=Column(DateTime,default=datetime.datetime.utcnow)
class ModelVersion(Base):
 __tablename__='model_versions';id=Column(Integer,primary_key=True);kind=Column(String);metadata_json=Column(Text);created_at=Column(DateTime,default=datetime.datetime.utcnow)
Base.metadata.create_all(engine)
# Preserve legacy records without exposing unassigned data to new accounts.
with engine.begin() as conn:
 for table in ('prediction_history','farm_reports'):
  if 'owner' not in {c['name'] for c in inspect(conn).get_columns(table)}:
   conn.execute(text(f'ALTER TABLE {table} ADD COLUMN owner VARCHAR'))
  conn.execute(text(f'CREATE INDEX IF NOT EXISTS ix_{table}_owner ON {table} (owner)'))
@asynccontextmanager
async def lifespan(app):yield
app=FastAPI(title='Smart Agriculture API',lifespan=lifespan)
from app.auth import install
current_user=install(app,Base,DB)
def owner(request:Request):
 name=current_user(request)
 if not name:raise HTTPException(401,"Login required")
 return name
Base.metadata.create_all(engine)
app.add_middleware(CORSMiddleware,allow_origins=os.getenv('FRONTEND_ORIGINS','http://localhost:5173').split(','),allow_methods=['GET','POST'],allow_headers=['*'])
def db():
 session=DB()
 try:yield session
 finally:session.close()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
class PredictionInput(BaseModel):
 inputs:dict[str,Any]
 @field_validator('inputs')
 @classmethod
 def nonempty(cls,v):
  if not v:raise ValueError('Inputs are required')
  return v
class ReportInput(BaseModel):
 prediction_ids:list[int]=Field(min_length=1,max_length=10)
@app.get('/api/health')
def health():return {'status':'ok','timestamp':now()}
@app.get('/api/config/options')
def options():
 result={}
 for kind in ('crop','fertilizer','yield'):
  try:
   _,meta=load(kind);result[kind]={'features':meta['features'],'options':meta['options'],'bounds':meta['bounds'],'target_unit':meta.get('target_unit')}
  except FileNotFoundError:
   try:
    df,_=read_csv(kind);result[kind]={'available_columns':list(df.columns),'status':'not_trained'}
   except FileNotFoundError:result[kind]={'status':'dataset_missing'}
 return result
@app.get('/api/models/status')
def status():
 r={}
 for kind in ('crop','fertilizer','yield'):
  try:_,m=load(kind);r[kind]={'trained':True,'best_model':m['best_model'],'checksum':m['checksum'],'updated_at':m['updated_at']}
  except FileNotFoundError:r[kind]={'trained':False}
 return r
@app.get('/api/models/{kind}/metrics')
def metrics(kind:str):
 if kind not in ('crop','fertilizer','yield'):raise HTTPException(404,'Unknown model')
 try:return load(kind)[1]
 except FileNotFoundError as e:raise HTTPException(503,str(e))
@app.get('/api/models/{kind}/confusion-matrix')
def matrix(kind:str):
 if kind not in ('crop','fertilizer'):raise HTTPException(404,'Only classification has confusion matrices')
 return {'models':{n:{'matrix':v['confusion_matrix'],'labels':v['labels']} for n,v in metrics(kind)['models'].items()}}
@app.get('/api/models/yield/plots-data')
def plots():return metrics('yield')['plots_data']
@app.post('/api/predict/{kind}')
def predict(kind:str,payload:PredictionInput,s=Depends(db),user=Depends(owner)):
 if kind not in ('crop','fertilizer','yield'):raise HTTPException(404,'Unknown prediction type')
 try:model,meta=load(kind)
 except FileNotFoundError as e:raise HTTPException(503,str(e))
 values=payload.inputs;features=meta['features'];missing=[c for c in features if c not in values or values[c] is None or values[c]=='']
 if missing:raise HTTPException(422,{'missing_features':missing})
 cleaned={}
 for c in features:
  if c in meta['options']:
   if str(values[c]) not in meta['options'][c]:raise HTTPException(422,f'Unsupported {c}: {values[c]}')
   cleaned[c]=str(values[c])
  else:
   try:val=float(values[c])
   except (ValueError,TypeError):raise HTTPException(422,f'{c} must be numeric')
   lo,hi=meta['bounds'][c]
   if isinstance(values[c],bool) or not math.isfinite(val) or not lo<=val<=hi:raise HTTPException(422,f'{c} must be a finite number between {lo} and {hi}')
   cleaned[c]=val
 import pandas as pd
 try:
  df=pd.DataFrame([cleaned],columns=features)
  prediction=model.predict(df)[0]
  output=prediction.item() if hasattr(prediction,'item') else prediction
  if isinstance(output,(float,int)) and not math.isfinite(output):raise ValueError('Model returned a non-finite prediction')
  confidence=float(model.predict_proba(df).max()) if hasattr(model,'predict_proba') else None
 except Exception as e:raise HTTPException(500,'Model inference error') from e
 result={'prediction':output,'model':meta['best_model'],'confidence':confidence,'target_unit':meta.get('target_unit'),'limits':'Statistical estimate only; not field-validated agricultural advice.'}
 record=Prediction(owner=user,kind=kind,inputs=json.dumps(cleaned),result=json.dumps(result));s.add(record);s.commit();s.refresh(record)
 return {'id':record.id,'type':kind,'inputs':cleaned,**result}
@app.get('/api/history')
def history(s=Depends(db),user=Depends(owner)):
 return [{'id':x.id,'type':x.kind,'inputs':json.loads(x.inputs),'result':json.loads(x.result),'created_at':x.created_at.isoformat()} for x in s.query(Prediction).filter_by(owner=user).order_by(Prediction.id.desc()).limit(100)]
@app.post('/api/reports')
def create_report(data:ReportInput,s=Depends(db),user=Depends(owner)):
 items=s.query(Prediction).filter_by(owner=user).filter(Prediction.id.in_(data.prediction_ids)).all()
 if len(items)!=len(set(data.prediction_ids)):raise HTTPException(404,'One or more predictions not found')
 content={'created_at':now(),'predictions':[{'id':x.id,'kind':x.kind,'inputs':json.loads(x.inputs),'result':json.loads(x.result)} for x in items],'limitations':'Crop, fertilizer, and yield use separate training tasks and must not be treated as a joined farm forecast.'}
 record=Report(owner=user,data=json.dumps(content));s.add(record);s.commit();s.refresh(record);return {'id':record.id,**content}
@app.get('/api/reports')
def reports(s=Depends(db),user=Depends(owner)):
 return [{'id':x.id,'created_at':x.created_at.isoformat()} for x in s.query(Report).filter_by(owner=user).order_by(Report.id.desc()).limit(100)]
@app.get('/api/reports/{rid}')
def report(rid:int,s=Depends(db),user=Depends(owner)):
 rec=s.query(Report).filter_by(id=rid,owner=user).first()
 if not rec:raise HTTPException(404,'Report not found')
 return {'id':rec.id,**json.loads(rec.data)}
@app.get('/api/reports/{rid}/pdf')
def pdf(rid:int,language:str='en',s=Depends(db),user=Depends(owner)):
 if language not in ('en','hi','mr'):raise HTTPException(422,'Invalid language')
 info=report(rid,s,user);from reportlab.pdfgen import canvas
 from reportlab.pdfbase import pdfmetrics
 from reportlab.pdfbase.ttfonts import TTFont
 buff=io.BytesIO();p=canvas.Canvas(buff,pagesize=(595,842));font='Helvetica'
 # install a Devanagari font in backend/fonts/ for script shaping support (see README)
 if language!='en':
  try:
   from reportlab.pdfbase import pdfmetrics
   fontpath=ROOT/'fonts'/'NotoSansDevanagari-Regular.ttf';pdfmetrics.registerFont(TTFont('Devanagari',str(fontpath)));font='Devanagari'
  except Exception:raise HTTPException(503,'Devanagari PDF font not installed; see README')
 p.setFont(font,13);heading={'en':'Smart Agriculture Farm Report','hi':'स्मार्ट कृषि फार्म रिपोर्ट','mr':'स्मार्ट कृषी फार्म अहवाल'}[language];p.drawString(36,800,heading);p.setFont(font,9);y=768
 for item in info['predictions']:
  for line in [f"{item['kind']}: {item['result']['prediction']}",*[f'{k}: {v}' for k,v in item['inputs'].items()]]:
   if y<60:p.showPage();p.setFont(font,9);y=800
   p.drawString(40,y,str(line)[:105]);y-=16
 p.drawString(36,max(45,y-20),'ML estimates; verify locally before farm decisions.');p.save();buff.seek(0)
 return StreamingResponse(buff,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename=report-{rid}.pdf'})
def admin(authorization:str|None=Header(None)):
 expected=os.getenv('ADMIN_TOKEN')
 if not expected or authorization!=f'Bearer {expected}':raise HTTPException(401,'Admin authentication required')
def execute_job(jid,kind):
 with DB() as s:
  j=s.get(TrainingJob,jid);j.status='running';s.commit()
 try:
  data={'crop':train_crop_models,'fertilizer':train_fertilizer_models,'yield':train_yield_models}[kind]();status='completed';error=None
 except Exception as e:status='failed';error=str(e);data=None
 with DB() as s:
  j=s.get(TrainingJob,jid);j.status=status;j.error=error
  if data:s.add(ModelVersion(kind=kind,metadata_json=json.dumps({'checksum':data['checksum'],'model':data['best_model']})))
  s.commit()
@app.post('/api/admin/models/{kind}/retrain',dependencies=[Depends(admin)])
def retrain(kind:str,tasks:BackgroundTasks,s=Depends(db)):
 if kind not in ('crop','fertilizer','yield'):raise HTTPException(404,'Unknown model')
 if s.query(TrainingJob).filter(TrainingJob.kind==kind,TrainingJob.status.in_(['queued','running'])).first():raise HTTPException(409,'Training already queued or running')
 jid=uuid.uuid4().hex;s.add(TrainingJob(id=jid,kind=kind,status='queued'));s.commit();tasks.add_task(execute_job,jid,kind);return {'job_id':jid,'status':'queued'}
@app.get('/api/admin/training-jobs/{jid}',dependencies=[Depends(admin)])
def job(jid:str,s=Depends(db)):
 j=s.get(TrainingJob,jid)
 if not j:raise HTTPException(404,'Job not found')
 return {'id':j.id,'kind':j.kind,'status':j.status,'error':j.error}

# Serve the built React application from the same server as the API.
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
DIST=ROOT.parent/'frontend'/'dist'
if (DIST/'index.html').is_file():
 app.mount('/assets',StaticFiles(directory=DIST/'assets'),name='assets')
 @app.get('/{path:path}',include_in_schema=False)
 def frontend(path:str):
  if path.startswith('api/'):raise HTTPException(404,'Not found')
  return FileResponse(DIST/'index.html')

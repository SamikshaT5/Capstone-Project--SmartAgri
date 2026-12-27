from ml.training import load,read_csv

def test_datasets():
 d,_=read_csv('crop');assert 'Crop' in d and 'Fertilizer' in d and 'Link' not in d
 d,_=read_csv('yield');assert 'Yield(production per unit area)' in d

def test_all_models():
 for kind in ('crop','fertilizer','yield'):
  pipeline,m=load(kind);assert len(m['models'])==4
  assert m['best_model'] in m['models'];assert hasattr(pipeline,'predict')
  if kind=='yield':assert m['best_model']==min(m['models'],key=lambda n:m['models'][n]['cv_rmse'])
  else:assert m['best_model']==max(m['models'],key=lambda n:m['models'][n]['macro_f1'])

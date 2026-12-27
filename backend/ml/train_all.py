from .training import train_crop_models,train_fertilizer_models,train_yield_models
if __name__=='__main__':
 for fn in (train_crop_models,train_fertilizer_models,train_yield_models):
  result=fn();print(result['task'],result['best_model'],{n:round(m.get('macro_f1',m.get('cv_rmse')),5) for n,m in result['models'].items()},flush=True)

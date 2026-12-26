"""Moirai 2.0 in an isolated Uni2TS environment (weights: CC BY-NC 4.0)."""
from functools import lru_cache
from models.forecasting.external import _validate

MODEL_ID='Salesforce/moirai-2.0-R-small'
REVISION='30f43ff08c8494f4943ae1521e9d4e94a0fbb389'

@lru_cache(maxsize=1)
def _load(local_files_only):
    from uni2ts.model.moirai2 import Moirai2Module
    return Moirai2Module.from_pretrained(MODEL_ID,revision=REVISION,local_files_only=local_files_only)


def moirai_forecast(history,horizon,*,start,freq='M',local_files_only=False):
    import numpy as np
    import pandas as pd
    from gluonts.dataset.common import ListDataset
    from uni2ts.model.moirai2 import Moirai2Forecast
    values=_validate(history,horizon)
    data=ListDataset([{'start':pd.Period(start,freq=freq),'target':np.asarray(values,dtype=np.float32)}],freq=freq)
    model=Moirai2Forecast(module=_load(local_files_only),prediction_length=horizon,
                          context_length=len(values),target_dim=1,feat_dynamic_real_dim=0,past_feat_dynamic_real_dim=0)
    forecast=next(model.create_predictor(batch_size=1,device='cpu').predict(data))
    levels=[0.1,0.5,0.9]
    q=np.stack([forecast.quantile(str(level)) for level in levels],axis=1)
    return {'point':q[:,1].tolist(),'quantiles':q.tolist(),'levels':levels,'model_id':MODEL_ID,'revision':REVISION}

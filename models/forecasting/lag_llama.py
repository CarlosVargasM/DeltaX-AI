"""Lag-Llama inference with pinned upstream source and restricted weights-only checkpoint."""
from models.forecasting.external import _validate

MODEL_ID = 'time-series-foundation-models/Lag-Llama'
REVISION = '72dcfc29da106acfe38250a60f4ae29d1e56a3d9'
SOURCE_COMMIT = 'df7531a83a19b3c6a0222d703ca9bf59ef7a6ab9'
LAGS = [0,7,8,10,11,12,13,14,19,20,21,22,23,24,26,27,28,29,30,34,35,36,46,47,48,50,51,52,55,57,58,59,60,61,70,71,72,83,94,95,96,102,103,104,117,118,119,120,121,142,143,144,154,155,156,166,167,168,177,178,179,180,181,334,335,336,362,363,364,502,503,504,670,671,672,718,719,720,726,727,728,1090,1091,1092]

def lag_llama_forecast(history, horizon, start, freq='M', local_files_only=False):
    import torch
    import numpy as np
    import pandas as pd
    from huggingface_hub import hf_hub_download
    from gluonts.torch.distributions.studentT import StudentTOutput
    from gluonts.torch.modules.loss import NegativeLogLikelihood
    from gluonts.dataset.common import ListDataset
    from lag_llama.gluon.estimator import LagLlamaEstimator
    values = _validate(history,horizon)
    estimator = LagLlamaEstimator(prediction_length=horizon,context_length=32,input_size=1,
        n_layer=8,n_head=9,n_embd_per_head=16,max_context_length=2048,
        scaling='robust',time_feat=True,dropout=0,batch_size=1,
        num_parallel_samples=100,device=torch.device('cpu'))
    if estimator.lags_seq != LAGS:
        raise ValueError('upstream lag configuration differs from pinned model')
    module = estimator.create_lightning_module(use_kv_cache=True)
    # The repository's converted safetensors uses a different parameter layout.
    # Load the original pinned checkpoint in restricted weights-only mode.
    path = hf_hub_download(MODEL_ID,'lag-llama.ckpt',revision=REVISION,local_files_only=local_files_only)
    torch.serialization.add_safe_globals([StudentTOutput,NegativeLogLikelihood,set])
    checkpoint = torch.load(path,map_location='cpu',weights_only=True)
    module.load_state_dict(checkpoint['state_dict'],strict=True)
    module.eval()
    data = ListDataset([{'start':pd.Period(start,freq=freq),'target':np.asarray(values,dtype=np.float32)}],freq=freq)
    torch.manual_seed(0)
    forecast = next(estimator.create_predictor(estimator.create_transformation(),module).predict(data,num_samples=100))
    levels=[0.1,0.5,0.9]
    q=np.stack([forecast.quantile(level) for level in levels],axis=1)
    return {'point':q[:,1].tolist(),'quantiles':q.tolist(),'levels':levels,
            'model_id':MODEL_ID,'revision':REVISION,'context_length':32,'samples':100,'seed':0,
            'weight_format':'restricted_weights_only_checkpoint','source_commit':SOURCE_COMMIT}

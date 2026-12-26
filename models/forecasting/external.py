"""Research inference; explicit sources, checkpoints, no silent fallback."""
import math
from functools import lru_cache

TIMESFM_ID = 'google/timesfm-2.5-200m-pytorch'
TIMESFM_REVISION = '1d952420fba87f3c6dee4f240de0f1a0fbc790e3'
CHRONOS_ID = 'amazon/chronos-t5-small'
CHRONOS_REVISION = '9f3b5a35068afff053d560264a07c79f8f777a53'
CHRONOS3_ID = 'amazon/chronos-3-tiny'
CHRONOS3_REVISION = '54f1ce6f9b179e4d276c025ba91ccb17c93df235'


def _validate(history, horizon):
    if isinstance(horizon, bool) or not isinstance(horizon, int) or horizon < 1:
        raise ValueError('horizon must be a positive integer')
    values = [float(x) for x in history]
    if not values or not all(math.isfinite(x) for x in values):
        raise ValueError('finite nonempty history required')
    return values


@lru_cache(maxsize=2)
def _timesfm(model_id, revision, local_files_only):
    import timesfm
    return timesfm.TimesFM_2p5_200M_torch.from_pretrained(
        model_id, revision=revision, local_files_only=local_files_only)


def timesfm_forecast(history, horizon, *, model_id=TIMESFM_ID, revision=TIMESFM_REVISION, local_files_only=False):
    import numpy as np
    import timesfm
    values = _validate(history, horizon)
    model = _timesfm(model_id, revision, local_files_only)
    # The upstream implementation uses context/output patches of 32/128.
    context = max(32, math.ceil(len(values) / 32) * 32)
    max_horizon = max(128, math.ceil(horizon / 128) * 128)
    model.compile(timesfm.ForecastConfig(max_context=context, max_horizon=max_horizon,
                                          normalize_inputs=True, infer_is_positive=False,
                                          fix_quantile_crossing=True))
    point, raw = model.forecast(horizon=horizon, inputs=[np.asarray(values, dtype=float)])
    return {'point': point[0].tolist(), 'quantiles': raw[0, :, 1:].tolist(),
            'levels': [i / 10 for i in range(1, 10)], 'model_id': model_id, 'revision': revision}


@lru_cache(maxsize=4)
def _chronos(model_id, revision, device, local_files_only):
    import torch
    from chronos import BaseChronosPipeline
    return BaseChronosPipeline.from_pretrained(model_id, revision=revision,
        device_map=device, torch_dtype=torch.float32, local_files_only=local_files_only)


def chronos_forecast(history, horizon, device='cpu', *, model_id=CHRONOS_ID, revision=CHRONOS_REVISION, local_files_only=False, seed=0):
    import torch
    values = _validate(history, horizon)
    model = _chronos(model_id, revision, device, local_files_only)
    tensor = torch.tensor(values, dtype=torch.float32)
    from chronos import Chronos3Pipeline
    if isinstance(model, Chronos3Pipeline):
        tensor = tensor.reshape(1, 1, -1)
    levels = [0.1, 0.5, 0.9]
    with torch.random.fork_rng(devices=[]), torch.inference_mode():
        torch.manual_seed(seed)
        quantiles, mean = model.predict_quantiles(tensor, prediction_length=horizon, quantile_levels=levels)
    q = quantiles[0].detach().cpu().reshape(horizon, len(levels))
    return {'point': q[:, 1].tolist(), 'quantiles': q.tolist(), 'levels': levels,
            'model_id': model_id, 'revision': revision}


def chronos3_forecast(history, horizon, **kwargs):
    return chronos_forecast(history, horizon, model_id=CHRONOS3_ID, revision=CHRONOS3_REVISION, **kwargs)

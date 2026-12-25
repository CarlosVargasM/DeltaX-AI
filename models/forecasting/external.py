def timesfm_forecast(history, horizon):
    import numpy as np
    import timesfm
    model = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
    model.compile(timesfm.ForecastConfig(max_context=0, max_horizon=0, normalize_inputs=True, infer_is_positive=False, fix_quantile_crossing=True))
    point, quantiles = model.forecast(horizon=horizon, inputs=[np.asarray(history, dtype=float)])
    return {"point": point[0].tolist(), "quantiles": quantiles[0].tolist()}

def chronos_forecast(history, horizon, device="cpu"):
    import torch
    from chronos import ChronosPipeline
    model = ChronosPipeline.from_pretrained("amazon/chronos-t5-small", device_map=device, torch_dtype=torch.float32)
    samples = model.predict(torch.tensor(history, dtype=torch.float32), prediction_length=horizon)
    q = torch.quantile(samples[0].float(), torch.tensor([0.1,0.5,0.9], device=samples.device), dim=0)
    return {"point": q[1].tolist(), "quantiles": q.T.tolist(), "levels":[0.1,0.5,0.9]}

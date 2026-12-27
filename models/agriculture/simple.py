"""Reproduce the SNU SIMPLE implementation's published tomato notebook."""
import importlib.util
from pathlib import Path

SOURCE='https://github.com/ataraxno/SIMPLE_crop_model/tree/0a3eb21e73cd43d85a2dcc671ec57a5a15ba0598'
def compare_reference(source_dir):
    import numpy as np
    import pandas as pd
    root=Path(source_dir)
    spec=importlib.util.spec_from_file_location('upstream_simple_crop',root/'SIMPLE/crop.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    crop=pd.read_csv(root/'SIMPLE/params/crop_params.csv',index_col='Crop').loc['Tomato'].values[0,1:]
    soil=pd.read_csv(root/'SIMPLE/params/soil_params.csv',index_col='Crop').loc['Tomato'].values[0,4:]
    weather=pd.read_csv(root/'sample_input/UFGA9601.txt',index_col='DATE',sep=r'\s+').iloc[:-1,:3].copy()
    weather['CO2']=400
    y,tt,biomass,days,solar=mod.Crop(crop,soil).run(weather[['TMAX','TMIN','SRAD','CO2']].values)
    expected=pd.read_csv(root/'results/SIMPLE_tomato_out.csv')
    if not np.array_equal(np.asarray(days),expected['date'].values):
        raise ValueError('reference dates differ')
    errors={k:float(np.max(np.abs(np.asarray(actual)-expected[k].values))) for k,actual in [('cum_temp',tt),('biomass',biomass),('solar',solar)]}
    expected_y=float(expected['yield'].dropna().iloc[-1])
    errors['yield']=abs(float(y)-expected_y)
    if not all(np.isfinite(v) and v<1e-8 for v in errors.values()):
        raise ValueError('reference numerical mismatch')
    return {'status':'reference_executed','source':SOURCE,'license':'Apache-2.0','days':len(days),
            'yield':float(y),'reference_yield':expected_y,'final_biomass':float(biomass[-1]),
            'max_abs_errors':errors,'limitations':['Independent implementation, not original model validation','ARID hardcoded to zero: water stress absent','fCO2 undefined at CO2 <350 or exactly 700','Reference units not inferred']}
if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser();p.add_argument('source_dir');p.add_argument('--output',required=True);a=p.parse_args()
    Path(a.output).write_text(json.dumps(compare_reference(a.source_dir),indent=2)+'\n')



def simulate(source_dir, crop_parameters, soil_parameters, weather):
    """Execute the pinned upstream Crop.run with model-native arrays."""
    import numpy as np
    root = Path(source_dir)
    spec = importlib.util.spec_from_file_location('upstream_simple_crop', root/'SIMPLE/crop.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    y, tt, biomass, days, solar = mod.Crop(np.asarray(crop_parameters), np.asarray(soil_parameters)).run(
        np.asarray(weather))
    return {'yield':float(y), 'days':len(days), 'final_biomass':float(biomass[-1])}

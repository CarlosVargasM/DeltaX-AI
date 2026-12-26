"""Rerun selected reference fixtures; never imply territorial calibration."""
import argparse
import importlib
import json
from pathlib import Path
import sys


def run(name, args):
    if name=='AquaCrop-OSPy':
        from models.agriculture.aquacrop import reference_example
        return reference_example()
    if name=='RothC_Py':
        from models.carbon.rothc import compare_reference
        if args.rothc_dir is None: raise ValueError('supply pinned upstream RothC fixture directory')
        return compare_reference(args.rothc_dir)
    if name=='DSSAT':
        from models.agriculture.dssat import smoke_example
        return smoke_example()
    if name=='Banana-N':
        from models.agriculture.banana_n import simulate
        if args.banana_dir is None: raise ValueError('supply pinned ag-cube-cm source directory')
        root=Path(args.banana_dir).resolve()
        sys.path.insert(0,str(root/'src'))
        sys.path.insert(0,str(root/'example_test'))
        module=importlib.import_module('test_banana_n_module')
        fixture=simulate(module.make_weather_slice(),module.make_soil_slice(),module.make_config(),simulation_id='deltax-reference')
        return {'status':'executed','fixture':'seeded upstream synthetic inputs','adapter_result':fixture}
    raise ValueError(f'unknown model {name}')


def main():
    p=argparse.ArgumentParser();p.add_argument('model',choices=['AquaCrop-OSPy','RothC_Py','Banana-N','DSSAT']);p.add_argument('--rothc-dir');p.add_argument('--banana-dir');p.add_argument('--output',required=True);args=p.parse_args()
    o=run(args.model,args);Path(args.output).write_text(json.dumps(o,indent=2)+'\n',encoding='utf-8');print(json.dumps(o,indent=2))

if __name__=='__main__': main()

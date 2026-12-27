"""DSSATTools 2.1.6 adapter for running its packaged DSSAT executable."""
from importlib.metadata import version


def simulate(soil,weather,crop,management):
    from DSSATTools import DSSAT
    runner=DSSAT()
    runner.setup()
    try:
        runner.run(soil,weather,crop,management,verbose=False)
        return {key:table.copy() for key,table in runner.output.items()}
    finally:
        runner.close()


def smoke_example():
    """Explicit simulated weather fixture, not observed weather nor calibrated yield."""
    import pandas as pd
    import numpy as np
    from datetime import datetime
    from DSSATTools import Weather, SoilProfile, Crop, Management
    dates=pd.date_range('2020-01-01','2021-12-31',freq='D')
    weather=pd.DataFrame({'TMIN':18.,'TMAX':29.,'SRAD':19.,'RAIN':np.where(np.arange(len(dates))%4==0,20.,0.)},index=dates)
    weather=Weather(weather,{k:k for k in weather.columns},lat=13.7,lon=-89.2,elev=500)
    outputs=simulate(SoilProfile(default_class='SIL'),weather,Crop('maize'),Management(planting_date=datetime(2020,5,1)))
    if 'PlantGro' not in outputs or outputs['PlantGro'].empty:
        raise ValueError('PlantGro output is missing')
    result={'status':'executed','implementation':'DSSATTools packaged DSSAT executable','version':version('DSSATTools'), 'fixture':'Synthetic daily weather and default silty loam soil; no territorial yield claim.', 'crop':'maize','tables':{k:len(v) for k,v in outputs.items()}}
    if 'GWAD' in outputs['PlantGro']:
        result['final_GWAD_kg_ha']=float(outputs['PlantGro']['GWAD'].iloc[-1])
        result['GWAD_note']='simulated maize grain dry weight, not observed yield'
    return result


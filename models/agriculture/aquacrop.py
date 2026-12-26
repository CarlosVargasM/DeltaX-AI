"""AquaCrop-OSPy adapter (independent Python implementation; not official FAO v7.3)."""
from importlib.metadata import version


def simulate(weather_path, start, end, soil_type, crop_name, planting_date, initial_water='FC'):
    from aquacrop import AquaCropModel, Soil, Crop, InitialWaterContent
    from aquacrop.utils import prepare_weather
    model=AquaCropModel(sim_start_time=start,sim_end_time=end,
        weather_df=prepare_weather(str(weather_path)),soil=Soil(soil_type=soil_type),
        crop=Crop(crop_name,planting_date=planting_date),
        initial_water_content=InitialWaterContent(value=[initial_water]))
    model.run_model(till_termination=True)
    return model.get_simulation_results()


def reference_example():
    """Six seasons with the package's bundled Tunisia weather fixture."""
    from aquacrop.utils import get_filepath
    result=simulate(get_filepath('tunis_climate.txt'),'1979/10/01','1985/05/30','SandyLoam','Wheat','10/01')
    yields=result['Dry yield (tonne/ha)'].tolist()
    return {'implementation':'AquaCrop-OSPy','version':version('aquacrop'), 'fixture':'tunis_climate.txt',
            'location':'Tunisia reference fixture (not a DeltaX pilot)','crop':'Wheat','seasons':len(yields),
            'dry_yield_t_ha':yields,'status':'executed'}

"""Adapter to CGIAR Climate Data Hub ag-cube-cm Banana-N source.
Run in an isolated environment with the pinned upstream source installed.
"""
UPSTREAM_COMMIT='5b6f0cb212cba5e3e584f321331991fe23a20566'


def simulate(weather_slice, soil_slice, config, *, simulation_id):
    from ag_cube_cm.models.banana_n.base import BananaModel
    model=BananaModel(config)
    model.setup_working_directory(simulation_id)
    try:
        model.prepare_inputs(weather_slice,soil_slice)
        model.run_simulation()
        if not model.history:
            raise RuntimeError('no simulated history')
        return {'outputs':model.collect_outputs(),'weeks':len(model.history),
                'planting_date':str(model.planting_date),'upstream_commit':UPSTREAM_COMMIT,
                'density_note':'Pinned upstream reads plantingDensity fallback 1300 plants/ha; verify density before territorial use.'}
    finally:
        model.cleanup_working_directory()

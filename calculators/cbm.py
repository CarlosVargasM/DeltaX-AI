"""CBM-CFS3 via the Canadian Forest Service native libcbm library.

Stocks are summed over biomass and dead organic matter, excluding atmospheric
and product pools. The territorial calculator compares consecutive annual
stock endpoints for an inventory supplied by the internal provider.
"""
from pathlib import Path
import hashlib
import numpy as np
from calculators.carbon_models import positive

REV="079db33150859ccf46101621dfd02422f6518f61"
VERSION="2.10.4"
BIOMASS=tuple(f"{wood}{part}" for wood in ("Softwood","Hardwood")
              for part in ("Merch","Foliage","Other","CoarseRoots","FineRoots"))
DOM=("AboveGroundVeryFastSoil","BelowGroundVeryFastSoil","AboveGroundFastSoil",
     "BelowGroundFastSoil","MediumSoil","AboveGroundSlowSoil",
     "BelowGroundSlowSoil","SoftwoodStemSnag","SoftwoodBranchSnag",
     "HardwoodStemSnag","HardwoodBranchSnag")


def simulate(config_path,steps,*,defaults_db=None,cbm_parameters=None):
    from libcbm import __version__
    from libcbm.input.sit import sit_cbm_factory
    from libcbm.model.cbm import cbm_simulator
    from libcbm.model.cbm.cbm_output import CBMOutput
    if __version__!=VERSION:
        raise ValueError("Pinned libcbm version required")
    if isinstance(steps,bool) or int(steps)!=steps or steps<1:
        raise ValueError("Positive annual timestep count required")
    # Use the explicit provider-supplied defaults DB when transferring outside
    # Canada. The reference tutorial uses the package's Canadian defaults.
    opts={} if defaults_db is None else {"db_path":str(defaults_db)}
    sit=sit_cbm_factory.load_sit(str(config_path),**opts)
    classifiers,inventory=sit_cbm_factory.initialize_inventory(sit)
    out=CBMOutput(density=False,classifier_map=sit.classifier_value_names,
                  disturbance_type_map=sit.disturbance_name_map)
    init_opts={} if cbm_parameters is None else {"parameters_factory":lambda: cbm_parameters}
    with sit_cbm_factory.initialize_cbm(sit,**init_opts) as cbm:
        processor=sit_cbm_factory.create_sit_rule_based_processor(sit,cbm)
        cbm_simulator.simulate(cbm,n_steps=int(steps),classifiers=classifiers,
              inventory=inventory,pre_dynamics_func=processor.pre_dynamics_func,
              reporting_func=out.append_simulation_result)
        stats=processor.sit_event_stats_by_timestep
    pools=out.pools.to_pandas()
    area=out.area.to_pandas().groupby("timestep")["area"].sum()
    stocks=pools.assign(biomass=pools[list(BIOMASS)].sum(axis=1),
                        dom=pools[list(DOM)].sum(axis=1)).groupby("timestep")[["biomass","dom"]].sum()
    stocks["total"]=stocks["biomass"]+stocks["dom"]
    stocks["area_ha"]=area
    if len(stocks)!=int(steps)+1 or not np.isfinite(stocks.to_numpy()).all():
        raise ValueError("Incomplete or invalid native CBM time series")
    return stocks,pools,stats


def reference():
    from libcbm import resources
    config=Path(resources.get_test_resources_dir())/"cbm3_tutorial2"/"sit_config.json"
    stocks,pools,stats=simulate(config,200)
    # Five numeric columns from the upstream notebook, cell pi.head().
    columns=("SoftwoodMerch","SoftwoodFoliage","BelowGroundSlowSoil",
             "SoftwoodStemSnag","SoftwoodBranchSnag")
    expected=np.array([
        [0,0,10529.242115,5568.605479,1544.809522],
        [.003124,.376897,5273.531854,2666.157167,666.417417],
        [.030782,1.867345,5278.708266,2553.024910,574.973378],
        [.117354,4.744316,5281.125622,2444.693447,496.077048],
        [.303283,9.168135,5281.488695,2340.959458,428.006664]
    ])
    actual=pools.loc[pools.timestep==0].sort_values("identifier").head(5)[list(columns)].to_numpy()
    max_error=float(np.max(np.abs(actual-expected)))
    if max_error>1e-4 or len(pools)!=40401:
        raise RuntimeError(f"Original CBM tutorial mismatch: {max_error}, {len(pools)} rows")
    change=float(stocks.loc[1,"total"]-stocks.loc[0,"total"])*44/12
    inputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(config.parent.iterdir()) if p.is_file()}
    return {"metric":"Variación de carbono ecosistémico, primer año del tutorial",
            "value":change,"unit":"t CO₂/año"}, {
        "upstream":"https://github.com/cat-cfs/libcbm_py/blob/"+REV+"/examples/cbm3_tutorial2.ipynb",
        "libcbm_version":VERSION,"input_sha256":inputs,"timesteps":200,
        "rows":len(pools),"published_columns":columns,"expected":expected.tolist(),
        "actual":actual.tolist(),"max_abs_error_t_C":max_error,
        "first_two_years":stocks.iloc[:2].to_dict(orient="index"),
        "last_year":stocks.iloc[-1].to_dict(),"scope":"Canadian reference: simulated ecosystem stock change, not gross photosynthesis or credits"}


def evaluate(area_ha,crop,location,*,provider):
    area=positive(area_ha)
    resolved=provider("CBM-CFS3",crop,location)
    if not resolved.get("provenance") or not resolved.get("scope"):
        raise ValueError("Regional inventory, growth curves, disturbance and provenance required")
    if not resolved.get("defaults_db"):
        raise ValueError("Region-specific model database required; no substitution with Canadian defaults")
    opts={k:resolved[k] for k in ("defaults_db","cbm_parameters") if k in resolved}
    stocks,_,_=simulate(resolved["config_path"],resolved["steps"],**opts)
    a,b=stocks.iloc[-2],stocks.iloc[-1]
    if abs(a.area_ha-b.area_ha)>max(a.area_ha,b.area_ha)*1e-10:
        raise ValueError("Comparable annual area required")
    if abs(area-b.area_ha)>area*1e-10 and resolved.get("representative_scenario") is not True:
        raise ValueError("Requested area differs from actual study inventory")
    value=(b.total-a.total)*area/positive(b.area_ha)*44/12
    return {"metric":"Variación anual de carbono ecosistémico CBM-CFS3",
            "value":float(value),"unit":"t CO₂/año"}, {
                "model":"CBM-CFS3","scope":resolved["scope"],
                "source_inputs":resolved["provenance"],"area_ha":area,
                "annual_endpoints":[a.to_dict(),b.to_dict()]}


def calculate(area_ha,crop,location,*,provider):
    return evaluate(area_ha,crop,location,provider=provider)[0]

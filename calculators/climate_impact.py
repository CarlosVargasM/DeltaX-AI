"""Native CLIMADA impact calculator (ETH Zurich), separately from carbon models.

A study-zone provider supplies exposure, hazard events with annual frequency,
and compatible vulnerability functions. A monetary loss cannot be inferred from
area or NDVI alone. Real and synthetic references are explicitly distinguished.
"""
import hashlib
from importlib.metadata import version
from pathlib import Path
import numpy as np
from calculators.carbon_models import positive
VERSION="6.2.0"
REFERENCE="https://github.com/CLIMADA-project/climada_python/blob/v6.2.0/climada/engine/test/test_impact_calc.py"


def _native(exposures,impact_functions,hazard,*,save_mat=False):
    from climada.engine import ImpactCalc
    if version("climada")!=VERSION:
        raise ValueError("Pinned CLIMADA version required")
    if hazard.frequency_unit!="1/year":
        raise ValueError("Annual event frequencies required")
    if not np.isfinite(hazard.frequency).all() or (hazard.frequency<0).any():
        raise ValueError("Invalid event frequencies")
    output=ImpactCalc(exposures,impact_functions,hazard).impact(save_mat=save_mat)
    if not np.isfinite(output.aai_agg) or output.aai_agg<0:
        raise ValueError("Invalid native annual impact")
    return output


def reference():
    from climada import __file__ as src
    from climada.engine import ImpactCalc
    from climada.entity import Entity,Exposures,ImpactFunc,ImpactFuncSet
    from climada.hazard import Hazard,Centroids
    from scipy import sparse
    import geopandas as gpd
    # Upstream test_metrics (original synthetic input and explicit expected values).
    matrix=sparse.csr_matrix([[1,0,1],[2,2,0]])
    event,exp,agg=ImpactCalc.risk_metrics(matrix,np.array([1.,.1]))
    np.testing.assert_allclose(event,[2,4],rtol=0,atol=1e-12)
    np.testing.assert_allclose(exp,[1.2,.2,1.],rtol=0,atol=1e-12)
    np.testing.assert_allclose(agg,2.4,rtol=0,atol=1e-12)
    # Upstream exposure/hazard/impact_func_set/impact_calc fixtures, n_exp=50,
    # with annual frequency metadata and valid unique event dates explicitly set.
    n=50;coords=np.linspace(-10,10,n)
    exposure=Exposures(data=gpd.GeoDataFrame({"impf_TC":1,"value":1},
      index=range(n),geometry=gpd.points_from_xy(coords,coords),crs="EPSG:4326"))
    hazard=Hazard("TC",centroids=Centroids(lat=coords,lon=coords),
      event_id=np.arange(10),event_name=list(map(str,range(10))),date=np.arange(1,11),
      intensity=sparse.csr_matrix(np.ones((10,n))*50),frequency=np.ones(10)*.1,
      frequency_unit="1/year",units="m/s")
    f=ImpactFunc(haz_type="TC",id=1,intensity=np.array([0,.495,.4955,.5,1,10]),
                 mdd=np.array([0,0,0,1,1,1]),paa=np.ones(6))
    output=_native(exposure,ImpactFuncSet([f]),hazard,save_mat=True)
    np.testing.assert_allclose(output.aai_agg,50,rtol=0,atol=1e-12)
    np.testing.assert_allclose(output.at_event,np.ones(10)*50,rtol=0,atol=1e-12)
    np.testing.assert_allclose(output.eai_exp,np.ones(50),rtol=0,atol=1e-12)
    np.testing.assert_allclose(output.imp_mat.toarray(),np.ones((10,50)),rtol=0,atol=1e-12)
    # Source distribution also ships the independent Florida demo data.
    p=Path(src).parent/"data/demo"
    epath,hpath=p/"demo_today.xlsx",p/"tc_fl_1990_2004.h5"
    entity=Entity.from_excel(epath)
    h=Hazard.from_hdf5(hpath)
    actual=_native(entity.exposures,entity.impact_funcs,h)
    return {"metric":"Pérdida anual esperada, demo Florida original",
       "value":float(actual.aai_agg),"unit":entity.exposures.value_unit+"/año"}, {
        "version":VERSION,"upstream_test":REFERENCE,
        "test_metrics":{"event":event.tolist(),"exposure":exp.tolist(),"aai":float(agg),"expected_aai":2.4},
        "synthetic_fixture":{"expected_aggregate":50,"actual_aggregate":float(output.aai_agg),
           "event_count":10,"exposure_count":50,"matrix_cells_verified":500},
        "demo":{"exposures":len(entity.exposures.gdf),"events":h.size,
           "aai":float(actual.aai_agg),"currency":entity.exposures.value_unit,
           "inputs_sha256":{str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in (epath,hpath)},
           "scope":"Bundled tutorial data newly executed; no separate published AAI reference for this 216-event file established"},
        "scope":"Synthetic native regression verified; original Florida demo run separately"}


def evaluate(area_ha,crop,location,*,provider):
    area=positive(area_ha)
    x=provider("CLIMADA",crop,location)
    if not x.get("provenance") or not x.get("scope"):
        raise ValueError("Hazard, exposure and vulnerability provenance required")
    if abs(positive(x["coverage_ha"])-area)>area*1e-9:
        raise ValueError("Exposure dataset must cover the requested area")
    output=_native(x["exposures"],x["impact_functions"],x["hazard"])
    return {"metric":"Pérdida anual esperada CLIMADA","value":float(output.aai_agg),
            "unit":x["exposures"].value_unit+"/año"}, {
         "model":"CLIMADA","area_ha":area,"source_inputs":x["provenance"],
         "scope":x["scope"],"event_count":len(output.at_event)}


def calculate(area_ha,crop,location,*,provider):
    return evaluate(area_ha,crop,location,provider=provider)[0]

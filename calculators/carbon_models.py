"""Exact numerical calculators for published carbon models.

Public inputs: area in ha, crop, location. Internal providers resolve complete
native parameters, with units and provenance. No region-specific coefficient
or implicit pool is fabricated. Reference mode is independent of territories.
"""
from math import exp, fsum, isfinite, expm1

ICBM_SOURCE = "https://www.oandren.com/ICBM/1-35.pdf"
INVEST_REV = "947259c03e13c14238523463e503283ac331a829"
INVEST_TEST = f"https://github.com/natcap/invest/blob/{INVEST_REV}/tests/test_carbon.py"
POOLS = ("c_above", "c_below", "c_soil", "c_dead")


def nonnegative(x):
    if isinstance(x, bool):
        raise ValueError("Boolean is not a physical quantity")
    x = float(x)
    if not isfinite(x) or x < 0:
        raise ValueError("Nonnegative finite quantity required")
    return x


def positive(x):
    x = nonnegative(x)
    if not x:
        raise ValueError("Positive quantity required")
    return x


def icbm_step(young, old, carbon_input, humification, environmental_factor,
              *, years=1, k_y=0.8, k_o=0.00605):
    """Andrén & Kätterer (1997), eqs 1–4, closed-form solution.

    All pools are kg C/m², input is kg C/m²/year, rate constants year^-1.
    Constant parameters apply during the interval. The repeated-rate limit
    avoids division by zero; the original calibrated rates are distinct.
    """
    y, o, i, h, r, t, ky, ko = map(nonnegative,
        (young, old, carbon_input, humification, environmental_factor, years, k_y, k_o))
    if h > 1:
        raise ValueError("Humification must be a fraction")
    a, b = r*ky, r*ko
    # Exact solution as convolution, including zero-rate cases.
    if a == 0:
        return y+i*t, o*exp(-b*t)
    yeq = i/a
    dy = y-yeq
    ea, eb = exp(-a*t), exp(-b*t)
    constant = -expm1(-b*t)/b if b else t
    transient = (ea-eb)/(b-a) if abs(a-b)>1e-12 else t*eb
    return yeq+dy*ea, o*eb+h*(i*constant+a*dy*transient)


def icbm_steady(carbon_input, humification, environmental_factor, *, k_y=.8, k_o=.00605):
    """Original eqs 5–7, kg C/m²."""
    i, h = map(nonnegative, (carbon_input,humification))
    if h>1:
        raise ValueError("Humification must be a fraction")
    r, ky, ko = map(positive,(environmental_factor,k_y,k_o))
    return i/(r*ky), h*i/(r*ko)


def invest_carbon(pools, baseline, alternative=None):
    """InVEST Carbon Storage and Sequestration, exact area aggregation.

    pools maps each LULC code to the four Mg C/ha pools. Each mapping of LULC
    code to hectares represents aligned area counts from the matching map.
    This reproduces the carbon arithmetic without GDAL; it does NOT run the
    spatial validation, raster operations, or optional valuation engine.
    """
    if not baseline:
        raise ValueError("Baseline coverage required")
    def aggregate(coverage):
        totals = dict.fromkeys(POOLS,0.)
        area = positive(fsum(nonnegative(a) for a in coverage.values()))
        for code, hectares in coverage.items():
            hectares=nonnegative(hectares)
            for p in POOLS:
                totals[p] += hectares*nonnegative(pools[code][p])
        return area, totals, fsum(totals.values())
    a, base_pools, base = aggregate(baseline)
    res={'area_ha':a,'baseline_t_C':base,'baseline_pools_t_C':base_pools}
    if alternative is not None:
        aa, alt_pools, alt=aggregate(alternative)
        if abs(a-aa)>max(a,aa)*1e-10:
            raise ValueError("Baseline and alternate must cover the same area")
        res.update(alternate_t_C=alt, alternate_pools_t_C=alt_pools, change_t_C=alt-base)
    return res


def reference(model):
    if model == "ICBM":
        # Original Table 1, and published page 1230 equilibrium values.
        cases = [
            ("bare_fallow",.3,3.96,0,.13,1.32),
            ("plus_N_plus_straw",.3,4.11,.285,.125,1),
            ("minus_N_plus_straw",.3,4.05,.248,.125,1.22),
            ("minus_N_minus_straw",.3,3.99,.057,.125,1.17),
            ("plus_N_minus_straw",.3,4.02,.091,.125,1.07),
            ("manure",.3,3.99,.272,.25,1.10),
            ("sludge",.3,4.14,.296,.34,.97),
            ("steady_state",.25,4.16,.2,.125,1),
        ]
        runs=[]
        for name,y,o,i,h,r in cases:
            end = icbm_step(y,o,i,h,r,years=20)
            runs.append({"scenario":name,"inputs":[y,o,i,h,r],"final_pools_kg_C_m2":list(end),
                         "final_total_kg_C_m2":sum(end)})
        y,o=icbm_steady(.285,.125,1)
        # Printed paper rounds the values to three and two decimals.
        checks={"young":{"expected":.356,"actual":y,"tolerance":.0005},
                "old":{"expected":5.89,"actual":o,"tolerance":.005}}
        for check in checks.values():
            check["passed"]=abs(check["actual"]-check["expected"])<=check["tolerance"]
        if not all(c["passed"] for c in checks.values()):
            raise RuntimeError("Published ICBM steady-state benchmark mismatch")
        return {"metric":"Carbono joven y antiguo en equilibrio, ejemplo +N +paja",
                "value":y+o,"unit":"kg C/m²"}, {
                    "source":ICBM_SOURCE,"paper":"Andrén & Kätterer (1997), Table 1 and p.1230",
                    "checks":checks,"runs":runs,
                    "scope":"Published equilibrium numeric check, 8 original parameter scenarios rerun; not digitized measured field series"}
    if model == "InVEST":
        pools={1:dict(zip(POOLS,(15,10,60,1))),2:dict(zip(POOLS,(5,3,20,0))),
               3:dict(zip(POOLS,(2,1,5,0)))}
        data=invest_carbon(pools,{1:.01},{2:.01})
        checks={k:{"expected":v,"actual":data[k],
                   "passed":abs(data[k]-v)<1e-12}
                for k,v in (("baseline_t_C",.86),("alternate_t_C",.28),("change_t_C",-.58))}
        if not all(c["passed"] for c in checks.values()):
            raise RuntimeError("InVEST upstream regression mismatch")
        return {"metric":"Variación de stock, prueba oficial", "value":data["change_t_C"],"unit":"t C"}, {
            "source":INVEST_TEST,"checks":checks,"pools":data,
            "scope":"Official carbon regression inputs, exact numerical area aggregate; not native GIS or valuation run"}
    raise ValueError("Unknown model")


def evaluate(model, area_ha, crop, location, *, provider):
    """Return the metric and a trace. Provider resolves internal, model-specific
    data and must prove provenance and a comparable spatial/temporal scope.
    """
    area=positive(area_ha)
    resolved=provider(model,crop,location)
    if not resolved.get("provenance") or not resolved.get("scope"):
        raise ValueError("Missing data provenance or scope")
    x=resolved["inputs"]
    if model=="ICBM":
        if x.get("years",1)!=1:
            raise ValueError("Annual calculation requires one-year parameters")
        y,o=icbm_step(**x)
        change=(y+o-float(x["young"])-float(x["old"]))*10*area*44/12
        output={"metric":"Variación anual de carbono del suelo ICBM","value":change,"unit":"t CO₂/año"}
        details={"young_final_kg_C_m2":y,"old_final_kg_C_m2":o}
    elif model=="InVEST":
        data=invest_carbon(x["pools"],x["baseline"],x["alternative"])
        years=positive(x["years"])
        # Arbitrary area is scaled only from a provider's explicit representative scenario.
        if abs(area-data["area_ha"])>area*1e-10 and resolved.get("representative_scenario") is not True:
            raise ValueError("Requested area must match source coverage")
        change=data["change_t_C"]*area/data["area_ha"]*44/12/years
        output={"metric":"Variación anual media del stock de carbono InVEST",
                "value":change,"unit":"t CO₂/año"}
        details=data
    else:
        raise ValueError("Unknown model")
    return output, {"model":model,"crop":crop,"location":location,"area_ha":area,
                    "source_inputs":resolved["provenance"],"scope":resolved["scope"],"native":details}


def calculate(model, area_ha, crop, location, *, provider):
    return evaluate(model,area_ha,crop,location,provider=provider)[0]

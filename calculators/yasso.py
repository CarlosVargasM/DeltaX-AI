"""Yasso20 scientific equations with a matrix-exponential solver.

Numerical implementation of the published five-compartment system. It uses
the same transfer matrix, climate and wood-size dependence as Yasso20, not
a generic decay coefficient. Original model copyright: Finnish Meteorological
Institute / YASSOmodel (GPL-3.0); no upstream code or runtime is bundled.
Reference source: YASSOmodel/Yasso20@1eba563260f82d9f5d3a1c658f5db15f6859e9e9.
"""
import json
from pathlib import Path
from math import isfinite
from calculators.carbon_models import positive, nonnegative
import numpy as np
from scipy.linalg import expm

FIXTURE=Path(__file__).resolve().parents[1]/"validation/yasso20_reference_inputs.json"


def vector(values,n,*,non_negative=False):
    x=np.asarray(values,dtype=float)
    if x.shape!=(n,) or not np.isfinite(x).all() or (non_negative and (x<0).any()):
        raise ValueError("Invalid Yasso input vector")
    return x


def step(parameters, monthly_temperature, precipitation_mm, initial, litter,
         *, years=1, wood_cm=0, leaching=0):
    """Five AWENH pools, consistent mass units; litter in same units/year."""
    p=vector(parameters,35)
    temp=vector(monthly_temperature,12)
    initial=vector(initial,5,non_negative=True)
    litter=vector(litter,5,non_negative=True)
    t,prec,d=map(nonnegative,(years,precipitation_mm,wood_cm))
    leach=float(leaching)
    if not isfinite(leach):
        raise ValueError("Invalid leaching")
    climate=[np.exp(p[j]*temp+p[j+1]*temp**2).mean()*(-np.expm1(p[k]*prec/1000))
             for j,k in ((21,27),(23,28),(25,29))]
    base=1+p[32]*d+p[33]*d*d
    if base<=0:
        raise ValueError("Wood size is outside the supplied parameterization")
    size=min(1,base**(-abs(p[34])))
    if climate[0]<=1e-12:
        return initial+litter*t
    matrix=np.array([
        [-1,p[4],p[5],p[6],0],
        [p[7],-1,p[8],p[9],0],
        [p[10],p[11],-1,p[12],0],
        [p[13],p[14],p[15],-1,0],
        [p[30],p[30],p[30],p[30],-1]
    ])
    rates=np.abs(p[[0,1,2,3,31]])*np.array([climate[0]*size]*3+[climate[1]*size,climate[2]])
    A=matrix@np.diag(rates)
    A[np.arange(4),np.arange(4)]+=leach*prec/1000
    # Augmented matrix solves x' = A*x+b also when A is singular.
    extended=np.zeros((6,6))
    extended[:5,:5]=A
    extended[:5,5]=litter
    output=(expm(extended*t)@np.r_[initial,1])[:5]
    if not np.isfinite(output).all() or (output< -1e-9).any():
        raise ValueError("Invalid Yasso output")
    return output


def reference():
    fixture=json.loads(FIXTURE.read_text())
    def run(p):
        data=fixture["data"]
        s=np.array(data["init"],dtype=float)
        rows=[s.tolist()]
        for t,temp,prec,lit,size,leach in zip(data["time"],data["temp"],data["prec"],
                                            data["litter"],data["wsize"],data["leac"]):
            s=step(p,temp,prec,s,lit,years=t,wood_cm=size,leaching=leach)
            rows.append(s.tolist())
        return np.array(rows)
    expected=np.array(fixture["expected"])
    historical=run(fixture["historical_parameters"])
    current=run(fixture["current_parameters"])
    error=float(np.max(np.abs(historical-expected)))
    error_current=float(np.max(np.abs(current-expected)))
    # The exact matrix solver and upstream Taylor approximation differ slightly.
    if not np.allclose(historical,expected,rtol=1e-4,atol=1e-4):
        raise RuntimeError("Historical upstream Yasso benchmark mismatch")
    return {"metric":"Carbono restante en la prueba original Yasso",
        "value":float(historical[-1].sum()),"unit":"unidad de masa C del ejemplo"}, {
        "source":fixture["sources"],"historical_rows":historical.tolist(),
        "expected_rows":expected.tolist(),"max_abs_error":error,"historical_pass":True,
        "current_rows":current.tolist(),"current_parameter_max_abs_error":error_current,
        "current_matches_historical_expected":bool(np.allclose(current,expected,rtol=1e-4,atol=1e-4)),
        "scope":"Historical parameters reproduce upstream regression; newer parameter file changes outputs; no local calibration."}


def evaluate(area_ha,crop,location,*,provider):
    area=positive(area_ha)
    x=provider("Yasso",crop,location)
    if not x.get("provenance") or not x.get("scope") or x.get("pool_unit")!="t C/ha":
        raise ValueError("Verified AWENH pools, litter, annual climate and unit required")
    data=x["inputs"]
    groups=data["material_groups"]
    if not groups:
        raise ValueError("At least one material group required")
    initial=final=0.
    for group in groups:
        if group.get("years",1)!=1:
            raise ValueError("One-year inputs required")
        initial+=float(vector(group["initial"],5,non_negative=True).sum())
        final+=float(step(**group).sum())
    return {"metric":"Variación anual de carbono del suelo Yasso20",
            "value":(final-initial)*area*44/12,"unit":"t CO₂/año"}, {
            "model":"Yasso20","crop":crop,"location":location,
            "source_inputs":x["provenance"],"scope":x["scope"],
            "initial_t_C_ha":initial,"final_t_C_ha":final}


def calculate(area_ha,crop,location,*,provider):
    return evaluate(area_ha,crop,location,provider=provider)[0]

"""MINIPb: published Yang/Janssen carbon mineralization equations.

Cohort calculation assumes constant environmental conditions with calibrated
R and S. It is not the nitrogen/phosphorus extension or an emissions standard.
"""
import math
from datetime import date

from calculators.carbon_models import nonnegative, positive

REPORT="https://edepot.wur.nl/15401"
PAPER="https://doi.org/10.1046/j.1365-2389.2000.00319.x"


def params(R,S):
    R=positive(R)
    S=nonnegative(S)
    if S>=1:
        raise ValueError("The decomposing MINIPb variant requires S < 1")
    return R,S


def remaining(initial_c, age_years, R, S):
    R,S=params(R,S)
    return nonnegative(initial_c)*math.exp(-R*nonnegative(age_years)**(1-S))


def continuous(A,years,R,S):
    """Report Eq. 6 convolution for uniform annual input under constant conditions."""
    from scipy.integrate import quad
    R,S=params(R,S)
    return nonnegative(A)*quad(lambda t:math.exp(-R*t**(1-S)),0,nonnegative(years),
                              epsabs=1e-10,epsrel=1e-10)[0]


def equilibrium(A,R,S):
    R,S=params(R,S)
    b=1-S
    # Integral of the remaining fraction over ages 0–infinity.
    return nonnegative(A)*math.exp(-math.log(R)/b+math.lgamma(1/b)-math.log(b))


def reference():
    # Alterra 1726 section 4.2.2/Table 6, and section 5.2.1/Box 2.
    inputs={"straw":{"R":1.11,"S":.66,"annual_kg_C_ha":2000,"CE":4.10,"C1":.448,"ce_tol":.005,"c1_tol":.0005},
            "green_manure":{"R":1.39,"S":.64,"annual_kg_C_ha":1700,"CE":1.83,"C1":.375,"ce_tol":.005,"c1_tol":.0005},
            "farmyard_manure":{"R":.7059,"S":.6023,"annual_kg_C_ha":750,"CE":8.1,"C1":.61,"ce_tol":.05,"c1_tol":.005}}
    results={}
    for material,p in inputs.items():
        ce=equilibrium(1,p["R"],p["S"])
        c1=continuous(1,1,p["R"],p["S"])
        errors={"CE":abs(ce-p["CE"]),"C1":abs(c1-p["C1"])}
        if errors["CE"]>p["ce_tol"] or errors["C1"]>p["c1_tol"]:
            raise RuntimeError("Published MINIPb reference mismatch "+material)
        results[material]={"CE_years":ce,"C1_years":c1,"SOC_1a_years":ce-c1,
            "k_1a_per_year":c1/(ce-c1),"MRT_1a_years":(ce-c1)/c1,
            "first_year_kg_C_ha":c1*p["annual_kg_C_ha"],"absolute_errors":errors}
    # Do not tune parameters to conceal arithmetic discrepancies in published output.
    printed_box2=sum((p["CE"]-p["C1"])*p["annual_kg_C_ha"] for p in inputs.values())
    full_precision=sum(results[k]["SOC_1a_years"]*p["annual_kg_C_ha"] for k,p in inputs.items())
    annual_printed=sum(p["C1"]*p["annual_kg_C_ha"] for p in inputs.values())
    return {"metric":"Carbono acumulado de paja al primer año, aporte uniforme publicado",
            "value":results["straw"]["first_year_kg_C_ha"],"unit":"kg C/ha"},{
      "paper":PAPER,"report":REPORT,"source_parameters":"section 4.2.2 and Box 2",
      "source_expected":"Table 6 and Box 2","temperature_C":9,"input":inputs,"results":results,
      "numeric_checks":6,"scope":"Published MINIPb mono-component carbon equations, continuous input at constant conditions. The N/P extension is not implemented.",
      "box2_arithmetic":{"published_stock_kg_C_ha":15331,"recalculated_using_printed_terms_kg_C_ha":printed_box2,
                         "difference_kg_C_ha":printed_box2-15331,
                         "recalculated_full_precision_kg_C_ha":full_precision,
                         "published_annual_input_kg_C_ha":1991,
                         "recalculated_annual_input_using_printed_terms_kg_C_ha":annual_printed}}


def elapsed_years(origin, end):
    """Actual calendar anniversaries and fraction of the current anniversary year."""
    if end < origin:
        raise ValueError("Negative cohort age")
    def anniversary(y):
        try:
            return origin.replace(year=y)
        except ValueError:  # February 29 in a non-leap year
            return origin.replace(year=y,day=28)
    n=end.year-origin.year
    a=anniversary(origin.year+n)
    if a>end:
        n-=1
        a=anniversary(origin.year+n)
    b=anniversary(origin.year+n+1)
    return n+(end-a).days/(b-a).days


def evaluate(area_ha,crop,location,*,provider):
    area=positive(area_ha)
    resolved=provider("MINIP",crop,location)
    if not resolved.get("provenance") or not resolved.get("scope"):
        raise ValueError("Regional calibrated R/S and known carbon cohort history required")
    if resolved.get("constant_conditions_confirmed") is not True:
        raise ValueError("This MINIPb formulation assumes constant conditions")
    start=date.fromisoformat(resolved["start_date"])
    end=date.fromisoformat(resolved["end_date"])
    if end.year-start.year!=1 or (end.month,end.day)!=(start.month,start.day):
        raise ValueError("Exactly one calendar year required")
    cohorts=resolved["cohorts"]
    if not cohorts:
        raise ValueError("Existing and new organic C inputs must be resolved")
    rows=[]
    for c in cohorts:
        d=date.fromisoformat(c["application_date"])
        if d>end:
            raise ValueError("Cohort date follows study period")
        initial=nonnegative(c["initial_kg_C_ha"])
        R,S=params(c["R"],c["S"])
        age_end=elapsed_years(d,end)
        at_end=remaining(initial,age_end,R,S)
        at_start=remaining(initial,elapsed_years(d,start),R,S) if d<=start else 0.0
        rows.append({"application_date":d.isoformat(),"start_kg_C_ha":at_start,
                     "end_kg_C_ha":at_end,"R":R,"S":S})
    change=math.fsum(x["end_kg_C_ha"]-x["start_kg_C_ha"] for x in rows)
    return {"metric":"Variación anual del carbono de cohortes orgánicas MINIPb",
            "value":change*area/1000,"unit":"t C/año"},{
      "model":"MINIPb","area_ha":area,"scope":resolved["scope"],"source_inputs":resolved["provenance"],
      "period":[start.isoformat(),end.isoformat()],"cohorts":rows}


def calculate(area_ha,crop,location,*,provider):
    return evaluate(area_ha,crop,location,provider=provider)[0]

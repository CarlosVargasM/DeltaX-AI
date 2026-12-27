"""Native Rquefts C++ calculator (QUEFTS, not an unspecified QUEFTS+ML model)."""
import hashlib
import subprocess
import tempfile
from pathlib import Path
from calculators.carbon_models import nonnegative,positive

ROOT=Path(__file__).resolve().parents[1]
REV="171321e4b39dab63d69a8d949c327d01c54677e3"
BLOBS={"quefts.cpp":"8faeb2ea34a96abee28ba8d66c51f7d817f11652",
       "quefts.h":"d25c6df9b3279d510add1963301e0823ee6e2de7",
       "qUtil.h":"c3910811399fd76c004b0c08ecb9367ccbaafedc"}
KEYS=("leaf_lim","stem_lim","store_lim","N_supply","P_supply","K_supply",
      "N_uptake","P_uptake","K_uptake","N_gap","P_gap","K_gap")
CROP_KEYS=tuple(n+s for n in "NPK" for s in ("minStore","minVeg","maxStore","maxVeg"))+("Yzero","Nfix")
SOIL_KEYS=tuple(n+s for s in ("_base_supply","_recovery") for n in "NPK")
BIOM_KEYS=("leaf_att","stem_att","store_att","SeasonLength")


def build(source_dir, destination):
    source=Path(source_dir)/"src"
    for name,sha in BLOBS.items():
        raw=(source/name).read_bytes()
        actual=hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        if actual!=sha:
            raise ValueError("Unexpected upstream blob: "+name)
    subprocess.run(["g++","-O2","-std=c++17","-I",str(source),
        str(ROOT/"models/agriculture/quefts_native.cpp"),str(source/"quefts.cpp"),
        "-o",str(destination)],check=True)
    return Path(destination).resolve()


def native(executable, soil, crop, biomass, fertilizer):
    adjustments=soil["UptakeAdjust"]
    if len(adjustments)<3:
        raise ValueError("Original model needs an uptake adjustment curve")
    durations=[nonnegative(x[0]) for x in adjustments]
    fractions=[nonnegative(x[1]) for x in adjustments]
    if any(a>=b for a,b in zip(durations,durations[1:])):
        raise ValueError("Uptake adjustment durations not strictly increasing")
    soil_values=[nonnegative(soil[k]) for k in SOIL_KEYS]
    if any(x<=0 or x>1 for x in soil_values[3:]):
        raise ValueError("Fertilizer recovery must be in (0,1]")
    crop_values=[nonnegative(crop[k]) for k in CROP_KEYS]
    if crop_values[-1]>1:
        raise ValueError("Nfix must be a fraction")
    for n in "NPK":
        if crop[n+"minStore"]>crop[n+"maxStore"] or crop[n+"minVeg"]>crop[n+"maxVeg"]:
            raise ValueError("Minimum concentration exceeds maximum")
    biom=[nonnegative(biomass[k]) for k in BIOM_KEYS]
    if biom[0]<=0 or biom[-1]<=0:
        raise ValueError("Positive leaf biomass and season length required")
    fert=[nonnegative(fertilizer[k]) for k in "NPK"]
    vals=soil_values+[len(adjustments)]+durations+fractions+crop_values+biom+fert
    proc=subprocess.run([str(Path(executable).resolve())],
         input=" ".join(map(str,vals)),text=True,capture_output=True,check=True)
    floats=[nonnegative(v) for v in proc.stdout.split()]
    if len(floats)!=len(KEYS):
        raise ValueError("Incomplete native outputs")
    return dict(zip(KEYS,floats))


def reference(source_dir):
    # Rquefts default input values from pinned R/rquefts.R.
    soil=dict(zip(SOIL_KEYS,(60,10,60,.5,.1,.5)))
    soil["UptakeAdjust"]=[[0,0],[40,.4],[80,.7],[120,1],[240,1.6],[360,2],[1000,2]]
    crop=dict(zip(CROP_KEYS,(.0095,.004,.022,.0125,.0017,.0004,.0075,.003,.002,.005,.006,.02,400,0)))
    biomass=dict(zip(BIOM_KEYS,(2500,2500,5000,120)))
    fertilizer=dict(zip("NPK",(60,10,60)))
    with tempfile.TemporaryDirectory() as d:
        output=native(build(source_dir,Path(d)/"quefts"),soil,crop,biomass,fertilizer)
    expected=dict(zip(KEYS,(1928.19667,1928.19667,3756.94929,90,11,90,81.66872,10.88951,77.38765,60,205,0)))
    errors={k:abs(output[k]-v) for k,v in expected.items()}
    if max(errors.values())>1e-4:
        raise RuntimeError("Published QUEFTS default example mismatch: "+str(errors))
    return {"metric":"Rendimiento de órgano cosechado en ejemplo original","value":output["store_lim"],
            "unit":"kg/ha"}, {"source_revision":REV,"source_blobs":BLOBS,
            "source_parameters":"https://github.com/cropmodels/Rquefts/blob/"+REV+"/R/rquefts.R",
            "reference":"https://www.reagro.org/methods/mechanistic/quefts/quefts.html",
            "expected":expected,"actual":output,"max_abs_error":max(errors.values()),
            "scope":"Native C++ QUEFTS; no ML estimator is inferred"}


def evaluate(area_ha,crop,location,*,provider,executable):
    area=positive(area_ha)
    resolved=provider("QUEFTS",crop,location)
    if not resolved.get("provenance") or not resolved.get("scope"):
        raise ValueError("Verified native input provenance required")
    output=native(executable,**resolved["inputs"])
    return {"metric":"Rendimiento de órgano cosechado limitado por NPK",
            "value":output["store_lim"]*area/1000,"unit":"t"},{
            "model":"QUEFTS","scope":resolved["scope"],"sources":resolved["provenance"],
            "area_ha":area,"native":output}


def calculate(area_ha,crop,location,**kwargs):
    return evaluate(area_ha,crop,location,**kwargs)[0]

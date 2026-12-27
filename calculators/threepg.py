"""Calculator using the published 3-PG2Py forest growth engine, unmodified."""
import hashlib
import math
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from calculators.carbon_models import positive

REV = "5f1daba7d47d45ecff0f358cbf64774cd0bdd840"
SOURCE = "https://github.com/xdsongy/3-PG2Py"
WORKBOOK_SHA = "93347616e712c06f6761a4878ec59fe940aa4bed7f53617a5485e8d4af98905d"
GUIDE_SHA = "adeebc9d9059c17b6c43e31d9fb283da30aedd25051846519ee5d861e813937a"
SOURCE_SHA = {
    "EnKF.py":"73054f1be01b0c6765aca061eea2a34e66f300cc2d978d4f577beaeec9c1940f",
    "Spatial.py":"92f385b4359f2ee4e69ea1ee42751324cc85ec750b8eccc298b9ff6e6f8aebdb",
    "getModelInitialParameterValues.py":"f28f61e62b39e8e4d47f3dd0441adb2a348321be5ac668a1dc295ad977b8a276",
    "getSingleSiteParameters.py":"e38a6d789ecdd399a1cd62b422b5826b41791650c1b23cecd20a5300df1e27f1",
    "getSiteSeries.py":"718dd0aa5538bd552c2480bd8ebcf8d5864663866dc6db054bcce0ee7e487d09",
    "getSoilTypeData.py":"d49ec0d0a063a852b076ea33eb6973e9f6e244f8412c81aa735d477d018f11ba",
    "globalVariables.py":"00da1459927eb5fb739d4f3f9f681b22a2859b8dd53e6b691aa7ad4fb02fcc42",
    "main.py":"ea1032615d5e42435762110ec426f51153109d1b889b38c95e884a41661ca0b2",
    "main_module.py":"a36c1b913ef1f86f33e834fa933c822dabcf7be72a8a11281f10860125c759d6",
    "main_module_EnKF.py":"8c0a8527038aac6cd21309072f83e30b1964a21a1babd65fb08678ded242d755",
    "main_module_spatial.py":"f4c6c431bf7935d697e092b3b90aa73893417ffc400585ace0344463b3332471",
    "sobol_lib.py":"f9520bc158b938ce4cba03aeeaaeae4124d6be25bfcd2ce7ead6b1a26cf4301d",
    "water_module.py":"279bb2439b5639f97cb4416cfb77e6eaee0028aad0731e60211391eb59f91767",
}

# Independent numeric evidence: Site2 table shown on page 3 of the author's
# guide; select plainly legible cells. Column order: MeanDBH, BasalArea,
# StandVolume, MAI. Precision preserved as printed.
PUBLISHED = {
    1:(2.39570672566831, .945720208795411, 1.37447434369277, 3.29873842486205),
    2:(2.51684794359141, 1.04378084290955, 1.56726401315413, 3.13452802630779),
    6:(3.34077371732590, 1.83903284519790, 3.29316429022041, 3.95179714826413),
    7:(3.43952438503316, 1.94936045119235, 3.56510491507760, 3.88920536190252),
    8:(3.50996849126101, 2.03002693794054, 3.77312577926157, 3.77312577926128),
    9:(3.57774344271404, 2.10918053187369, 3.98125564604166, 3.67500521173051),
    10:(3.67850060321061, 2.22965171231412, 4.29394085896059, 3.68052073626884),
    12:(4.14133031655843, 2.82601920243367, 5.86136811111763, 4.39602608333797),
    13:(4.43445151737281, 3.24022514034581, 7.00818191769736, 4.94695194190376),
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def simulate(upstream, workbook, end_age):
    root = Path(upstream)
    workbook = Path(workbook)
    if isinstance(end_age, bool) or int(end_age) != end_age or not 1 <= end_age <= 200:
        raise ValueError("Use the engine's supported positive end age in years (1–200)")
    with tempfile.TemporaryDirectory(prefix="deltax-3pg-") as td:
        t = Path(td)
        for sub in ("src","Data","Output"):
            (t/sub).mkdir()
        for name, expected in SOURCE_SHA.items():
            source = root/"src"/name
            if sha(source) != expected:
                raise ValueError("Upstream engine integrity mismatch: "+name)
            shutil.copyfile(source, t/"src"/name)
        shutil.copyfile(workbook, t/"Data"/"3PGxl_Parameters.xls")
        completed = subprocess.run([sys.executable, "main.py", "-m", "r", "-a", str(int(end_age))],
                  cwd=t/"src", capture_output=True, text=True, check=True)
        db = t/"Output"/"Py3PG2Output.sqlite"
        if not db.is_file():
            raise RuntimeError("Native engine did not produce its SQLite results")
        result={}
        with sqlite3.connect(db) as con:
            con.row_factory=sqlite3.Row
            tables=con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            for table, in tables:
                escaped=table.replace('"','""')
                rows=[dict(x) for x in con.execute('SELECT * FROM "'+escaped+'" ORDER BY SimTime')]
                if not rows or any(not isinstance(v,(float,int)) or not math.isfinite(v)
                                   for row in rows for v in row.values()):
                    raise ValueError("Invalid native results in "+table)
                if any(b["SimTime"]!=a["SimTime"]+1 for a,b in zip(rows,rows[1:])):
                    raise ValueError("Native time series is not consecutive")
                if abs(rows[-1]["standAge"]-end_age)>1/12+1e-8:
                    raise ValueError("Native run did not reach its requested end age")
                result[table]=rows
        if not result:
            raise ValueError("No sites were simulated")
        return result


def volume_change(rows):
    if len(rows)<13 or not math.isclose(rows[-1]["standAge"]-rows[-13]["standAge"],1,abs_tol=1e-8):
        raise ValueError("A complete 12-month interval is required")
    return rows[-1]["StandVolume"]-rows[-13]["StandVolume"]


def reference(upstream):
    workbook=Path(upstream)/"Data"/"3PGxl_Parameters.xls"
    if sha(workbook)!=WORKBOOK_SHA:
        raise ValueError("Original workbook integrity mismatch")
    guide=Path(upstream)/"User guide - 3-PG2Py.pdf"
    if sha(guide)!=GUIDE_SHA:
        raise ValueError("Original guide integrity mismatch")
    sites=simulate(upstream,workbook,50)
    if sorted(sites)!=["Site1","Site2"] or any(len(v)!=596 for v in sites.values()):
        raise RuntimeError("Original site/time count mismatch")
    columns=("MeanDBH","BasalArea","StandVolume","MAI")
    actual={i:[sites["Site2"][i-1][k] for k in columns] for i in PUBLISHED}
    maximum=max(abs(a-b) for i in PUBLISHED for a,b in zip(actual[i],PUBLISHED[i]))
    if maximum>1e-9:
        raise RuntimeError("Published 3-PG2Py output mismatch: "+str(maximum))
    summaries={k:{"monthly_rows":len(v),"last_volume_m3_ha":v[-1]["StandVolume"],
                  "last_year_volume_change_m3_ha":volume_change(v)} for k,v in sites.items()}
    return {"metric":"Variación anual de volumen en pie, Site1, años 49–50",
            "value":volume_change(sites["Site1"]),"unit":"m³/ha/año"}, {
        "source":SOURCE,"revision":REV,"guide_page":3,"guide_sha256":GUIDE_SHA,
        "workbook_sha256":WORKBOOK_SHA,"source_file_sha256":SOURCE_SHA,
        "reference_url":SOURCE+"/blob/"+REV+"/User%20guide%20-%203-PG2Py.pdf",
        "published_columns":columns,"expected":PUBLISHED,"actual":actual,
        "numeric_checks":len(PUBLISHED)*len(columns),"max_absolute_difference":maximum,
        "sites":summaries,
        "scope":"Unmodified published 3-PG2Py single-stand engine; independent checks on guide page 3. Final annual volume is a newly calculated output, not a published comparison; not CO2 flux."}


def evaluate(area_ha,crop,location,*,provider):
    area=positive(area_ha)
    resolved=provider("3-PG",crop,location)
    if not resolved.get("provenance") or not resolved.get("scope"):
        raise ValueError("Native regional climate, soil, stand and calibrated species provenance required")
    results=simulate(resolved["upstream"],resolved["workbook"],resolved["end_age"])
    sites=resolved["site_fractions"]
    if not sites or not set(sites).issubset(results):
        raise ValueError("Provider must select actual model site(s)")
    weights={k:positive(v) for k,v in sites.items()}
    if not math.isclose(sum(weights.values()),1,rel_tol=0,abs_tol=1e-9):
        raise ValueError("Site fractions must sum to one")
    changes={k:volume_change(results[k]) for k in weights}
    value=area*math.fsum(weights[k]*changes[k] for k in changes)
    return {"metric":"Variación anual de volumen en pie 3-PG2Py",
            "value":value,"unit":"m³/año"}, {
        "model":"3-PG2Py","revision":REV,"scope":resolved["scope"],
        "source_inputs":resolved["provenance"],"workbook_sha256":sha(resolved["workbook"]),
        "area_ha":area,"site_fractions":weights,"annual_volume_change_m3_ha":changes}


def calculate(area_ha,crop,location,*,provider):
    return evaluate(area_ha,crop,location,provider=provider)[0]

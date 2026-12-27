"""Native OasisLMF AAL calculator.

The input is a completed, native Oasis loss-summary stream and occurrence
file. This calculator runs aalpy, not the missing local peril/vulnerability
models. Analytical and sampled mean loss are kept separate.
"""
import csv
import hashlib
from importlib.metadata import version
from pathlib import Path
import shutil
import tempfile
import numpy as np
from calculators.carbon_models import nonnegative,positive

VERSION="2.5.10"
REFERENCE="https://github.com/OasisLMF/OasisLMF/blob/2.5.10/tests/pytools/aalpy/test_aalpy.py"


def native(run_dir,subfolder):
    from oasislmf.pytools.aal.manager import main
    if version("oasislmf")!=VERSION:
        raise ValueError("Pinned OasisLMF version required")
    folder=Path(subfolder)
    if folder.is_absolute() or ".." in folder.parts or not folder.parts:
        raise ValueError("Invalid loss summary subfolder")
    root=Path(run_dir)
    if not (root/"input"/"occurrence.bin").is_file():
        raise ValueError("Native occurrence file required")
    if not (root/"work"/folder).is_dir() or not list((root/"work"/folder).glob("*.bin")):
        raise ValueError("Native summary binaries required")
    # The engine creates temporary indexes, so work in an isolated copy to
    # preserve provider artifacts. No copy is persisted in the repository.
    with tempfile.TemporaryDirectory() as d:
        temp=Path(d)
        shutil.copytree(root/"input",temp/"input")
        shutil.copytree(root/"work"/folder,temp/"work"/folder)
        out=temp/"aal.csv"
        main(run_dir=temp,subfolder=str(folder),aal=out,ext="csv")
        if not out.is_file():
            raise ValueError("No native annual loss output")
        with out.open() as f:
            rows=list(csv.DictReader(f))
    result=[]
    for row in rows:
        result.append({"SummaryId":int(row["SummaryId"]),"SampleType":int(row["SampleType"]),
                       "MeanLoss":nonnegative(row["MeanLoss"]),"SDLoss":nonnegative(row["SDLoss"])})
    if not result or len({(x["SummaryId"],x["SampleType"]) for x in result})!=len(result):
        raise ValueError("Missing or duplicate native AAL results")
    return result


def reference():
    from oasislmf.pytools.common.data import occurrence_dtype
    from oasislmf.pytools.common.event_stream import MEAN_IDX,SUMMARY_STREAM_ID,stream_info_to_bytes
    # Upstream test_run_aal_releases_its_chunks: one event, mean/sample 500,
    # two periods weighted 0.5 each. Serialize exactly those records into
    # full native occurrence and summary headers to exercise aalpy main.
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);inp=root/"input"; work=root/"work/gul"
        inp.mkdir();work.mkdir(parents=True)
        rec=np.zeros(2,dtype=occurrence_dtype);rec["event_id"]=1;rec["period_no"]=[1,2]
        (inp/"occurrence.bin").write_bytes(np.array([1,2],dtype=np.int32).tobytes()+rec.tobytes())
        header=np.array([np.frombuffer(stream_info_to_bytes(SUMMARY_STREAM_ID,1),dtype=np.int32)[0],1,1],dtype=np.int32)
        block=np.zeros(9,dtype=np.int32);block[:2]=1,1
        block[3],block[5]=MEAN_IDX,1
        block[4]=block[6]=np.float32(500).view(np.int32)
        (work/"summarypy1.bin").write_bytes(header.tobytes()+block.tobytes())
        hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (inp/"occurrence.bin",work/"summarypy1.bin")}
        data=native(root,"gul")
    if len(data)!=2 or set(r["SampleType"] for r in data)!={1,2} or any(
        r["SummaryId"]!=1 or abs(r["MeanLoss"]-500)>1e-6 or abs(r["SDLoss"])>1e-6 for r in data):
        raise RuntimeError("Original synthetic AAL case mismatch")
    return {"metric":"Pérdida anual media Oasis AAL, caso original de prueba",
            "value":500.,"unit":"unidades monetarias/año"}, {
        "source":REFERENCE,"version":VERSION,"input_sha256":hashes,"results":data,
        "expected":{"mean_loss":500,"sd_loss":0,"periods":2},
        "scope":"Native aalpy using the original upstream synthetic 500-loss/two-period case; full golden multi-summary file unavailable",
        "missing_reference":"The two larger upstream summarypy*.bin files returned transport errors; no golden multi-summary regression claimed"}


def evaluate(area_ha,crop,location,*,provider):
    area=positive(area_ha)
    x=provider("Oasis LMF",crop,location)
    if not x.get("provenance") or not x.get("scope") or not x.get("currency"):
        raise ValueError("Peril model, native summary, currency and provenance required")
    if abs(positive(x["coverage_ha"])-area)>area*1e-9:
        raise ValueError("Native loss summary must represent requested area")
    values=native(x["run_dir"],x["subfolder"])
    # Provider names the portfolio-level summary and sample type; summing
    # arbitrary summaries could double count exposure.
    wanted=[r for r in values if r["SummaryId"]==int(x["summary_id"]) and r["SampleType"]==int(x["sample_type"])]
    if len(wanted)!=1:
        raise ValueError("Requested native summary/sample type is absent")
    return {"metric":"Pérdida anual media Oasis AAL","value":wanted[0]["MeanLoss"],
            "unit":x["currency"]+"/año"}, {
        "model":"Oasis LMF","source_inputs":x["provenance"],"scope":x["scope"],
        "area_ha":area,"native":wanted[0]}


def calculate(area_ha,crop,location,*,provider):
    return evaluate(area_ha,crop,location,provider=provider)[0]

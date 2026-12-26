"""Optional access to existing independent native model adapters."""
import json
from pathlib import Path
from models.direct import execute

def catalog():
    return json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))

def calculate(model_id, parameters, native_callable=None):
    entry = next(e for e in catalog() if e["id"] == model_id)
    target = native_callable or entry["native_callable"]
    if target is None:
        raise NotImplementedError(f"{entry['name']}: native implementation not connected")
    return execute(target, parameters)

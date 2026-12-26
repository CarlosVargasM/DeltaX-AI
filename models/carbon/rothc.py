"""Run Rothamsted's official Python model using its upstream input format."""
import hashlib
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = 'https://github.com/Rothamsted-Models/RothC_Py/tree/bd90ce3cf616d5316042b73a3b1f09c5b6e3b361'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def simulate(source_path, inputs, *, expected_sha256=None, timeout=None):
    """Run a local pinned source file. Only path and pandas I/O are patched; no model equations changed."""
    import pandas as pd
    source_path=Path(source_path)
    if expected_sha256 is not None and sha256(source_path)!=expected_sha256:
        raise ValueError('source checksum does not match pinned file')
    source=source_path.read_text(encoding='utf-8')
    old='os.chdir("INPUT DIRECTORY PATH")'
    if source.count(old)!=1 or source.count('delim_whitespace=True')!=2:
        raise ValueError('unexpected upstream driver; inspect compatibility before execution')
    source=source.replace(old,'os.chdir(".")').replace('delim_whitespace=True',r'sep=r"\s+"')
    with TemporaryDirectory(prefix='deltax-rothc-') as tmp:
        tmp=Path(tmp)
        (tmp/'RothC_Py.py').write_text(source,encoding='utf-8')
        (tmp/'RothC_input.dat').write_bytes(Path(inputs).read_bytes())
        completed=subprocess.run([sys.executable,'RothC_Py.py'],cwd=tmp,check=True,capture_output=True,text=True,timeout=timeout)
        return {k:pd.read_csv(tmp/f'{k}_results.csv') for k in ('year','month')}


def compare_reference(directory):
    import numpy as np
    import pandas as pd
    directory=Path(directory)
    outputs=simulate(directory/'RothC_Py.py',directory/'RothC_input.dat')
    results={}
    for k,output in outputs.items():
        reference=pd.read_csv(directory/f'{k}_results.csv')
        if list(output.columns)!=list(reference.columns) or output.shape!=reference.shape:
            raise ValueError(f'{k} outputs have different shape/columns')
        values=output.select_dtypes(include='number').to_numpy()
        expected=reference.select_dtypes(include='number').to_numpy()
        results[k]={'rows':len(output),'max_abs_delta':float(np.max(np.abs(values-expected))),
                    'max_abs_diff_soc_t_C_ha':float(np.max(np.abs(output['SOC_t_C_ha']-reference['SOC_t_C_ha']))),
                    'matches':bool(np.allclose(values,expected,rtol=1e-8,atol=1e-8)),
                    'final_soc_t_C_ha':float(output['SOC_t_C_ha'].iloc[-1])}
    return {'source':SOURCE,'source_sha256':sha256(directory/'RothC_Py.py'),'input_sha256':sha256(directory/'RothC_input.dat'),
            'fixture':'upstream example; not DeltaX territory', 'status':'executed', 'outputs':results}

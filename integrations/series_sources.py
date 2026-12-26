"""Retrieve numeric CSV series from configurable local or HTTPS sources."""
import csv
import hashlib
import io
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlparse

def retrieve(sources, required_columns=(), validator=None):
    failures = []
    for source in sources:
        try:
            uri = source['uri'] if isinstance(source, dict) else source
            scheme = urlparse(uri).scheme
            if scheme == 'https':
                with urlopen(uri) as response:
                    if urlparse(response.geturl()).scheme != 'https':
                        raise ValueError('Insecure redirect')
                    raw = response.read()
            elif not scheme:
                raw = Path(uri).read_bytes()
            else:
                raise ValueError('Unsupported source protocol')
            reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
            if not set(required_columns).issubset(reader.fieldnames or []):
                raise ValueError('Required columns missing')
            rows = list(reader)
            if not rows:
                raise ValueError('Empty series')
            if validator is not None:
                validator(rows)
            return rows, {'source':uri,'sha256':hashlib.sha256(raw).hexdigest(),
                          'previous_failures':failures}
        except Exception as exc:
            failures.append({'source':str(source),'error':str(exc)})
    raise ValueError(f'No compatible source: {failures}')

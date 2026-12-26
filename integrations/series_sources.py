"""Retrieve numeric CSV series from configurable local or HTTPS sources."""
import csv
import hashlib
import io
import json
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
                with urlopen(uri, timeout=60) as response:
                    if urlparse(response.geturl()).scheme != 'https':
                        raise ValueError('Insecure redirect')
                    raw = response.read()
            elif not scheme:
                raw = Path(uri).read_bytes()
            else:
                raise ValueError('Unsupported source protocol')
            decoded = raw.decode('utf-8-sig')
            fmt = source.get('format') if isinstance(source,dict) else None
            if fmt is None:
                fmt = 'json' if decoded.lstrip().startswith(('[','{')) else ('tsv' if urlparse(uri).path.endswith('.tsv') else 'csv')
            if fmt == 'json':
                rows = json.loads(decoded)
                if isinstance(source,dict) and source.get('records_key'):
                    rows = rows[source['records_key']]
            elif fmt == 'jsonl':
                rows = [json.loads(line) for line in decoded.splitlines() if line.strip()]
            elif fmt in ('csv','tsv'):
                rows = list(csv.DictReader(io.StringIO(decoded),delimiter='\t' if fmt=='tsv' else ','))
            else:
                raise ValueError('Unsupported format: '+fmt)
            if not isinstance(rows,list) or any(not isinstance(row,dict) or not set(required_columns).issubset(row) for row in rows):
                raise ValueError('Required columns missing')
            if not rows:
                raise ValueError('Empty series')
            if validator is not None:
                validator(rows)
            return rows, {'source':uri,'sha256':hashlib.sha256(raw).hexdigest(),
                          'previous_failures':failures}
        except Exception as exc:
            failures.append({'source':str(source),'error':str(exc)})
    raise ValueError(f'No compatible source: {failures}')

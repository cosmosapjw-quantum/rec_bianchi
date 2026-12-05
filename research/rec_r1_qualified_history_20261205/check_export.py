"""Check all native provider values against the reference CSV and its declared prefix."""
import csv
import hashlib
import json
import sys
from pathlib import Path

fixture, output, receipt = map(Path, sys.argv[1:4])
with fixture.open() as f:
    supplied = {float(r['z']): (float(r['xe']), float(r['Tm_K']))
                for r in csv.DictReader(f)}
with output.open() as f:
    rows = [(float(r['z']),float(r['xe_per_H']),float(r['T_b_K']))
            for r in csv.DictReader(f, delimiter='\t')]
report = json.loads(receipt.read_text())
assert len(supplied) == 8001
assert all(a[0] > b[0] for a,b in zip(rows, rows[1:]))
n = report['saha_knots']
assert all(z > max(supplied) and t == report['t_cmb_k']*(1.0+z) for z,_,t in rows[:n])
assert len(rows[n:]) == len(supplied)
assert all(supplied[z] == (x,t) for z,x,t in rows[n:])
assert report['history_provider'] == 'supplied_history'
assert report['prefix_provider'] == 'saha_equilibrium'
assert 'independent' not in [report['history_provider'], report['prefix_provider']]
print(json.dumps({'source_rows_bitwise_roundtrip':len(supplied),'saha_prefix_rows':n,
    'z_join':rows[n][0],'temperature_at_join_K':rows[n][2],
    'output_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
    'legacy_sha256':'00f8e685dfea83b76f8eb402bf62ea7aa8d8809e9aa20568f2f1bdcca5776268',
    'reference_composition':{k:report[k] for k in ['f_he','n_h0_m3','mass_convention']}},
    indent=2))

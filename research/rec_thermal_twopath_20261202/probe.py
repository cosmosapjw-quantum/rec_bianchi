"""Recompute bath response from the pinned microscopic 48-shell endpoint samples."""
import csv, json
from pathlib import Path
root = Path(__file__).resolve().parents[2]
src = root / "research/rec_autonomous_rust_20261202/SHELL48.csv"
rows = [list(map(float, r[1:])) for r in csv.reader(src.open()) if r[0]=="ATOM"]
result = []
for n in (64,128,192):
    a,b,c = sorted((r for r in rows if int(r[1])==n), key=lambda r:r[2])
    for k in (0,1):
        direct=(c[3+k]-a[3+k])/(c[2]-a[2])/b[3+k]
        thermal=b[5+k]/(8.617333262145179e-5*3028.0305*b[3+k])-1.5
        result.append(dict(quadrature=n,interface=k,secant=direct,thermal=thermal,abs_error=abs(direct-thermal)))
assert max(v["abs_error"] for v in result)<2e-6
print(json.dumps(result,indent=2))

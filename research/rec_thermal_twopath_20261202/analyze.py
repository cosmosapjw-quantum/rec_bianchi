"""Summarize source-bound finite angular/atom runs. No optional Python packages."""
import csv
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))

def atomic(n, q):
    data=rows(here/f"atom_{n}_{q}.csv")
    assert len(data)==6
    out=[]
    for r in data:
        if float(r["r"])==1:
            assert float(r["ret_ev_m3_s"])==0
            out.append({
                "alpha":float(r["alpha"]),
                "alpha_relative_to_HyRec":float(r["alpha"])/float(r["canonical_alpha"])-1,
                "mean_ev":float(r["mean_ev"]),
                "mean_relative_to_HyRec":float(r["mean_ev"])/float(r["canonical_mean_ev"])-1,
            })
        elif float(r["r"])>1:
            assert not r["canonical_alpha"] and float(r["ret_ev_m3_s"])<0
        else:
            assert float(r["ret_ev_m3_s"])>0
    return out

angles=rows(here/"angles.csv")
assert len(angles)==1344
def moment(energy,beta,amp,lmax,q,l):
    target=tuple(map(float,(energy,beta,amp,lmax,q,l)))
    row=next(r for r in angles if tuple(float(r[k]) for k in ("E","beta","p4","L","q","l"))==target)
    return [float(row["ray"]),float(row["mode"])]
orders=[2,4,8,16,32,48]
out={"atom128":{n:atomic(n,128) for n in ([20,32,40] if len(sys.argv)==1 else [20,32,40,48])}}
for E,b,name in [(20.,0.,"rest"),(20.,0.1,"smooth"),(13.7,0.02,"threshold")]:
    series=[moment(E,b,0.5,l,128,0) for l in orders]
    out[name]={"full_monopole":series[-1][0],"L":orders,"monopole_error":[m-r for r,m in series]}
out["shared_tangent"]={}
for b in [.001,.0005]:
    minus=moment(20.,-b,0,4,128,1)
    plus=moment(20.,b,0,4,128,1)
    out["shared_tangent"][b]=[(p-m)/(2*b) for p,m in zip(plus,minus)]
assert abs(out["smooth"]["monopole_error"][2])<1e-12
assert all(abs(v)<1e-12 for v in out["rest"]["monopole_error"])
assert abs(out["threshold"]["monopole_error"][-1])>1e-3
if len(sys.argv)>1:
    out["atom48_quadrature"]={q:atomic(48,q) for q in [64,128,192]}
    qerr=[]
    for E,b in [(13.7,.02),(20.,.1)]:
        for amp in [0.,.5]:
            for lmax in orders:
                for l in range(min(4,lmax)+1):
                    a=moment(E,b,amp,lmax,64,l); z=moment(E,b,amp,lmax,128,l)
                    qerr.extend(abs(x-y) for x,y in zip(a,z))
    out["max_order64_128_absolute_ray_or_hierarchy"]=max(qerr)
    a=rows(here.parent/"rec_autonomous_rust_20261202/FINITE20_034_281.csv")
    b=rows(here/"finite20_561.csv")
    assert len(a)==len(b)==1151 and all(x["u"]==y["u"] for x,y in zip(a,b))
    assert all(a[0][k]==b[0][k] for k in ["x","T","Tr"])
    out["finite20_561"]={"steps":len(b)-1,"last_x":float(b[-1]["x"]),"last_T":float(b[-1]["T"]),
        "last_dx_from_281":float(b[-1]["x"])-float(a[-1]["x"]),
        "last_dT_from_281":float(b[-1]["T"])-float(a[-1]["T"]),
        "max_dx_from_281":max(abs(float(x["x"])-float(y["x"])) for x,y in zip(a,b)),
        "max_dT_from_281":max(abs(float(x["T"])-float(y["T"])) for x,y in zip(a,b)),
        "peak_T_minus_Tr":max(float(x["T"])-float(x["Tr"]) for x in b),
        "min_live_stock":min(float(x["min_stock"]) for x in b[1:]),
        "residual_max":{k:max(abs(float(x[k])) for x in b) for k in ["gas_res","thermal_K","energy_eV_H","nres","eres"]}}
print(json.dumps(out,indent=2))

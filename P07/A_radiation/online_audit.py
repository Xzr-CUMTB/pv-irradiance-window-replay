"""Describe independent day blocks and construct three real, causal CLI examples."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd

from online import ROOT, TATENO, XIANGHE, installed_data, query_role, selected
from online_data import BASE, OUT, STATIONS


def intervals(trace):
    methods=[("lightgbm","history_min_persistence"),("survival_gru","lightgbm"),("lightgbm","latest_threshold")]
    output=[]
    rng=np.random.default_rng(120701)
    for site,site_data in trace.groupby("site"):
        for a,b in methods:
            sub=site_data[site_data.method.isin([a,b])]
            left=sub[sub.method.eq(a)].set_index("issue").sort_index()
            right=sub[sub.method.eq(b)].set_index("issue").sort_index()
            assert left.index.equals(right.index) and left.oracle.equals(right.oracle)
            cols=["success","failed","started","wait_min"]
            data=pd.concat([left[cols].astype(int).add_suffix("_a"),right[cols].astype(int).add_suffix("_b"),
                            left.local_day,left.oracle.astype(int),pd.Series(1,index=left.index,name="n")],axis=1)
            blocks=data.groupby("local_day").sum()
            w=rng.multinomial(len(blocks),np.full(len(blocks),1/len(blocks)),2000)
            boot=pd.DataFrame(w@blocks.to_numpy(),columns=blocks.columns)
            boot.loc[len(boot)]=blocks.sum()
            f={"capture_difference":(boot.success_a-boot.success_b)/boot.oracle.replace(0,np.nan),
               "false_start_rate_difference":boot.failed_a/boot.started_a.replace(0,np.nan)-
                                               boot.failed_b/boot.started_b.replace(0,np.nan),
               "waiting_difference_min":(boot.wait_min_a-boot.wait_min_b)/boot.n}
            for n,x in f.items():
                used=x.iloc[:-1].dropna()
                lo,hi=np.quantile(used,[.025,.975]) if len(used) else (np.nan,np.nan)
                output.append(dict(site=site,method=a,reference=b,metric=n,n=len(left),day_blocks=len(blocks),
                                   finite_draws=len(used),point=x.iloc[-1],q025=lo,q975=hi))
    return pd.DataFrame(output)


def examples(path,out,model_folder):
    notes=[]
    out.mkdir(parents=True,exist_ok=True)
    roster=list(installed_data(path))
    for i,(site,source,role,support,geo) in enumerate(roster[:4],1):
        x,_,data=query_role(source,site,role,0,geo,support)
        indices=np.flatnonzero(selected(data)&data.latest.ge(600)&data.minute.eq(0))
        index=int(indices[len(indices)//3])
        t=data.iloc[index].utc
        zone,lat,lon=geo or STATIONS[site]
        hours=pd.date_range(end=t-pd.Timedelta(minutes=1),periods=60,freq="min")
        values=x[index]
        records=[dict(interval_start=v.isoformat(),value_w_m2=float(f)*1000) for v,(f,available) in zip(hours,values) if available]
        request=dict(clock=t.isoformat(),latitude=lat,longitude=lon,local_timezone=zone,latency_minutes=0,
                     task_minutes=15,threshold_w_m2=600,signal="measured_ghi",history=records)
        target=out/f"case_{i}.json"
        target.write_text(json.dumps(request,indent=2)+"\n",encoding="utf-8")
        CLI=BASE/"window_cli.py"
        command=[sys.executable,"-X","utf8","-B",str(CLI),"--input",str(target),"--models",str(model_folder)]
        process=subprocess.run(command,cwd=ROOT,text=True,encoding="utf-8",capture_output=True,check=True)
        result=json.loads(process.stdout)
        assert len(result["window_probability"])==5 and result["past_samples"]>=54
        monotone=np.asarray(list(result["window_probability"].values()))
        assert (np.diff(monotone)<=1e-8).all()
        (out/f"case_{i}_result.json").write_text(process.stdout,encoding="utf-8")
        notes.append(dict(fixture=i,support=site,origin_role=role,samples=len(records),action=result["action"],
                          probability_15m=result["window_probability"]["15"]))
    return pd.DataFrame(notes)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--external-sites",type=Path)
    cli.add_argument("--out",type=Path,default=OUT)
    cli.add_argument("--models",type=Path,default=BASE/"models")
    args=cli.parse_args()
    result=intervals(pd.read_csv(args.out/"online_ledger.csv"))
    result.to_csv(args.out/"online_day_intervals.csv",index=False)
    x=examples(args.external_sites,args.out/"examples",args.models)
    x.to_csv(args.out/"cli_cases.csv",index=False)
    print(f"Audited {len(result)} paired effects and replayed {len(x)} true-history CLI samples")


if __name__=="__main__":
    main()

#!/usr/bin/env python3
"""Safe orchestrator: records absent adapters as BLOCKED and never reports incomplete as PASS."""
import argparse, datetime, json, platform, subprocess, sys
from pathlib import Path
from verify_gate import ClaimResult, aggregate, make_report, source_inventory, write_json, environment

CLAIMS=["C1","C2","C3","C4","C5","C6","C7","C8","C9","C10"]
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--out",type=Path,default=Path("evidence"))
 p.add_argument("--sources",type=Path,default=Path("sources"))
 p.add_argument("--adapters",type=Path,default=Path("adapters"))
 a=p.parse_args()
 run_id=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+str(__import__("os").getpid())
 run=a.out/run_id; run.mkdir(parents=True,exist_ok=False)
 source_data={name:source_inventory(a.sources/name) for name in ["softspace-local-ai","hyperfactor-ipr","softnet","glean"]}
 write_json(run/"source_inventory.json",source_data)
 results=[]
 structural={
 "C1":("UNVERIFIABLE","No pinned baseline artifact, hardware inventory, workload definition and wall-clock records supplied."),
 "C2":("UNVERIFIABLE","No named search baseline, query set, hardware, measurement protocol or paired result supplied."),
 "C3":("UNVERIFIABLE","No model-specific before/after KV measurements and workload supplied."),
 "C6":("BLOCKED","Exact model/runtime and RTX 3070 reproduction adapter are not configured."),
 "C7":("BLOCKED","Pinned Lean checkout and explicit Lean audit adapter are not configured."),
 }
 for cid,(v,reason) in structural.items(): results.append(ClaimResult(cid,v,reason))
 for cid in ["C4","C5","C8","C9","C10"]:
  adapter=a.adapters/f"{cid.lower()}_adapter.py"
  repo_name={"C4":"softspace-local-ai","C5":"softspace-local-ai","C8":"glean","C9":"softnet","C10":"hyperfactor-ipr"}[cid]
  repo=a.sources/repo_name
  if not adapter.is_file() or not repo.is_dir():
   results.append(ClaimResult(cid,"BLOCKED",f"Required pinned source checkout or explicit adapter missing ({repo}, {adapter})."))
  else:
   results.append(ClaimResult(cid,"BLOCKED","Adapter present but this generic orchestrator requires a claim-specific reviewed invocation; no command was guessed."))
 for r in results: r.write(run/r.cid/"verdict.json")
 write_json(run/"run_manifest.json",{"run_id":run_id,"environment":environment(),"python":sys.version,"platform":platform.platform(),"sources":source_data,"policy":"Only PASS is verified; missing prerequisites are BLOCKED."})
 write_json(run/"verdicts.json",[{"cid":r.cid,"verdict":r.verdict,"reason":r.reason} for r in results])
 make_report(results,run/"REPORT.md",run_id)
 status=aggregate(results)
 print(f"RUN={run}\nSTATUS={status}")
 # Exit 1 for any FAIL/MISSING; exit 2 for incomplete, 0 only all ten PASS.
 sys.exit(0 if status=="PASS" else 1 if status=="FAIL" else 2)
if __name__=="__main__": main()

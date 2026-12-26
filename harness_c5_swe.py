#!/usr/bin/env python3
"""C5 evaluator adapter runner. Never guesses an evaluator command or model revision."""
import argparse, json, subprocess, sys
from pathlib import Path
from verify_gate import ClaimResult, sha256_file, write_json

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repo", required=True, type=Path)
    p.add_argument("--model-id", required=True)
    p.add_argument("--model-revision", required=True)
    p.add_argument("--manifest", required=True, type=Path)
    p.add_argument("--adapter", required=True, type=Path,
                   help="Executable project-owned adapter; must emit JSON with instance_results")
    p.add_argument("--out", required=True, type=Path)
    a=p.parse_args()
    out={"claim":"C5","model_id":a.model_id,"model_revision":a.model_revision}
    try:
        manifest=json.loads(a.manifest.read_text())
        instances=manifest.get("instances") if isinstance(manifest,dict) else manifest
        if not isinstance(instances,list) or len(instances)!=24:
            raise ValueError("held-out manifest must explicitly contain exactly 24 instances")
        ids=[x.get("instance_id") for x in instances if isinstance(x,dict)]
        if len(ids)!=24 or any(not x for x in ids) or len(set(ids))!=24:
            raise ValueError("manifest must contain 24 unique non-empty instance_id values")
        if not a.adapter.is_file():
            raise FileNotFoundError("explicit evaluation adapter not found")
        if not a.repo.is_dir():
            raise FileNotFoundError("repository checkout not found")
        cmd=[sys.executable,str(a.adapter),"--repo",str(a.repo),"--model-id",a.model_id,
             "--model-revision",a.model_revision,"--manifest",str(a.manifest)]
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=8*3600)
        out.update({"command":cmd,"returncode":r.returncode,"stdout":r.stdout[-12000:],"stderr":r.stderr[-12000:],
                    "manifest_sha256":sha256_file(a.manifest),"adapter_sha256":sha256_file(a.adapter)})
        if r.returncode:
            result=ClaimResult("C5","BLOCKED",f"Evaluation adapter failed (exit {r.returncode}); no score accepted.",out)
        else:
            try: data=json.loads(r.stdout)
            except json.JSONDecodeError:
                result=ClaimResult("C5","UNVERIFIABLE","Adapter output was not valid JSON.",out)
            else:
                rows=data.get("instance_results")
                if not isinstance(rows,list) or len(rows)!=24:
                    result=ClaimResult("C5","UNVERIFIABLE","Adapter must return exactly 24 instance_results.",out)
                else:
                    got={x.get("instance_id"):x for x in rows if isinstance(x,dict)}
                    if set(got)!=set(ids):
                        result=ClaimResult("C5","FAIL","Evaluated instance IDs do not exactly match the declared held-out manifest.",out)
                    elif any(type(got[i].get("resolved")) is not bool for i in ids):
                        result=ClaimResult("C5","UNVERIFIABLE","Each result must contain a boolean resolved field.",out)
                    else:
                        k=sum(got[i]["resolved"] for i in ids)
                        out["observed"]={"passed":k,"total":24,"pass_rate_percent":100*k/24}
                        # Exact reproduction is required; confidence intervals cannot excuse a different benchmark result.
                        result=ClaimResult("C5","PASS" if k==23 else "FAIL",
                            f"Observed {k}/24 resolved; claimed result is exactly 23/24.",out)
        result.write(a.out)
        print(f"{result.verdict}: {result.reason}")
    except Exception as e:
        result=ClaimResult("C5","BLOCKED",f"Prerequisite or harness error: {type(e).__name__}: {e}",out)
        result.write(a.out); print(f"{result.verdict}: {result.reason}")
        sys.exit(0)

if __name__=="__main__": main()

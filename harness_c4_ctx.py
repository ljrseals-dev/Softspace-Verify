#!/usr/bin/env python3
"""C4 requires an explicit adapter and matching hardware; no speculative API discovery."""
import argparse,json,subprocess,sys
from pathlib import Path
from verify_gate import ClaimResult

def main():
 p=argparse.ArgumentParser(); p.add_argument("--repo",type=Path,required=True); p.add_argument("--adapter",type=Path,required=True)
 p.add_argument("--out",type=Path,required=True); a=p.parse_args()
 try:
  r=subprocess.run(["nvidia-smi","--query-gpu=name,memory.total","--format=csv,noheader"],capture_output=True,text=True,timeout=15)
  if r.returncode or "3070" not in r.stdout:
   raise RuntimeError(f"RTX 3070 not detected: {r.stdout.strip() or r.stderr.strip()}")
  if not a.adapter.is_file(): raise FileNotFoundError("explicit context benchmark adapter missing")
  q=subprocess.run([sys.executable,str(a.adapter),"--repo",str(a.repo)],capture_output=True,text=True,timeout=7200)
  if q.returncode: raise RuntimeError(q.stderr[-3000:])
  d=json.loads(q.stdout)
  if d.get("max_context_tokens")<1_000_000_000_000: raise ValueError("1T-token workload not directly tested")
  if d.get("kv_cache_mib")>56.88: verdict="FAIL"
  else: verdict="PASS"
  result=ClaimResult("C4",verdict,"Direct adapter measurement recorded.",d)
 except Exception as e: result=ClaimResult("C4","BLOCKED",str(e))
 result.write(a.out); print(result.verdict,result.reason)
if __name__=="__main__": main()

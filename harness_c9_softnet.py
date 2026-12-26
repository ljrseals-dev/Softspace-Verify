#!/usr/bin/env python3
"""C9 requires an explicit load-test adapter and server-side telemetry."""
import argparse,json,subprocess,sys
from pathlib import Path
from verify_gate import ClaimResult
def main():
 p=argparse.ArgumentParser(); p.add_argument("--adapter",type=Path,required=True); p.add_argument("--repo",type=Path,required=True); p.add_argument("--players",type=int,default=250000); p.add_argument("--hz",type=int,default=20); p.add_argument("--duration",type=int,default=30); p.add_argument("--out",type=Path,required=True); a=p.parse_args()
 try:
  if not a.adapter.is_file(): raise FileNotFoundError("explicit load-test adapter missing")
  r=subprocess.run([sys.executable,str(a.adapter),"--repo",str(a.repo),"--players",str(a.players),"--hz",str(a.hz),"--duration",str(a.duration)],capture_output=True,text=True,timeout=4*3600)
  if r.returncode: raise RuntimeError(r.stderr[-3000:])
  d=json.loads(r.stdout)
  required=["independent_connections","server_tick_us_p50","server_tick_us_p99","server_rss_mb","per_client_kbps","server_side_measurement"]
  if any(k not in d for k in required): raise ValueError("adapter output missing required server telemetry")
  if d["independent_connections"]<a.players or d["server_side_measurement"] is not True:
   result=ClaimResult("C9","FAIL","Did not establish the requested number of independent clients with server-side measurements.",d)
  else:
   result=ClaimResult("C9","PASS" if d["server_tick_us_p99"]<=74 and d["server_rss_mb"]<=158.7 and d["per_client_kbps"]<=55.8 else "FAIL",
     "Compared measured p99 tick, server RSS and per-client bandwidth against the stated limits.",d)
 except Exception as e: result=ClaimResult("C9","BLOCKED",str(e))
 result.write(a.out); print(result.verdict,result.reason)
if __name__=="__main__": main()

#!/usr/bin/env python3
"""C8 is explicitly classified as classical simulation unless physical quantum hardware is evidenced."""
import argparse,json,subprocess,sys
from pathlib import Path
from verify_gate import ClaimResult
def main():
 p=argparse.ArgumentParser(); p.add_argument("--adapter",type=Path,required=True); p.add_argument("--repo",type=Path,required=True); p.add_argument("--out",type=Path,required=True); a=p.parse_args()
 try:
  if not a.adapter.is_file(): raise FileNotFoundError("explicit quantum simulation adapter missing")
  r=subprocess.run([sys.executable,str(a.adapter),"--repo",str(a.repo)],capture_output=True,text=True,timeout=7200)
  if r.returncode: raise RuntimeError(r.stderr[-2000:])
  d=json.loads(r.stdout)
  if d.get("execution_kind")!="classical_simulation":
   result=ClaimResult("C8","UNVERIFIABLE","Adapter must explicitly identify the execution kind.",d)
  else:
   result=ClaimResult("C8","PARTIAL","Classical simulation may reproduce reversible program behavior; it does not establish execution on a quantum computer or quantum advantage.",d)
 except Exception as e: result=ClaimResult("C8","BLOCKED",str(e))
 result.write(a.out); print(result.verdict,result.reason)
if __name__=="__main__": main()

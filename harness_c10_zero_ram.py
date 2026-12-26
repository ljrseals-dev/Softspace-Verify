#!/usr/bin/env python3
"""C10: measure mapping-layer allocations via explicit subprocess adapter + profiler."""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
from verify_gate import ClaimResult

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repo",required=True,type=Path)
    p.add_argument("--adapter",required=True,type=Path,
                   help="Adapter accepts --size N and emits JSON: mapping_heap_bytes, rss_bytes, bijective, roundtrip_ok")
    p.add_argument("--sizes",default="1000,1000000,1000000000,1000000000000")
    p.add_argument("--profiler",choices=["valgrind","heaptrack","none"],default="valgrind")
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args(); rows=[]
    try:
        if not a.repo.is_dir() or not a.adapter.is_file(): raise FileNotFoundError("repo or adapter missing")
        if a.profiler=="valgrind" and not shutil.which("valgrind"):
            raise RuntimeError("valgrind unavailable; profiler requirement not met")
        sizes=[int(x) for x in a.sizes.split(",")]
        for n in sizes:
            cmd=[sys.executable,str(a.adapter),"--repo",str(a.repo),"--size",str(n)]
            if a.profiler=="valgrind": cmd=["valgrind","--tool=massif","--massif-out-file="+str(a.out.parent/f"massif-{n}.out"),"--stacks=yes"]+cmd
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=1800)
            if r.returncode: raise RuntimeError(f"adapter/profiler failed at n={n}: {r.stderr[-2000:]}")
            # Adapter emits one JSON object on stdout; profiler diagnostics remain stderr.
            d=json.loads(r.stdout.strip().splitlines()[-1])
            required=("mapping_heap_bytes","rss_bytes","bijective","roundtrip_ok")
            if any(k not in d for k in required): raise ValueError(f"adapter missing required fields at n={n}")
            if type(d["mapping_heap_bytes"]) is not int or type(d["rss_bytes"]) is not int: raise ValueError("memory fields must be integer bytes")
            rows.append({"size":n,**d,"stderr_tail":r.stderr[-1000:]})
        if not all(x["bijective"] is True and x["roundtrip_ok"] is True for x in rows):
            verdict="FAIL"; reason="Address mapping failed bijection or inverse round-trip checks."
        elif all(x["mapping_heap_bytes"]==0 for x in rows):
            verdict="PASS"; reason="No mapping-layer heap allocation observed at tested sizes; this does not mean the process uses zero RAM."
        else:
            verdict="FAIL"; reason="Mapping-layer heap allocation was observed; literal zero-allocation interpretation is contradicted."
        ev={"profiler":a.profiler,"measurements":rows,"interpretation":"Mapping-layer allocation only; code, stack, runtime, OS and unrelated process memory are not zero."}
        result=ClaimResult("C10",verdict,reason,ev)
    except Exception as e:
        result=ClaimResult("C10","BLOCKED",f"{type(e).__name__}: {e}",{"profiler":a.profiler,"measurements":rows})
    result.write(a.out); print(f"{result.verdict}: {result.reason}")

if __name__=="__main__": main()

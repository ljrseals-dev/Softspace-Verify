# Softspace / Merlin Research Claims Verification

A fail-closed, evidence-first harness for evaluating ten public research claims.
This repository is an **independent verification framework**, not an endorsement
of the claims and not a report that any claim has passed.

## Quick start

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[test]"
python -m pytest
python run_all.py --out evidence
```

Hardware-specific tests are blocked unless their prerequisites are explicitly
available. The framework never substitutes extrapolation for direct reproduction.

## Claim policy

`PASS`, `PARTIAL`, `FAIL`, `BLOCKED`, and `UNVERIFIABLE` are evidence outcomes.
`MISSING` is an infrastructure outcome. Only `PASS` satisfies a verification
gate. A run with blocked or unverified claims is **INCOMPLETE**, not green.

| Claim | Subject | Default treatment |
|---|---|---|
| C1 | 220k GPUs / 20 days to under one hour | UNVERIFIABLE without pinned baseline |
| C2 | 1,000,000x search | UNVERIFIABLE without named baseline |
| C3 | 300,000,000x KV reduction | UNVERIFIABLE without both endpoints |
| C4 | 1T-token O(1) context / 56.88 MiB / RTX 3070 | BLOCKED until exact artifact + hardware |
| C5 | 23/24 held-out SWE | BLOCKED until exact model, split and evaluator |
| C6 | 70.95 tok/s on RTX 3070 | BLOCKED until exact model + hardware |
| C7 | 6,500+ Lean proofs | Requires pinned source and Lean build/audit |
| C8 | Reversible quantum programs on classical silicon | Measures simulation; does not establish quantum advantage |
| C9 | 250k-player softnet server | Requires genuine load generator and server-side instrumentation |
| C10 | Zero-RAM bijective addressing | Tests mapping-specific allocation, not literal zero process RAM |

## Evidence integrity

Each run is isolated under a timestamped directory. `run_manifest.json` records
source revisions, runtime, platform, commands, and SHA-256 hashes of files that
were actually collected. Missing sources are recorded, never silently ignored.
Do not execute untrusted repository build scripts on a privileged host. Use a
disposable, network-restricted VM/container for third-party code.

## Important limitations

- This framework does not fetch or trust mutable `main` branches as evidence.
  Supply pinned local checkouts or immutable commit identifiers.
- C5 requires a project-specific adapter. It will not guess an evaluation
  command, parse arbitrary console output, or treat a filename match as proof.
- C10 requires an explicit adapter and profiler. It does not guess Python APIs.
- C4/C6 require the named GPU and exact model/runtime; a different GPU is not
  an equivalent reproduction.
- CI defaults to an incomplete result when evidence is absent. Configure a
  self-hosted runner only after hardening it; do not expose secrets to PR code.

## Outputs

- `evidence/<run-id>/REPORT.md`
- `evidence/<run-id>/verdicts.json`
- `evidence/<run-id>/run_manifest.json`
- per-claim JSON and raw logs under each claim directory.

"""Shared evidence, hashing, verdict and report helpers."""
from __future__ import annotations
import hashlib, json, platform, subprocess, sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

VERDICTS = {"PASS", "PARTIAL", "FAIL", "BLOCKED", "UNVERIFIABLE", "MISSING"}

@dataclass
class ClaimResult:
    cid: str
    verdict: str
    reason: str
    evidence: dict[str, Any] | None = None

    def __post_init__(self):
        if self.verdict not in VERDICTS:
            raise ValueError(f"invalid verdict: {self.verdict}")

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2) + "\n", encoding="utf-8")

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def source_inventory(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False, "path": str(path)}
    files = []
    for p in sorted(path.rglob("*")):
        if p.is_file() and ".git" not in p.parts:
            try:
                files.append({"path": str(p.relative_to(path)), "sha256": sha256_file(p), "bytes": p.stat().st_size})
            except OSError as e:
                files.append({"path": str(p.relative_to(path)), "error": str(e)})
    head = None
    if (path / ".git").exists():
        r = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True)
        if r.returncode == 0:
            head = r.stdout.strip()
    return {"exists": True, "path": str(path), "git_head": head, "files": files}

def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def aggregate(results: list[ClaimResult]) -> str:
    if any(r.verdict in {"FAIL", "MISSING"} for r in results):
        return "FAIL"
    if all(r.verdict == "PASS" for r in results):
        return "PASS"
    return "INCOMPLETE"

def make_report(results: list[ClaimResult], out: Path, run_id: str) -> None:
    names = {
      "C1":"220,000 GPUs / 20 days to under one hour",
      "C2":"1,000,000x+ search",
      "C3":"300,000,000x+ KV reduction",
      "C4":"1T-token O(1) context in 56.88 MiB on RTX 3070",
      "C5":"95.83% (23/24) held-out SWE",
      "C6":"70.95 tokens/s on RTX 3070",
      "C7":"6,500+ Lean 4 proofs",
      "C8":"Reversible arbitrary-nesting quantum programs on classical silicon",
      "C9":"250k players / 20 Hz / 74 µs tick / 158.7 MB RAM",
      "C10":"Zero-RAM bijective virtual addressing",
    }
    lines = ["# Verification report", "", f"- Run: `{run_id}`", f"- Overall CI status: **{aggregate(results)}**",
             "", "Only `PASS` counts as verified. `BLOCKED`, `UNVERIFIABLE`, and `PARTIAL` are incomplete, not successful verification.", "",
             "| Claim | Verdict | Subject |", "|---|---|---|"]
    for r in results:
        lines.append(f"| {r.cid} | **{r.verdict}** | {names.get(r.cid, r.cid)} |")
    for r in results:
        lines += ["", f"## {r.cid} — {r.verdict}", "", f"**Finding:** {r.reason}"]
        if r.evidence:
            lines += ["", "```json", json.dumps(r.evidence, indent=2)[:12000], "```"]
    lines += ["", "## Interpretation", "",
      "This report records what the collected evidence supports. It does not infer that an unavailable test passed, and it does not treat a simulation as a physical quantum computation.",
      ""]
    out.write_text("\n".join(lines), encoding="utf-8")

def environment() -> dict[str, str]:
    return {"python": sys.version, "platform": platform.platform()}

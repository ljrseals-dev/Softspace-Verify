from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verify_gate import ClaimResult, aggregate, sha256_file

def test_only_all_pass_is_pass():
    assert aggregate([ClaimResult("C1","PASS","ok")])=="PASS"
    assert aggregate([ClaimResult("C1","BLOCKED","no hardware")])=="INCOMPLETE"
    assert aggregate([ClaimResult("C1","UNVERIFIABLE","no baseline")])=="INCOMPLETE"

def test_fail_is_fail():
    assert aggregate([ClaimResult("C1","PASS","ok"),ClaimResult("C2","FAIL","bad")])=="FAIL"

def test_sha256(tmp_path):
    f=tmp_path/"x"; f.write_text("abc")
    assert sha256_file(f)=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"

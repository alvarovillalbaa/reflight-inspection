"""Verify aggregate delay budgets in a Gitless stage with both source owners."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_adaptive_cadence_export import OWNER, ROOT, WRAPPER, digest, need

STUDY = OWNER/"successors/gfrp-aggregate-delivery-delay-v1"
RECEIPT = OWNER/"docs/results/2026/12-02/gfrp-sparse-delivery-delay-verification.json"


def verify(freeze_pin,study_pin,runtimes):
    freeze = STUDY/"freeze.json"
    need(digest(ROOT/freeze)==freeze_pin,"pinned aggregate delay method")
    method = json.loads((ROOT/freeze).read_bytes())
    pin = method["sparse_receipt_sha256"]
    need(digest(ROOT/RECEIPT)==pin,"pinned sparse delivery receipt")
    files = {Path(p):h for p,h in json.loads((ROOT/RECEIPT).read_bytes())["files_sha256"].items()}
    first = STUDY/"results/first-attempt.json"
    tool = Path(__file__).resolve().relative_to(ROOT)
    files.update({RECEIPT:pin,freeze:freeze_pin,STUDY/"results/study.json":study_pin,
                  first:digest(ROOT/first),tool:digest(ROOT/tool)})
    files.update({STUDY/n:h for n,h in method["files_sha256"].items()})
    owners = {"reflight-inspection","propulsion-durability"}
    for path,expected in files.items():
        src = ROOT/path
        need(src.resolve()==src and src.is_relative_to(ROOT) and path.parts[0] in owners
             and ".git" not in path.parts and digest(src)==expected,"confined checked input")
    size = sum((ROOT/p).stat().st_size for p in files)
    need(size<=6*1024**2,"bounded hardlinked input stage")

    with TemporaryDirectory(prefix="ae07-aggregate-delivery-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path,expected in files.items():
            dst = stage/path
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(ROOT/path,dst)
            need(digest(dst)==expected,"pinned staged payload")
        need({p.name for p in stage.iterdir()}==owners and not any(stage.rglob(".git")),"both Gitless source owners")

        def check(action,runtime):
            entry = str(STUDY/"run_aggregate.py")
            cmd = [runtime,"-I","-S","-B","-c",WRAPPER,str(ROOT),entry,action,
                   "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=900)
            need(got.returncode==0,got.stderr)
            if action=="audit":
                independent = json.loads(got.stdout)
                need(independent["status"]== "PASS" and independent["study_sha256"]==study_pin,
                     "same independent audit")
                kind,index = "study",-1
            else:
                need(got.stdout.strip()==study_pin,"byte-identical aggregate-delay replay")
                independent = None
                kind,index = "freeze",-3
            cmd[index] = "0"*64
            bad = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=30)
            need(bad.returncode!=0 and "pinned" in bad.stderr,"incorrect pin refused")
            return action,independent,f"wrong {kind} pin rejected"

        audit,controls = None,{}
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(check,action,runtime) for action,runtime in runtimes.items()]
            for task in as_completed(tasks):
                action,independent,label = task.result()
                if independent is not None:
                    audit = independent
                controls[action] = label
                print(f"Gitless aggregate delivery {action} passed",file=sys.stderr,flush=True)
    need(audit is not None and not stage.exists() and all(digest(ROOT/p)==h for p,h in files.items()),
         "removed stage and retained inputs")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,
            "byte_identical_replay":True,"independent_audit":audit,"wrong_pin_controls":controls,
            "source_files":len(files),"logical_bytes":size,"payload_bytes_copied":0,
            "gitless":True,"temporary_export_removed":True,"staged_owners":sorted(owners),
            "denial_probes_per_process":6,"files_sha256":{str(p):h for p,h in files.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))

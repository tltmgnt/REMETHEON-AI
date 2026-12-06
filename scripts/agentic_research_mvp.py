#!/usr/bin/env python3
"""Small, offline research-record and benchmark MVP; it does not certify mathematics."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from datetime import datetime, timezone

SCHEMA = "remetheon.agentic-research-record/1"
BENCH_SCHEMA = "remetheon.agentic-research-benchmark/1"
HEX = re.compile(r"^[0-9a-f]{64}$")
IDENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
STATES = {"hypothesis", "computationally_supported", "counterexample_found",
           "formalized", "formally_verified", "semantic_review_pending",
           "novelty_under_review", "independently_reviewed", "rejected", "open"}
TRANSITIONS = {
    "hypothesis": {"computationally_supported", "counterexample_found", "formalized", "rejected", "open"},
    "computationally_supported": {"counterexample_found", "formalized", "rejected", "open"},
    "counterexample_found": {"hypothesis", "rejected", "open"},
    "formalized": {"formally_verified", "rejected", "open"},
    "formally_verified": {"semantic_review_pending", "novelty_under_review", "open"},
    "semantic_review_pending": {"novelty_under_review", "independently_reviewed", "open"},
    "novelty_under_review": {"independently_reviewed", "open"},
    "independently_reviewed": {"open"},
    "rejected": {"hypothesis", "open"},
    "open": {"hypothesis", "computationally_supported", "counterexample_found", "formalized", "rejected"},
}
OUTCOMES = {"verified", "refuted", "timeout", "failed", "skipped"}

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file(): raise ValueError("input must be a regular, non-symlink file")
    raw=p.read_bytes()
    if len(raw)>2_000_000: raise ValueError("input exceeds 2 MB")
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError("duplicate JSON key: "+k)
            d[k]=v
        return d
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("non-finite JSON: "+x)))

def safe_write_new(path, obj):
    p=Path(path)
    if p.exists() or p.is_symlink(): raise ValueError("refusing to overwrite existing output")
    if not p.parent.is_dir(): raise ValueError("output parent must be an existing directory")
    if any(parent.is_symlink() for parent in (p.parent, *p.parent.parents)):
        raise ValueError("symlink in output directory ancestry")
    data=canonical(obj)+b"\n"
    fd,tmp=tempfile.mkstemp(prefix=".research-record-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
        os.link(tmp,p)
    finally:
        os.unlink(tmp)

def validate_record(r):
    required={"schema","record_id","title","objective","status","created_at","updated_at",
              "artifacts","events","event_head","claims","limitations"}
    if not isinstance(r,dict) or set(r)!=required: raise ValueError("record fields do not match schema")
    if r["schema"]!=SCHEMA: raise ValueError("unsupported record schema")
    for k in ("record_id","title","objective"):
        if not isinstance(r[k],str) or not r[k].strip(): raise ValueError("missing "+k)
    if not IDENT.fullmatch(r["record_id"]): raise ValueError("invalid record_id")
    if r["status"] not in STATES: raise ValueError("unknown evidence status")
    for k in ("created_at","updated_at"):
        datetime.fromisoformat(r[k].replace("Z","+00:00"))
    if not isinstance(r["claims"],list) or not all(isinstance(x,str) for x in r["claims"]): raise ValueError("claims must be strings")
    if not isinstance(r["limitations"],list) or not all(isinstance(x,str) for x in r["limitations"]): raise ValueError("limitations must be strings")
    if not isinstance(r["artifacts"],list): raise ValueError("artifacts must be a list")
    seen=set()
    for a in r["artifacts"]:
        if not isinstance(a,dict) or set(a)!={"artifact_id","kind","sha256","uri"}: raise ValueError("invalid artifact entry")
        if not IDENT.fullmatch(a["artifact_id"]) or a["artifact_id"] in seen: raise ValueError("invalid or duplicate artifact id")
        seen.add(a["artifact_id"])
        if not isinstance(a["kind"],str) or not a["kind"] or not isinstance(a["uri"],str) or not a["uri"]: raise ValueError("invalid artifact metadata")
        if not isinstance(a["sha256"],str) or not HEX.fullmatch(a["sha256"]): raise ValueError("artifact requires lowercase SHA-256")
    if not isinstance(r["events"],list) or len(r["events"])>10000: raise ValueError("invalid/bounded event history")
    prev="0"*64
    status="hypothesis"
    for i,e in enumerate(r["events"]):
        if not isinstance(e,dict) or set(e)!={"seq","from","to","at","reason","prev_hash","hash"}: raise ValueError("invalid event fields")
        if e["seq"]!=i+1 or e["prev_hash"]!=prev: raise ValueError("event sequence or chain mismatch")
        if e["to"] not in STATES or e["from"]!=status or e["to"] not in TRANSITIONS.get(status,set()): raise ValueError("event state chain mismatch")
        if not isinstance(e["reason"],str) or not e["reason"].strip(): raise ValueError("event reason required")
        datetime.fromisoformat(e["at"].replace("Z","+00:00"))
        payload={k:e[k] for k in ("seq","from","to","at","reason","prev_hash")}
        if e["hash"]!=sha(canonical(payload)): raise ValueError("event hash mismatch")
        prev=e["hash"]; status=e["to"]
    if r["event_head"]!=prev or status!=r["status"]: raise ValueError("record head/status mismatch")
    if r["events"] and r["created_at"]>r["events"][0]["at"]: raise ValueError("event precedes creation timestamp")
    return {"valid":True,"status":r["status"],"events":len(r["events"]),"artifacts":len(r["artifacts"]),
            "event_chain_sha256":prev,"authority":"local-structure-only"}

def init_record(args):
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    r={"schema":SCHEMA,"record_id":args.id,"title":args.title,"objective":args.objective,
       "status":"hypothesis","created_at":now,"updated_at":now,"artifacts":[],"events":[],
       "event_head":"0"*64,"claims":[],"limitations":["No mathematical, semantic, novelty, or independent-review certification is implied."]}
    validate_record(r); safe_write_new(args.output,r)
    print(json.dumps({"created":args.output,"status":"hypothesis","schema":SCHEMA}))

def validate_cmd(args):
    print(json.dumps(validate_record(load(args.record)),indent=2))

def transition(args):
    r=load(args.record); validate_record(r)
    if r["status"]!=args.expected: raise ValueError("compare-and-set failed: current status is "+r["status"])
    if args.to not in TRANSITIONS[r["status"]]: raise ValueError("transition not permitted by policy")
    if not args.reason.strip(): raise ValueError("transition reason is required")
    seq=len(r["events"])+1; at=datetime.now(timezone.utc).isoformat(timespec="seconds")
    payload={"seq":seq,"from":r["status"],"to":args.to,"at":at,"reason":args.reason.strip(),"prev_hash":r["event_head"]}
    event={**payload,"hash":sha(canonical(payload))}
    r["events"].append(event);r["event_head"]=event["hash"];r["status"]=args.to;r["updated_at"]=at
    validate_record(r)
    # Atomic replacement; refuse symlinks and keep a backup-free single-file ledger.
    p=Path(args.record)
    if p.is_symlink() or not p.is_file(): raise ValueError("record path must remain a regular non-symlink file")
    if any(parent.is_symlink() for parent in (p.parent, *p.parent.parents)): raise ValueError("symlink in record directory ancestry")
    fd,tmp=tempfile.mkstemp(prefix=".research-update-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(canonical(r)+b"\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    print(json.dumps({"record_id":r["record_id"],"status":r["status"],"event_hash":event["hash"]}))

def benchmark(args):
    b=load(args.manifest)
    if not isinstance(b,dict) or set(b)!={"schema","benchmark_id","partition","tuned_on","tasks"}: raise ValueError("benchmark manifest exact fields required")
    if b["schema"]!=BENCH_SCHEMA or b["partition"] not in {"development","validation","held-out-test"}: raise ValueError("invalid schema/partition")
    if not isinstance(b["tuned_on"],list) or b["partition"] in b["tuned_on"]: raise ValueError("partition leakage: evaluated partition appears in tuned_on")
    tasks=b["tasks"]
    if not isinstance(tasks,list) or not tasks or len(tasks)>10000: raise ValueError("tasks must contain 1..10000 cases")
    ids=set()
    for t in tasks:
        if not isinstance(t,dict) or set(t)!={"id","expected"} or not IDENT.fullmatch(t["id"]) or t["id"] in ids or t["expected"] not in {"verified","refuted"}: raise ValueError("invalid/duplicate task")
        ids.add(t["id"])
    results=load(args.results)
    if not isinstance(results,dict) or set(results)!={"benchmark_id","system","runs"} or results["benchmark_id"]!=b["benchmark_id"] or not isinstance(results["system"],str) or not results["system"].strip(): raise ValueError("results manifest mismatch")
    if not isinstance(results["runs"],list): raise ValueError("runs must be list")
    observed={}
    for x in results["runs"]:
        if not isinstance(x,dict) or set(x)!={"task_id","outcome"} or x["task_id"] not in ids or x["task_id"] in observed or x["outcome"] not in OUTCOMES: raise ValueError("invalid, duplicate, or unknown run")
        observed[x["task_id"]]=x["outcome"]
    total=len(tasks);correct=sum(observed.get(t["id"])==t["expected"] for t in tasks)
    counts={k:sum(observed.get(t["id"],"unattempted")==k for t in tasks) for k in sorted(OUTCOMES|{"unattempted"})}
    report={"schema":"remetheon.agentic-research-evaluation/1","benchmark_id":b["benchmark_id"],"partition":b["partition"],
            "system":results["system"],"n":total,"correct":correct,"accuracy":correct/total,"counts":counts,
            "missing_runs":total-len(observed),"authoritative":False,
            "interpretation":"Descriptive finite benchmark score only; does not establish general theorem proving, novelty, or scientific validity."}
    print(json.dumps(report,indent=2,sort_keys=True))

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    q=sub.add_parser("init",help="create a new hypothesis research record")
    q.add_argument("--id",required=True);q.add_argument("--title",required=True);q.add_argument("--objective",required=True);q.add_argument("--output",required=True);q.set_defaults(fn=init_record)
    q=sub.add_parser("validate",help="validate record schema and event hash chain")
    q.add_argument("record");q.set_defaults(fn=validate_cmd)
    q=sub.add_parser("transition",help="append a policy-checked evidence-state event")
    q.add_argument("record");q.add_argument("--expected",required=True,choices=sorted(STATES));q.add_argument("--to",required=True,choices=sorted(STATES));q.add_argument("--reason",required=True);q.set_defaults(fn=transition)
    q=sub.add_parser("evaluate",help="score exact finite benchmark manifest and run outcomes")
    q.add_argument("--manifest",required=True);q.add_argument("--results",required=True);q.set_defaults(fn=benchmark)
    args=p.parse_args()
    try:args.fn(args)
    except (ValueError,KeyError,TypeError,OSError,json.JSONDecodeError) as e:
        print("error: "+str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":sys.exit(main())

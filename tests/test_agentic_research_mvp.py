"""Tests for the offline agentic-research MVP; run python tests/test_agentic_research_mvp.py."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SOURCE=Path(__file__).resolve().parents[1]/"scripts"/"agentic_research_mvp.py"
spec=importlib.util.spec_from_file_location("agentic_research_mvp",SOURCE)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class RecordTests(unittest.TestCase):
    def record(self):
        return {"schema":m.SCHEMA,"record_id":"case-1","title":"Test","objective":"Check invariant",
          "status":"hypothesis","created_at":"2026-01-01T00:00:00+00:00","updated_at":"2026-01-01T00:00:00+00:00",
          "artifacts":[],"events":[],"event_head":"0"*64,"claims":[],"limitations":["not certified"]}
    def test_valid_empty_record(self): self.assertTrue(m.validate_record(self.record())["valid"])
    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.json";p.write_text('{"x":1,"x":2}')
            with self.assertRaises(ValueError):m.load(p)
    def test_event_tamper_detected(self):
        r=self.record();payload={"seq":1,"from":"hypothesis","to":"formalized","at":"2026-01-01T00:00:00+00:00","reason":"test","prev_hash":"0"*64}
        e={**payload,"hash":m.sha(m.canonical(payload))};r["events"]=[e];r["event_head"]=e["hash"];r["status"]="formalized"
        self.assertTrue(m.validate_record(r)["valid"]);r["events"][0]["reason"]="tampered"
        with self.assertRaises(ValueError):m.validate_record(r)
    def test_bad_transition_rejected(self):
        self.assertNotIn("independently_reviewed",m.TRANSITIONS["hypothesis"])
    def test_output_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"record.json";p.write_text("keep")
            with self.assertRaises(ValueError):m.safe_write_new(p,self.record())
            self.assertEqual(p.read_text(),"keep")
    def test_benchmark_partition_leakage(self):
        b={"schema":m.BENCH_SCHEMA,"benchmark_id":"b1","partition":"held-out-test","tuned_on":["held-out-test"],"tasks":[{"id":"q1","expected":"verified"}]}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"b.json";p.write_text(json.dumps(b))
            class A:manifest=str(p);results=""
            with self.assertRaises(ValueError):m.benchmark(A())
    def test_benchmark_counts_missing_and_failure(self):
        b={"schema":m.BENCH_SCHEMA,"benchmark_id":"b2","partition":"held-out-test","tuned_on":["development"],"tasks":[{"id":"q1","expected":"verified"},{"id":"q2","expected":"refuted"},{"id":"q3","expected":"verified"}]}
        r={"benchmark_id":"b2","system":"test-system","runs":[{"task_id":"q1","outcome":"verified"},{"task_id":"q2","outcome":"failed"}]}
        with tempfile.TemporaryDirectory() as d:
            bp=Path(d)/"b.json";rp=Path(d)/"r.json";bp.write_text(json.dumps(b));rp.write_text(json.dumps(r))
            class A:manifest=str(bp);results=str(rp)
            # Capture CLI JSON through a redirected stdout stream.
            import contextlib,io
            out=io.StringIO()
            with contextlib.redirect_stdout(out):m.benchmark(A())
            report=json.loads(out.getvalue())
            self.assertEqual(report["correct"],1);self.assertEqual(report["n"],3)
            self.assertEqual(report["counts"]["unattempted"],1);self.assertEqual(report["counts"]["failed"],1)
if __name__=="__main__":unittest.main()

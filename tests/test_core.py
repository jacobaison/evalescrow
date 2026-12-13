import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from evalescrow import Journal, GovernanceError, fingerprint

class JournalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "journal.sqlite"
        self.file = self.root / "input.csv"
        self.file.write_text("1,2,3")
        self.j = Journal(self.path)
        self.plan = {"hypothesis":"H1", "metric":"mean", "decision_rule":"mean > 0",
                     "trials":["a","b"], "budget":1, "inputs":{"data":fingerprint(self.file)}}
    def freeze(self):
        return self.j.freeze(self.plan)
    def approve(self):
        self.j.approve("reviewer", self.freeze())
    def start(self, trial="a"):
        return self.j.start(trial, {"data":self.file})
    def test_lifecycle(self):
        self.approve()
        self.start()
        self.j.finish("a", "completed", {"mean":2})
        head = self.j.close("Done")
        report = Journal(self.path).report(head)
        self.assertTrue(report["state"]["closed"])
        self.assertEqual(report["state"]["trials"]["a"]["evidence"]["mean"], 2)
        self.assertEqual(report["events"], 5)
    def test_frozen_plan(self):
        head = self.freeze()
        self.plan["budget"] = 2
        with self.assertRaises(GovernanceError):
            self.freeze()
        self.assertEqual(self.j.report()["state"]["plan_hash"], head)
    def test_invalid_budget(self):
        for invalid in (0, -1, 3, True, 1.5):
            self.plan["budget"] = invalid
            with self.assertRaises(GovernanceError):
                self.freeze()
        self.assertEqual(self.j.report()["events"], 0)
    def test_duplicate_trial_ids(self):
        self.plan["trials"] = ["a","a"]
        with self.assertRaises(GovernanceError):
            self.freeze()
    def test_approval_required(self):
        self.freeze()
        with self.assertRaises(GovernanceError):
            self.start()
    def test_wrong_approval_hash(self):
        self.freeze()
        with self.assertRaises(GovernanceError):
            self.j.approve("r", "0"*64)
    def test_modified_input(self):
        self.approve()
        self.file.write_text("changed")
        with self.assertRaises(GovernanceError):
            self.start()
        self.assertEqual(self.j.report()["state"]["trials"], {})
    def test_extra_input(self):
        self.approve()
        with self.assertRaises(GovernanceError):
            self.j.start("a", {"data":self.file,"extra":self.file})
    def test_unregistered_trial(self):
        self.approve()
        with self.assertRaises(GovernanceError):
            self.start("other")
    def test_budget_failed_trial(self):
        self.approve()
        self.start()
        self.j.finish("a", "failed", {"reason":"crash"})
        with self.assertRaises(GovernanceError):
            self.start("b")
    def test_duplicate_attempt(self):
        self.approve()
        self.start()
        with self.assertRaises(GovernanceError):
            self.start()
    def test_finish_before_start(self):
        self.approve()
        with self.assertRaises(GovernanceError):
            self.j.finish("a","completed",{"mean":2})
    def test_no_missing_evidence(self):
        self.approve()
        self.start()
        with self.assertRaises(GovernanceError):
            self.j.finish("a","failed",{})
    def test_no_nonfinite_evidence(self):
        self.approve()
        self.start()
        with self.assertRaises(GovernanceError):
            self.j.finish("a","completed",{"mean":float("nan")})
    def test_pending_trial_blocks_close(self):
        self.approve()
        self.start()
        with self.assertRaises(GovernanceError):
            self.j.close("Done")
    def test_closed_blocks_new_actions(self):
        self.approve()
        self.j.close("No trials")
        with self.assertRaises(GovernanceError):
            self.start()
    def test_parallel_budget(self):
        self.approve()
        def run(t):
            try:
                self.start(t)
                return True
            except GovernanceError:
                return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(run, ["a","b"])), 1)
        self.assertEqual(len(self.j.report()["state"]["trials"]), 1)
    def test_body_tampering(self):
        self.approve()
        with sqlite3.connect(str(self.path)) as db:
            body = json.loads(db.execute("SELECT body FROM events WHERE seq=1").fetchone()[0])
            body["data"]["plan"]["metric"] = "changed"
            db.execute("UPDATE events SET body=? WHERE seq=1", (json.dumps(body),))
        with self.assertRaises(GovernanceError):
            self.j.report()
    def test_external_head_detects_tail_deletion(self):
        self.approve()
        head = self.start()
        with sqlite3.connect(str(self.path)) as db:
            db.execute("DELETE FROM events WHERE seq=3")
        with self.assertRaises(GovernanceError):
            self.j.report(head)
    def test_fingerprints_known_vector(self):
        self.file.write_bytes(b"abc")
        self.assertEqual(fingerprint(self.file), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

if __name__ == "__main__":
    unittest.main()

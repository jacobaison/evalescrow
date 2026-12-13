import os
import copy
import json
import secrets
import sqlite3
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from urllib import request, error
from evalescrow.core import GovernanceError, digest
from evalescrow.gateway import Gateway, holdout_commitment, sign_approval
from evalescrow.transport import make_server

class GatewayTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name)/"eval.sqlite"
        self.key, self.salt = secrets.token_bytes(32), secrets.token_bytes(32)
        self.labels = [0,1,0,1]
        self.plan = {"study":"demo","metric":"binary_accuracy","trials":["a","b"],"budget":1,
                     "holdout_commitment":holdout_commitment(self.labels,self.salt)}
        self.g = self.reopen()
    def reopen(self):
        return Gateway(self.path,self.plan,self.labels,self.salt,self.key)
    def submission(self, trial="a", preds=None, **kwargs):
        if preds is None:
            preds = [0,1,1,1]
        claims = {"protocol":digest(self.plan),"trial":trial,"candidate":"a"*64,
                  "predictions":digest(preds),"nonce":secrets.token_hex(32),"expires":int(time.time())+60}
        claims.update(kwargs)
        return {"authorization":sign_approval(self.key,claims),"candidate":claims["candidate"],"predictions":preds}
    def test_valid_aggregate(self):
        r = self.g.evaluate(self.submission())
        self.assertEqual(r["body"]["score"], .75)
        self.assertEqual(digest(r["body"]),r["hash"])
        self.assertNotIn("labels",r["body"])
        self.assertEqual(self.g.report(r["hash"])["used"],1)
    def test_missing_approval(self):
        with self.assertRaises(GovernanceError):
            self.g.evaluate({"predictions":[0,1,1,1]})
    def test_wrong_key(self):
        s=self.submission()
        s["authorization"]=sign_approval(secrets.token_bytes(32),s["authorization"]["claims"])
        with self.assertRaises(GovernanceError):
            self.g.evaluate(s)
    def test_changed_prediction(self):
        s=self.submission()
        s["predictions"][0]=1
        with self.assertRaises(GovernanceError):
            self.g.evaluate(s)
    def test_changed_candidate(self):
        s=self.submission()
        s["candidate"]="b"*64
        with self.assertRaises(GovernanceError):
            self.g.evaluate(s)
    def test_changed_protocol(self):
        with self.assertRaises(GovernanceError):
            self.g.evaluate(self.submission(protocol="b"*64))
    def test_unregistered_trial(self):
        with self.assertRaises(GovernanceError):
            self.g.evaluate(self.submission("unknown"))
    def test_expired(self):
        with self.assertRaises(GovernanceError):
            self.g.evaluate(self.submission(expires=int(time.time())-1))
    def test_replay(self):
        s=self.submission()
        self.g.evaluate(s)
        with self.assertRaises(GovernanceError):
            self.reopen().evaluate(s)
    def test_budget_persists(self):
        self.g.evaluate(self.submission())
        with self.assertRaises(GovernanceError):
            self.reopen().evaluate(self.submission("b"))
    def test_parallel_budget(self):
        def attempt(trial):
            try:
                self.g.evaluate(self.submission(trial))
                return True
            except GovernanceError:
                return False
        with ThreadPoolExecutor(2) as p:
            self.assertEqual(sum(p.map(attempt, ["a","b"])),1)
    def test_invalid_vector(self):
        for v in ([0,1],[0,1,True,1],[0,1,2,1],[]):
            with self.assertRaises(GovernanceError):
                self.g.evaluate(self.submission(preds=v))
        self.assertEqual(self.g.report()["used"],0)
    def test_changed_metric(self):
        self.plan["metric"]="other"
        with self.assertRaises(GovernanceError):
            self.reopen()
    def test_changed_budget(self):
        self.plan["budget"]=2
        with self.assertRaises(GovernanceError):
            self.reopen()
    def test_changed_holdout(self):
        self.labels[0]=1
        with self.assertRaises(GovernanceError):
            self.reopen()
    def test_changed_signing_key(self):
        self.key=secrets.token_bytes(32)
        with self.assertRaises(GovernanceError):
            self.reopen()
    def test_tampered_receipt(self):
        self.g.evaluate(self.submission())
        with sqlite3.connect(str(self.path)) as db:
            db.execute("UPDATE receipts SET body='{}'")
        with self.assertRaises(GovernanceError):
            self.g.report()
    def test_deleted_tail(self):
        r=self.g.evaluate(self.submission())
        with sqlite3.connect(str(self.path)) as db:
            db.execute("DELETE FROM receipts")
        with self.assertRaises(GovernanceError):
            self.g.report(r["hash"])
    def test_rollback_if_insert_fails(self):
        with sqlite3.connect(str(self.path)) as db:
            db.execute("CREATE TRIGGER fail_insert BEFORE INSERT ON receipts BEGIN SELECT RAISE(ABORT, 'forced'); END;")
        with self.assertRaises(sqlite3.IntegrityError):
            self.g.evaluate(self.submission())
        self.assertEqual(self.g.report()["used"],0)
    def test_http_boundary(self):
        try:
            server=make_server(self.g)
        except PermissionError as exc:
            if (os.getenv("EVALESCROW_REQUIRE_HTTP") == "1" or os.getenv("RESEARCHGOV_REQUIRE_HTTP") == "1"):
                self.fail("HTTP boundary required in CI: "+str(exc))
            self.skipTest("Host sandbox blocks binding loopback: "+str(exc))
        self.addCleanup(server.server_close)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        url="http://127.0.0.1:"+str(server.server_port)
        def post(payload):
            return request.urlopen(request.Request(url+"/evaluate",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"}),timeout=5)
        s=self.submission()
        with post(s) as res:
            self.assertEqual(json.load(res)["body"]["score"],.75)
        with self.assertRaises(error.HTTPError) as denied:
            post(s)
        self.assertEqual(denied.exception.code,400)
        self.assertEqual(json.load(denied.exception),{"error":"submission refused"})
        for endpoint in ("/labels","/report","/"):
            with self.assertRaises(error.HTTPError) as denied:
                request.urlopen(url+endpoint,timeout=5)
            self.assertEqual(denied.exception.code,404)

if __name__=="__main__":
    unittest.main()

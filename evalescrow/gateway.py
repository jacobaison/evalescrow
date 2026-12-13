"""Trusted evaluation gateway. Deploy behind an independently controlled boundary."""
import hashlib
import hmac
import json
import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from .core import GovernanceError, canonical, digest, GENESIS

# Keep original protocol-v1 domain tags stable across the project rename.
MAX_ITEMS = 100_000
ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")

def _require(condition, message="Request refused"):
    if not condition:
        raise GovernanceError(message)

def _valid_id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None

def _valid_hex(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None

def _binary(values):
    return isinstance(values, list) and 1 <= len(values) <= MAX_ITEMS and all(type(v) is int and v in (0, 1) for v in values)

def _secret(key):
    _require(isinstance(key, bytes) and len(key) >= 32, "Approval key requires at least 32 bytes")
    return key

def _plan(plan):
    _require(isinstance(plan, dict) and set(plan) == {"study", "metric", "trials", "budget", "holdout_commitment"}, "Invalid protocol")
    _require(_valid_id(plan["study"]) and plan["metric"] == "binary_accuracy", "Unsupported protocol")
    trials = plan["trials"]
    _require(isinstance(trials, list) and 1 <= len(trials) <= 1000 and all(_valid_id(x) for x in trials) and len(set(trials)) == len(trials), "Invalid trial identifiers")
    _require(type(plan["budget"]) is int and 1 <= plan["budget"] <= len(trials), "Invalid budget")
    _require(_valid_hex(plan["holdout_commitment"]), "Invalid holdout commitment")
    return json.loads(canonical(plan))

def holdout_commitment(labels, salt):
    """Salt remains private; a bare hash of short binary labels is guessable."""
    _require(_binary(labels) and isinstance(salt, bytes) and len(salt) >= 32, "Invalid holdout")
    return hashlib.sha256(b"researchgov-holdout-v1\0" + salt + canonical(labels)).hexdigest()

def _claims(claims):
    _require(isinstance(claims, dict) and set(claims) == {"protocol", "trial", "candidate", "predictions", "nonce", "expires"}, "Invalid authorization")
    _require(all(_valid_hex(claims[k]) for k in ("protocol", "candidate", "predictions", "nonce")) and _valid_id(claims["trial"]) and type(claims["expires"]) is int, "Invalid authorization")
    return json.loads(canonical(claims))

def sign_approval(key, claims):
    """Run only in the reviewer trust domain, never in agent-controlled code."""
    claims = _claims(claims)
    mac = hmac.new(_secret(key), b"researchgov-approval-v1\0" + canonical(claims), hashlib.sha256).hexdigest()
    return {"claims": claims, "signature": mac}

class Gateway:
    """Trusted evaluator, with a SQLite transaction covering scoring and receipt commit.

    No arbitrary code is executed. Agents submit binary predictions only.
    The database, label vector, salt and signing key must be independently protected.
    """
    def __init__(self, path, plan, labels, salt, key):
        self.path = Path(path)
        self.plan = _plan(plan)
        self.protocol = digest(self.plan)
        self.labels = tuple(labels) if _binary(labels) else ()
        _require(self.labels and hmac.compare_digest(holdout_commitment(list(self.labels), salt), self.plan["holdout_commitment"]), "Holdout commitment mismatch")
        self.key = _secret(key)
        self.key_commitment = hmac.new(self.key, b"researchgov-key-v1", hashlib.sha256).hexdigest()
        with self._txn() as db:
            db.execute("CREATE TABLE IF NOT EXISTS configuration (id INTEGER PRIMARY KEY CHECK(id=1), protocol TEXT NOT NULL, key_commitment TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS receipts (seq INTEGER PRIMARY KEY, trial TEXT UNIQUE NOT NULL, nonce TEXT UNIQUE NOT NULL, body TEXT NOT NULL, hash TEXT UNIQUE NOT NULL)")
            db.execute("INSERT OR IGNORE INTO configuration VALUES (1, ?, ?)", (self.protocol, self.key_commitment))
            row = db.execute("SELECT protocol, key_commitment FROM configuration WHERE id=1").fetchone()
            _require(row == (self.protocol, self.key_commitment), "Gateway configuration mismatch")

    @contextmanager
    def _txn(self):
        db = sqlite3.connect(str(self.path), timeout=10, isolation_level=None)
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _read(self, db):
        previous = GENESIS
        receipts = []
        for expected, (seq, trial, nonce, body, sha) in enumerate(db.execute("SELECT seq, trial, nonce, body, hash FROM receipts ORDER BY seq"), 1):
            try:
                r = json.loads(body)
                _require(seq == expected and r["seq"] == seq and r["previous"] == previous and r["trial"] == trial and r["nonce"] == nonce and r["protocol"] == self.protocol and digest(r) == sha, "Receipt chain mismatch")
            except (ValueError, TypeError, KeyError) as exc:
                raise GovernanceError("Malformed receipt") from exc
            receipts.append({"body": r, "hash": sha})
            previous = sha
        _require(len(receipts) <= self.plan["budget"] and all(item["body"]["trial"] in self.plan["trials"] for item in receipts), "Receipt policy mismatch")
        return receipts, previous

    def evaluate(self, request):
        """Return one aggregate score, only after a durable transaction commits.

        Failed validation consumes nothing. No score is returned on pre-commit failure.
        A committed attempt cannot be repeated even if its response is lost.
        """
        _require(isinstance(request, dict) and set(request) == {"authorization", "candidate", "predictions"}, "Invalid submission")
        auth = request["authorization"]
        _require(isinstance(auth, dict) and set(auth) == {"claims", "signature"} and _valid_hex(auth["signature"]), "Invalid authorization")
        claims = _claims(auth["claims"])
        expected = sign_approval(self.key, claims)["signature"]
        _require(hmac.compare_digest(expected, auth["signature"]), "Invalid authorization")
        preds = request["predictions"]
        _require(_binary(preds) and len(preds) == len(self.labels), "Invalid prediction vector")
        _require(_valid_hex(request["candidate"]) and claims["candidate"] == request["candidate"] and claims["predictions"] == digest(preds), "Submission does not match approval")
        _require(claims["protocol"] == self.protocol and claims["trial"] in self.plan["trials"], "Unregistered submission")
        with self._txn() as db:
            receipts, previous = self._read(db)
            _require(int(time.time()) < claims["expires"], "Authorization expired")
            _require(not any(r["body"]["nonce"] == claims["nonce"] or r["body"]["trial"] == claims["trial"] for r in receipts), "Authorization already consumed")
            _require(len(receipts) < self.plan["budget"], "Confirmatory budget exhausted")
            score = sum(a == b for a,b in zip(preds, self.labels)) / len(self.labels)
            body = {"seq": len(receipts)+1, "previous": previous, "protocol": self.protocol,
                    "trial": claims["trial"], "nonce": claims["nonce"], "candidate": claims["candidate"],
                    "predictions": claims["predictions"], "metric": self.plan["metric"], "score": score,
                    "authorization_digest": digest(auth), "committed_at": int(time.time())}
            sha = digest(body)
            db.execute("INSERT INTO receipts VALUES (?, ?, ?, ?, ?)", (body["seq"], body["trial"], body["nonce"], canonical(body).decode(), sha))
        return {"body": body, "hash": sha}

    def report(self, expected_head=None):
        """Trusted operator only; no public history endpoint."""
        with self._txn() as db:
            receipts, head = self._read(db)
            _require(expected_head is None or hmac.compare_digest(head, expected_head), "External head mismatch")
            return {"protocol": self.protocol, "used": len(receipts), "budget": self.plan["budget"], "head": head, "receipts": receipts}

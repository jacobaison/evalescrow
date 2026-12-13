"""A cooperative protocol, not an adversarial security boundary."""
import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

GENESIS = "0" * 64

class GovernanceError(RuntimeError):
    pass

def canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise GovernanceError("Evidence must be finite, JSON-serializable data") from exc

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def fingerprint(path):
    """SHA-256 of exact bytes; no contents are stored."""
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def _hex(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)

def _label(value):
    return isinstance(value, str) and bool(value.strip())

def _validate_plan(plan):
    if not isinstance(plan, dict) or set(plan) != {"hypothesis", "metric", "decision_rule", "trials", "budget", "inputs"}:
        raise GovernanceError("Plan requires hypothesis, metric, decision_rule, trials, budget, inputs")
    for key in ("hypothesis", "metric", "decision_rule"):
        if not _label(plan[key]):
            raise GovernanceError("Empty protocol field: " + key)
    trials, budget, inputs = plan["trials"], plan["budget"], plan["inputs"]
    if not isinstance(trials, list) or not trials or not all(_label(t) for t in trials) or len(set(trials)) != len(trials):
        raise GovernanceError("Trials must be unique nonempty identifiers")
    if type(budget) is not int or not 1 <= budget <= len(trials):
        raise GovernanceError("Budget must be an integer from 1 to the registered trial count")
    if not isinstance(inputs, dict) or not inputs or not all(_label(k) and _hex(v) for k, v in inputs.items()):
        raise GovernanceError("Inputs must map labels to SHA-256 fingerprints")

def _replay(events):
    state = {"plan": None, "approved": False, "trials": {}, "closed": False}
    for event in events:
        kind, data = event["kind"], event["data"]
        if state["closed"]:
            raise GovernanceError("Experiment is closed")
        if kind == "freeze":
            if state["plan"] is not None:
                raise GovernanceError("Protocol already frozen")
            _validate_plan(data["plan"])
            if digest(data["plan"]) != data["plan_hash"]:
                raise GovernanceError("Protocol digest mismatch")
            state["plan"] = data["plan"]
            state["plan_hash"] = data["plan_hash"]
        elif state["plan"] is None:
            raise GovernanceError("Freeze a protocol first")
        elif kind == "approve":
            if state["approved"] or data["plan_hash"] != state["plan_hash"] or not _label(data["reviewer"]):
                raise GovernanceError("Approval must identify a reviewer and match the frozen protocol")
            state["approved"] = True
        elif kind == "start":
            trial = data["trial"]
            if not state["approved"]:
                raise GovernanceError("Protocol approval required")
            if trial not in state["plan"]["trials"] or trial in state["trials"]:
                raise GovernanceError("Trial unregistered or already attempted")
            if len(state["trials"]) >= state["plan"]["budget"]:
                raise GovernanceError("Trial budget exhausted")
            if data["inputs"] != state["plan"]["inputs"]:
                raise GovernanceError("Input digests do not match the protocol")
            state["trials"][trial] = {"status": "running"}
        elif kind == "finish":
            trial = data["trial"]
            if state["trials"].get(trial, {}).get("status") != "running":
                raise GovernanceError("Trial must be running")
            if data["status"] not in ("completed", "failed", "aborted"):
                raise GovernanceError("Invalid terminal trial status")
            if not isinstance(data["evidence"], dict) or not data["evidence"]:
                raise GovernanceError("Terminal evidence or failure explanation required")
            state["trials"][trial] = {"status": data["status"], "evidence": data["evidence"]}
        elif kind == "close":
            if not state["approved"] or any(t["status"] == "running" for t in state["trials"].values()):
                raise GovernanceError("Approval required and running trials must be resolved")
            if not _label(data["summary"]):
                raise GovernanceError("Closing summary required")
            state["closed"] = True
            state["summary"] = data["summary"]
        else:
            raise GovernanceError("Unknown event type")
    return state

class Journal:
    """One SQLite journal per experiment; writes serialize transactionally."""
    def __init__(self, path):
        self.path = Path(path)
        with self._transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY, body TEXT NOT NULL,
                hash TEXT NOT NULL UNIQUE)""")

    @contextmanager
    def _transaction(self):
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

    @staticmethod
    def _read(db):
        events, previous = [], GENESIS
        for expected, (seq, body, sha) in enumerate(db.execute("SELECT seq, body, hash FROM events ORDER BY seq"), 1):
            try:
                event = json.loads(body)
                if seq != expected or event["seq"] != seq or event["previous"] != previous or digest(event) != sha:
                    raise GovernanceError("Journal chain mismatch at event " + str(seq))
            except (ValueError, KeyError, TypeError) as exc:
                raise GovernanceError("Malformed journal event") from exc
            events.append(event)
            previous = sha
        return events, previous

    def _append(self, kind, data):
        with self._transaction() as db:
            events, previous = self._read(db)
            event = {"seq": len(events) + 1, "previous": previous,
                     "time": datetime.now(timezone.utc).isoformat(), "kind": kind, "data": data}
            encoded = canonical(event)
            _replay(events + [json.loads(encoded)])
            sha = digest(event)
            db.execute("INSERT INTO events VALUES (?, ?, ?)", (event["seq"], encoded.decode(), sha))
            return sha

    def freeze(self, plan):
        _validate_plan(plan)
        plan_hash = digest(plan)
        self._append("freeze", {"plan": plan, "plan_hash": plan_hash})
        return plan_hash

    def approve(self, reviewer, plan_hash):
        """Records a claimed reviewer identity; does not authenticate it."""
        return self._append("approve", {"reviewer": reviewer, "plan_hash": plan_hash})

    def start(self, trial, files):
        """Rehashes provided files immediately before recording a trial start."""
        inputs = {label: fingerprint(path) for label, path in files.items()}
        return self._append("start", {"trial": trial, "inputs": inputs})

    def finish(self, trial, status, evidence):
        return self._append("finish", {"trial": trial, "status": status, "evidence": evidence})

    def close(self, summary):
        return self._append("close", {"summary": summary})

    def report(self, expected_head=None):
        """Verify chain and state; optionally compare a separately retained head."""
        with self._transaction() as db:
            events, head = self._read(db)
            if expected_head is not None and head != expected_head:
                raise GovernanceError("External journal head mismatch")
            state = _replay(events)
            return {"head": head, "events": len(events), "state": state}

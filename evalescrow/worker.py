"""Trusted evaluator process: one bounded JSON request from stdin.

The operator, not the agent, selects the private config and starts this process.
This adapter is not an OS sandbox; restrict the config and ledger to the evaluator.
"""
import json
import sys
from pathlib import Path
from .core import canonical
from .gateway import Gateway
from .transport import MAX_BODY

def main():
    if len(sys.argv) != 2:
        print("Usage: python -m evalescrow.worker TRUSTED_CONFIG", file=sys.stderr)
        return 2
    try:
        config = json.loads(Path(sys.argv[1]).read_text())
        gateway = Gateway(config["ledger"],config["protocol"],config["labels"],
                          bytes.fromhex(config["salt"]),bytes.fromhex(config["key"]))
        raw = sys.stdin.buffer.read(MAX_BODY + 1)
        if len(raw) > MAX_BODY:
            raise ValueError("Request too large")
        receipt = gateway.evaluate(json.loads(raw))
        sys.stdout.buffer.write(canonical(receipt)+b"\n")
        return 0
    except Exception:
        # A deliberately uniform response: no private paths, labels, keys or
        # tracebacks. Trusted deployment should provide separate operator logs.
        sys.stdout.write('{"error":"submission refused"}\n')
        return 1

if __name__ == "__main__":
    sys.exit(main())

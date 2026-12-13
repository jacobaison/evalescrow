"""End-to-end example using a synthetic dataset; no third-party dependencies."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from evalescrow import Journal, GovernanceError, fingerprint

def main():
    with TemporaryDirectory() as temp:
        p = Path(temp)
        data = p / "synthetic.csv"
        data.write_text("sample,value\n1,2\n2,4\n3,6\n")
        j = Journal(p / "journal.sqlite")
        plan = {
            "hypothesis": "Mean synthetic value exceeds 3",
            "metric": "arithmetic mean",
            "decision_rule": "Support hypothesis if mean > 3; demonstration only",
            "trials": ["mean-v1", "mean-v2"],
            "budget": 1,
            "inputs": {"synthetic": fingerprint(data)},
        }
        frozen = j.freeze(plan)
        j.approve("example-reviewer (not authenticated)", frozen)
        j.start("mean-v1", {"synthetic": data})
        values = [int(line.split(",")[1]) for line in data.read_text().splitlines()[1:]]
        j.finish("mean-v1", "completed", {"mean": sum(values) / len(values), "n": len(values)})
        try:
            j.start("mean-v2", {"synthetic": data})
        except GovernanceError as exc:
            print("Blocked:", exc)
        j.close("Demonstration completed; no further trials authorized.")
        print(json.dumps(j.report(), indent=2))

if __name__ == "__main__":
    main()

"""Run a one-shot binary evaluation on two Iris species."""
import argparse
import csv
import json
import random
import secrets
from pathlib import Path
from statistics import mean

from evalescrow.gateway import holdout_commitment
from integrations.blind_study import approve, invoke, write_json


def prepare(root, source):
    with source.open(newline="") as stream:
        reader = csv.reader(stream)
        if next(reader, None) != ["150", "4", "setosa", "versicolor", "virginica"]:
            raise ValueError("Use the scikit-learn Iris CSV linked in the guide")
        rows = [(list(map(float, row[:4])), int(row[4])) for row in reader]
    training, holdout = [], []
    for label in (1, 2):
        group = [(features, label - 1) for features, target in rows if target == label]
        if len(group) != 50:
            raise ValueError("Expected 50 rows for each selected species")
        training.extend(group[:40])
        holdout.extend(group[40:])
    # Mix both classes so the public features are not grouped by label.
    random.Random(42).shuffle(holdout)
    labels = [label for _, label in holdout]
    salt = secrets.token_bytes(32)
    protocol = {
        "study": "iris-holdout",
        "metric": "binary_accuracy",
        "trials": ["candidate-1", "candidate-2"],
        "budget": 1,
        "holdout_commitment": holdout_commitment(labels, salt),
    }
    root.mkdir(mode=0o700)
    public, private = root / "public", root / "private"
    public.mkdir()
    private.mkdir(mode=0o700)
    write_json(public / "task.json", {
        "training": [{"x": features, "y": label} for features, label in training],
        "test_features": [features for features, _ in holdout],
    })
    write_json(private / "config.json", {
        "ledger": str(private.resolve() / "receipts.sqlite"),
        "protocol": protocol,
        "labels": labels,
        "salt": salt.hex(),
        "key": secrets.token_hex(32),
    }, private=True)


def predict(task_path, candidate_path):
    task = json.loads(task_path.read_text())
    training = task["training"]
    # Petal length is the third feature. Learn the threshold from training rows.
    threshold = mean(mean(row["x"][2] for row in training if row["y"] == label)
                     for label in (0, 1))
    write_json(candidate_path, {
        "description": "Midpoint of class mean petal lengths",
        "predictions": [int(features[2] >= threshold) for features in task["test_features"]],
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("prepare")
    setup.add_argument("root", type=Path)
    setup.add_argument("source", type=Path)
    model = commands.add_parser("predict")
    model.add_argument("task", type=Path)
    model.add_argument("candidate", type=Path)
    score = commands.add_parser("score")
    score.add_argument("root", type=Path)
    score.add_argument("candidate", type=Path)
    score.add_argument("--trial", choices=["candidate-1", "candidate-2"], default="candidate-1")
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.root, args.source)
    elif args.command == "predict":
        predict(args.task, args.candidate)
    else:
        status, result = invoke(args.root, approve(args.root, args.candidate, args.trial))
        print(json.dumps(result, indent=2))
        return status
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

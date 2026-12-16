# Run a one-shot holdout on Iris

This example trains a simple classifier on 80 Iris measurements and submits 20
predictions for one approved evaluation. Python 3.9+ is sufficient.

Use the Iris CSV distributed by scikit-learn. The example uses versicolor
(label 0) and virginica (label 1), with 40 training and 10 holdout rows per class.
The source is R. A. Fisher's [Iris dataset](https://doi.org/10.24432/C56C76),
available through UCI under CC BY 4.0.

From the repository root, download the CSV and prepare a fresh study directory:

```sh
run_dir=$(mktemp -d)
curl -fsSL https://raw.githubusercontent.com/scikit-learn/scikit-learn/1.6.1/sklearn/datasets/data/iris.csv -o "$run_dir/iris.csv"
python3 -m examples.iris_holdout prepare "$run_dir/study" "$run_dir/iris.csv"
```

The researcher uses `public/task.json` to generate predictions. It contains
labeled training rows and unlabeled holdout features. The baseline learns a
petal-length threshold from the training rows.

```sh
python3 -m examples.iris_holdout predict "$run_dir/study/public/task.json" "$run_dir/study/public/candidate.json"
```

The trusted operator reviews the candidate file, then approves and scores it:

```sh
python3 -m examples.iris_holdout score "$run_dir/study" "$run_dir/study/public/candidate.json"
```

Expect `body.score` of `1.0` for this baseline, plus a receipt containing the
trial ID, prediction digest, and receipt hash. The SQLite ledger is in the
private directory. An approved second trial under the same protocol is refused
because the first receipt consumed the one-submission budget:

```sh
python3 -m examples.iris_holdout score "$run_dir/study" "$run_dir/study/public/candidate.json" --trial candidate-2
```

To try your own model on Iris, replace the baseline prediction step with an
export of your own candidate JSON. Provide a string `description` and a
`predictions` array with one integer (0 or 1) per `test_features` row in the
same order. Submit your model as the first candidate in a fresh study. For your
own dataset, the [gateway demo](../examples/gateway_demo.py) shows how to build
the protocol from your evaluator's ordered binary labels.

Iris labels are publicly available and the local commands run under one OS
user. Use this walkthrough to learn the file handoff and budget behavior. For a
genuine blind evaluation, keep the original labels, approval key, and ledger
under separate trusted access, and share only the public inputs with the
researcher. See the [pilot report](agent-pilot.md) for the deployment boundary.

If you try your own predictions, [tell us where the handoff got stuck](https://github.com/jacobaison/evalescrow/issues/new).

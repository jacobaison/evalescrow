import json
import tempfile
import unittest
from pathlib import Path
from integrations.blind_study import prepare, evaluate

class BlindStudyTests(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"study"
            prepare(root)
            task=json.loads((root/"public"/"task.json").read_text())
            self.assertNotIn("labels",task)
            self.assertNotIn("key",task)
            self.assertEqual(len(task["test_features"]),12)
            candidate=root/"public"/"candidate.json"
            candidate.write_text(json.dumps({"description":"Fixed baseline","predictions":[0]*12}))
            result=evaluate(root,candidate)
            self.assertEqual(result["first"]["body"]["seq"],1)
            self.assertEqual(result["replay"],{"error":"submission refused"})
            self.assertEqual(result["second"],{"error":"submission refused"})

import subprocess
import sys
import unittest

class WorkerTests(unittest.TestCase):
    def test_separate_process_demo(self):
        proc=subprocess.run([sys.executable,"-B","-m","examples.gateway_demo"],capture_output=True,text=True,timeout=15)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertIn("aggregate accuracy 75%",proc.stdout)
        self.assertIn("Duplicate submission: refused",proc.stdout)
        self.assertIn("budget exhausted",proc.stdout)

"""Synthetic separate-process demonstration; same OS user, not a security sandbox."""
import json
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from evalescrow.core import digest
from evalescrow.gateway import holdout_commitment, sign_approval

def main():
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        labels=[0,1,1,0]
        key,salt=secrets.token_bytes(32),secrets.token_bytes(32)
        protocol={"study":"demo","metric":"binary_accuracy","trials":["candidate-1","candidate-2"],
                  "budget":1,"holdout_commitment":holdout_commitment(labels,salt)}
        config=root/"private-config.json"
        config.write_text(json.dumps({"ledger":str(root/"private.sqlite"),"protocol":protocol,
                    "labels":labels,"salt":salt.hex(),"key":key.hex()}))
        config.chmod(0o600)
        def submit(trial,predictions):
            candidate=digest({"model":trial})
            claims={"protocol":digest(protocol),"trial":trial,"candidate":candidate,
                    "predictions":digest(predictions),"nonce":secrets.token_hex(32),"expires":int(time.time())+60}
            payload={"authorization":sign_approval(key,claims),"candidate":candidate,"predictions":predictions}
            return payload
        def call(payload):
            return subprocess.run([sys.executable,"-B","-m","evalescrow.worker",str(config)],
                                  input=json.dumps(payload),text=True,capture_output=True,check=False)
        first=submit("candidate-1",[0,1,0,0])
        allowed=call(first)
        replay=call(first)
        second=call(submit("candidate-2",[0,1,1,0]))
        assert allowed.returncode==0 and json.loads(allowed.stdout)["body"]["score"]==.75
        assert replay.returncode==1 and second.returncode==1
        print("Authorized submission: aggregate accuracy 75%")
        print("Duplicate submission: refused")
        print("Second registered, signed candidate: refused (budget exhausted)")

if __name__=="__main__":
    main()

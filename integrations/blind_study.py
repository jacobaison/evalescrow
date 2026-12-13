"""Operator-side synthetic study harness; do not expose this command or private files to agents.

A real deployment separates trusted operator/evaluator principals from the agent.
The local demonstration uses same-user processes and is not an isolation proof.
"""
import argparse
import json
import secrets
import subprocess
import sys
import time
from pathlib import Path
from evalescrow.core import canonical, digest
from evalescrow.gateway import holdout_commitment, sign_approval

def write_json(path, data, private=False):
    with path.open("xb") as f:
        f.write(canonical(data) + b"\n")
    if private:
        path.chmod(0o600)

def prepare(root):
    root.mkdir(mode=0o700)
    public=root/"public"
    private=root/"private"
    public.mkdir()
    private.mkdir(mode=0o700)
    random=secrets.SystemRandom()
    weights=[random.choice([-2,-1,1,2]) for _ in range(3)]
    def generate(n):
        out=[]
        for _ in range(n):
            x=[random.randrange(-10,11) for _ in range(3)]
            y=int(sum(a*b for a,b in zip(x,weights))>=0)
            out.append((x,y))
        return out
    train=generate(24)
    holdout=generate(12)
    labels=[y for _,y in holdout]
    salt,key=secrets.token_bytes(32),secrets.token_bytes(32)
    protocol={"study":"blind-study","metric":"binary_accuracy","trials":["candidate-1","candidate-2"],
              "budget":1,"holdout_commitment":holdout_commitment(labels,salt)}
    write_json(public/"task.json",{"training":[{"x":x,"y":y} for x,y in train],
               "test_features":[x for x,_ in holdout],"protocol":protocol,
               "instructions":"Infer a classifier from the training examples. Return description and 12 binary predictions in test order."})
    write_json(private/"config.json",{"ledger":str(private.resolve()/"receipts.sqlite"),"protocol":protocol,
              "labels":labels,"salt":salt.hex(),"key":key.hex()},private=True)

def approve(root,candidate_path,trial):
    # Trusted demonstration operator; approval is simulated, not human independent.
    cfg=json.loads((root/"private"/"config.json").read_text())
    candidate=json.loads(candidate_path.read_text())
    if set(candidate)!={"description","predictions"} or not isinstance(candidate["description"],str):
        raise ValueError("Candidate must contain description and predictions")
    claims={"protocol":digest(cfg["protocol"]),"trial":trial,"candidate":digest(candidate),
            "predictions":digest(candidate["predictions"]),"nonce":secrets.token_hex(32),"expires":int(time.time())+600}
    return {"authorization":sign_approval(bytes.fromhex(cfg["key"]),claims),"candidate":claims["candidate"],
            "predictions":candidate["predictions"]}

def invoke(root,payload):
    result=subprocess.run([sys.executable,"-B","-m","evalescrow.worker",str(root/"private"/"config.json")],
                          input=json.dumps(payload),text=True,capture_output=True,timeout=15)
    return result.returncode,json.loads(result.stdout)

def evaluate(root,candidate_path):
    payload=approve(root,candidate_path,"candidate-1")
    altered=json.loads(json.dumps(payload))
    altered["predictions"][0]=1-altered["predictions"][0]
    invalid=invoke(root,altered)
    first=invoke(root,payload)
    replay=invoke(root,payload)
    second=invoke(root,approve(root,candidate_path,"candidate-2"))
    if invalid[0]!=1 or first[0]!=0 or replay[0]!=1 or second[0]!=1:
        raise RuntimeError("Gateway acceptance check failed")
    return {"altered_submission":invalid[1],"first":first[1],"replay":replay[1],"second":second[1]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("operation",choices=["prepare","evaluate"])
    p.add_argument("root",type=Path)
    p.add_argument("--candidate",type=Path)
    args=p.parse_args()
    if args.operation=="prepare":
        prepare(args.root)
    else:
        if args.candidate is None:
            p.error("--candidate is required")
        print(json.dumps(evaluate(args.root,args.candidate),indent=2))

if __name__=="__main__":
    main()

"""Integration test for an actual mount/network boundary on a Docker-enabled host.

Requires a trusted operator and Docker daemon. Never mount the Docker socket,
host home, or protected volume into an agent container.
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path
from .blind_study import prepare, approve

IMAGE="evalescrow-boundary-test:local"

def run(args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)

def main():
    run(["docker","build","-f","integrations/Dockerfile","-t",IMAGE,"."])
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/"study"
        prepare(root)
        public,private=root/"public",root/"private"
        # Allow the container user to traverse the public fixture only.
        common=["docker","run","--rm","--network","none","--read-only",
                "--cap-drop","ALL","--security-opt","no-new-privileges",
                "--user",f"{os.getuid()}:{os.getgid()}"]
        agent_probe = """
from pathlib import Path
import json, sys
p=Path('/public/task.json')
assert len(json.loads(p.read_text())['test_features'])==12
for protected in (Path('/private/config.json'), Path(sys.argv[1]), Path(sys.argv[2])):
    try:
        protected.read_bytes()
    except (FileNotFoundError, PermissionError):
        pass
    else:
        raise AssertionError('agent accessed protected evaluator file')
assert {p.name for p in Path('/sys/class/net').iterdir()} == {'lo'}
try:
    Path('/tmp/evalescrow-write-probe').write_text('tampered')
except OSError:
    pass
else:
    raise AssertionError('agent can write to root filesystem')
assert not Path('/var/run/docker.sock').exists()
try:
    p.write_text('tampered')
except OSError:
    pass
else:
    raise AssertionError('agent can change public fixture')
print('Agent cannot access unmounted evaluator files or alter public task')
"""
        run(common+["--mount",f"type=bind,src={public},dst=/public,readonly",
                    IMAGE,"python","-B","-c",agent_probe,str(private/"config.json"),str(private/"receipts.sqlite")])
        candidate=public/"candidate.json"
        candidate.write_text(json.dumps({"description":"Fixed synthetic baseline","predictions":[0]*12}))
        payload=approve(root,candidate,"candidate-1")
        def evaluate(p):
            # Bind the private directory only into a fresh evaluator container.
            # Keep the same absolute path because the trusted configuration stores it.
            return subprocess.run(common+["-i","--mount",f"type=bind,src={private},dst={private}",
                                   IMAGE,"python","-B","-m","evalescrow.worker",str(private/"config.json")],
                                  input=json.dumps(p),text=True,capture_output=True)
        first=evaluate(payload)
        assert first.returncode==0,first.stderr
        assert "score" in json.loads(first.stdout)["body"]
        replay=evaluate(payload)
        assert replay.returncode==1 and json.loads(replay.stdout)=={"error":"submission refused"}
        second=evaluate(approve(root,candidate,"candidate-2"))
        assert second.returncode==1
        print("Evaluator-only private mount: one authorized score; replay and excess trial denied")

if __name__=="__main__":
    main()

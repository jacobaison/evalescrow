"""Inspect distributions and verify installed package outside the checkout."""
import email
import json
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

def check_paths(paths):
    for name in paths:
        parts=Path(name).parts
        assert not any(p in {".git", ".blind-study", "private", "data", "__pycache__"}
                       or p.startswith(".env") or p.endswith((".key", ".pem", ".pyc"))
                       or ".sqlite" in p or p == "private-config.json" for p in parts), name

def main():
    root=Path(sys.argv[1] if len(sys.argv)>1 else "dist").resolve()
    wheels=list(root.glob("*.whl"))
    sources=list(root.glob("*.tar.gz"))
    assert len(wheels)==len(sources)==1, "Expected exactly one wheel and source archive"
    with zipfile.ZipFile(wheels[0]) as z:
        check_paths(z.namelist())
        names=z.namelist()
        for name in ["evalescrow/core.py","evalescrow/gateway.py","evalescrow/transport.py","evalescrow/worker.py"]:
            assert name in names, name
        metadata=email.message_from_bytes(z.read(next(n for n in names if n.endswith(".dist-info/METADATA"))))
        assert metadata["Name"]=="evalescrow" and metadata["Version"]=="0.3.0"
        assert not metadata.get_all("Requires-Dist"), "Unexpected runtime dependencies"
    with tarfile.open(sources[0],"r:gz") as src:
        check_paths(src.getnames())
        assert any(n.endswith("/pyproject.toml") for n in src.getnames())
    with tempfile.TemporaryDirectory() as temp:
        venv=Path(temp)/"venv"
        subprocess.run([sys.executable,"-m","venv",str(venv)],check=True)
        python=venv/"bin"/"python"
        subprocess.run([str(python),"-m","pip","install","--no-deps","--no-index",str(wheels[0])],check=True,cwd=temp)
        subprocess.run([str(python),"-m","pip","check"],check=True,cwd=temp)
        code="""
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from evalescrow import Journal, fingerprint, __version__
from evalescrow.gateway import Gateway
assert version('evalescrow') == __version__ == '0.3.0'
with TemporaryDirectory() as d:
    p=Path(d)
    f=p/'data.txt'
    f.write_text('synthetic')
    j=Journal(p/'test.sqlite')
    plan={'hypothesis':'demo','metric':'accuracy','decision_rule':'fixed','trials':['trial'],'budget':1,'inputs':{'data':fingerprint(f)}}
    sha=j.freeze(plan)
    j.approve('test reviewer',sha)
    j.start('trial',{'data':f})
    j.finish('trial','completed',{'score':1})
    j.report(j.close('done'))
print('Installed wheel: version, imports and journal lifecycle verified')
"""
        subprocess.run([str(python),"-c",code],check=True,cwd=temp)
    print(json.dumps({"wheel":wheels[0].name,"sdist":sources[0].name,"metadata":"verified","installed_smoke":"passed"}))

if __name__=="__main__":
    main()

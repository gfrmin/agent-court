import json, os, subprocess, sys
JACK="/home/user/renavondata/jack"; JF="/home/user/agent-court/bets/08-cannot-forge/checker/jackfast"
vd=json.load(open(os.path.join(JACK,"spec/vectors/verdicts.json")))["verdicts"]
logs=os.path.join(JACK,"spec/vectors/logs")
def run(cmd,p):
    r=subprocess.run(cmd+[p],capture_output=True)
    try: o=json.loads(r.stdout.decode()); o.pop("detail",None)
    except: o={"RAW":r.stdout.decode()[:50],"rc":r.returncode}
    return o
nE=nP=nG=bad=0
for name in sorted(vd):
    p=os.path.join(logs,name)
    if not os.path.exists(p): continue
    exp=dict(vd[name]); exp.pop("detail",None)
    go=run([JF],p); py=run([sys.executable,"-m","kernel.check"],p)
    okG = go==exp; okP = py==exp; okGP = go==py
    nE+=1; nG+=okG; nP+=okP
    if not(okG and okP and okGP):
        bad+=1
        print(f"MISMATCH {name}\n  expected={exp}\n  python  ={py}\n  go      ={go}")
print(f"\nvectors: {nE} compared | go==expected: {nG} | python==expected: {nP} | mismatches: {bad}")
sys.exit(1 if bad else 0)

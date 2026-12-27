import json, os, subprocess, sys, tempfile, copy
JACK="/home/user/renavondata/jack"; JF="/home/user/agent-court/bets/08-cannot-forge/checker/jackfast"
raw=open(os.path.join(JACK,"log.jsonl"),"rb").read(); lines=raw.split(b"\n")
if lines and lines[-1]==b"": lines.pop()
base=lines[:300]
def join(ls): return b"".join(l+b"\n" for l in ls)
def run(cmd,data):
    with tempfile.NamedTemporaryFile(suffix=".jsonl",delete=False) as f: f.write(data); p=f.name
    try: r=subprocess.run(cmd+[p],capture_output=True)
    finally: os.unlink(p)
    try: o=json.loads(r.stdout.decode()); o.pop("detail",None)
    except: o={"RAW":r.stdout.decode()[:40]}
    return r.returncode,o
def show(label,data):
    pc,po=run([sys.executable,"-m","kernel.check"],data); gc,go=run([JF],data)
    ok = (pc==gc and po==go)
    print(f"  {label:26s} exit={pc}  reason={po.get('reason','OK' if po.get('ok') else '?'):16s} agree={ok}")
def rs(e): return json.dumps(e,sort_keys=True,separators=(",",":")).encode()
show("real_base_300(accept)",join(base))
m=bytearray(join(base)); m[120]^=1; show("flipbyte@120",bytes(m))
e=copy.deepcopy(json.loads(base[50])); s=e["sig"]; e["sig"]=s[:40]+("A" if s[40]!="A" else "B")+s[41:]
show("corrupt_sig_entry50",join(base[:50]+[rs(e)]+base[51:]))
show("drop_entry7",join(base[:7]+base[8:]))
ls=base[:]; ls[100],ls[101]=ls[101],ls[100]; show("reorder_100_101",join(ls))
a,b=50,51; ea,eb=copy.deepcopy(json.loads(base[a])),copy.deepcopy(json.loads(base[b])); ea["sig"],eb["sig"]=json.loads(base[b])["sig"],json.loads(base[a])["sig"]
ls=base[:]; ls[a],ls[b]=rs(ea),rs(eb); show("swap_sig_50_51",join(ls))
e=copy.deepcopy(json.loads(base[5])); e["proposer"]="mallory"; show("change_proposer_entry5",join(base[:5]+[rs(e)]+base[6:]))
e=copy.deepcopy(json.loads(base[60])); e["seq"]=99999; show("change_seq_entry60",join(base[:60]+[rs(e)]+base[61:]))
e=json.loads(base[4]); show("noncanonical_entry4",join(base[:4]+[json.dumps(e,sort_keys=True).encode()]+base[5:]))
m=bytearray(join(base)); show("truncate_last_line",bytes(m[:-15]))
show("append_garbage",join(base)+b'{"seq":"x"}\n')
e=copy.deepcopy(json.loads(base[0])); e["body"]["keys"][0]["pubkey"]="ssh-ed25519 "+"A"*68; show("tamper_genesis_pubkey",join([rs(e)]+base[1:]))

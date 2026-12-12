# Created and owned by Shoukhin.
import json,re
def ident(x):
    if not isinstance(x,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}",x):raise ValueError("invalid identifier")
    return x
def num(x,lo=0,hi=10**12):
    if type(x) is not int or not lo<=x<=hi:raise ValueError("invalid integer")
    return x
def rows(x,limit=1000):
    if not isinstance(x,list) or len(x)>limit:raise ValueError("invalid list")
    return x
def text(x,limit=2000):
    if not isinstance(x,str) or not x.strip() or len(x)>limit:raise ValueError("invalid text")
    return x
import sqlite3
def run(d,db=":memory:"):
    c=sqlite3.connect(db,timeout=5)
    try:
        c.execute("CREATE TABLE IF NOT EXISTS incidents(id TEXT PRIMARY KEY,payload TEXT NOT NULL)");c.commit();out=[]
        with c:
            c.execute("BEGIN IMMEDIATE")
            for x in rows(d["operations"],100):
                a=x["action"]
                if a=="list":
                    r=c.execute("SELECT id,payload FROM incidents ORDER BY id LIMIT 1001").fetchall()
                    if len(r)>1000:raise ValueError("incident limit")
                    out.append({"incidents":[dict(json.loads(v),id=i) for i,v in r]});continue
                i=ident(x["id"]);r=c.execute("SELECT payload FROM incidents WHERE id=?",(i,)).fetchone()
                if a=="create":
                    if r:raise ValueError("incident exists")
                    steps=[ident(s) for s in rows(x["steps"],30)]
                    if not steps or len(set(steps))!=len(steps):raise ValueError("invalid checkpoints")
                    s={"state":"awaiting_approval","steps":steps,"evidence":[],"at":-1}
                else:
                    if not r:raise ValueError("unknown incident")
                    s=json.loads(r[0]);t=num(x["at"])
                    if t<=s["at"]:raise ValueError("stale operation")
                    if a=="approve" and s["state"]=="awaiting_approval":s["state"]="approved"
                    elif a=="record" and s["state"]=="approved":
                        step=ident(x["step"]);e=text(x["evidence"],1000)
                        if step!=s["steps"][len(s["evidence"])]:raise ValueError("checkpoint out of order")
                        s["evidence"].append({"step":step,"at":t,"evidence":e})
                        if len(s["evidence"])==len(s["steps"]):s["state"]="complete"
                    elif a=="abort" and s["state"] in ("awaiting_approval","approved"):s["state"]="aborted"
                    else:raise ValueError("invalid transition")
                    s["at"]=t
                c.execute("INSERT INTO incidents VALUES(?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",(i,json.dumps(s)))
                out.append({"id":i,"state":s["state"],"completed_steps":len(s["evidence"])})
            if len(json.dumps(out))>1000000:raise ValueError("output limit")
        return {"results":out}
    finally:c.close()

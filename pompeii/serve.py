"""Local observer and simulation clock. Only approved cloud turns use the API."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import copy
import json
import os
from pathlib import Path
import secrets
import shutil
import sys
import threading
import time
import webbrowser
import school as g
import hybrid
import referee
import cloud
from reflections import read_night, reflect
from histories import BLANK, ORIGINAL, GENERATED, POPULATIONS

HOME=Path(__file__).resolve().parent
PORT=8760
URL=f"http://127.0.0.1:{PORT}"
ASSETS={"index.html":"text/html; charset=utf-8","style.css":"text/css","app.js":"text/javascript",
        "school.png":"image/png","portraits.png":"image/png"}
def put(path,obj):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")),encoding="utf8")
    for attempt in range(5):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt==4: raise
            time.sleep(.15)

def independent_requests(snapshot,ids,ask):
    """Return each completed request to the referee for a single ordered write."""
    def decide(i):
        if snapshot["phase"]==7:
            return reflect(snapshot["day"],snapshot["people"][i],ask)
        view=dict(snapshot,duel=dict(snapshot["duel"],actor=i))
        return g.infer(view,ask)

    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs={pool.submit(decide,i):i for i in ids}
        for job in as_completed(jobs):
            yield jobs[job],job

class Clock:
    def __init__(self,folder):
        self.folder=folder
        folder.mkdir(exist_ok=True,parents=True)
        self.meter=cloud.Meter(folder,put,offline=folder!=HOME/"saves")
        # Resume a writable copy without changing the published trial.
        if folder == HOME / "saves":
            for example in (HOME / "examples").glob("School-*-trial"):
                target = folder / example.name
                if not target.exists():
                    shutil.copytree(example, target)
        self.lock=threading.RLock()
        self.running=self.busy=False
        self.parallel=False
        self.pending=[]
        self.speed=1
        self.end=0
        self.error=""
        self.last=time.monotonic()
        self.revision=1
        self.unattended=False
        self.ticket=0
        self.when=0
        marker=folder/"current.txt"
        self.key=marker.read_text().strip() if marker.exists() else ""
        if self.key and self.key in self.files():
            self.s=self.load(self.key)
            self.night=read_night(folder/self.key,self.s["day"]) if self.s.get("reflections") else []
        else:
            self.create(70,g.MODEL,14,rules="Hybrid",persistent=True,referee_enabled=True)

    def files(self):
        return {p.name:p for p in self.folder.glob("School-*") if p.is_dir() and (p/"state.json").is_file()}

    def load(self,key,with_memories=True):
        root=self.files()[key]
        s=json.loads((root/"state.json").read_text(encoding="utf8"))
        if with_memories and s.get("persistent"):
            archive=[]
            for day in range(1,s["day"]):
                archive.extend(json.loads((root/f"memory-{day:05}.json").read_text(encoding="utf8")))
            s["memories"]=archive+s["memories"]
        return s

    def setkey(self,key,s):
        night=read_night(self.folder/key,s["day"]) if s.get("reflections") else []
        (self.folder/"current.txt").write_text(key,encoding="utf8")
        self.key=key
        self.s=s
        self.night=night
        self.end=0
        self.error=""

    def create(self,seed,mode,interval,population=ORIGINAL,roster_seed=None,reflections=False,rules="Classic",persistent=False,referee_enabled=False):
        if mode not in [g.MODEL,"Rules",*cloud.MODELS]:
            raise ValueError("Unknown decision maker.")
        if type(reflections) is not bool or (reflections and mode=="Rules"):
            raise ValueError("Observer reflections require a language model.")
        key=time.strftime("School-%Y%m%d-%H%M%S-")+secrets.token_hex(2)
        s=g.fresh(seed,mode,interval,population,roster_seed,rules,persistent,referee_enabled)
        if reflections:
            s["reflections"]=True
        (self.folder/key).mkdir()
        if mode in cloud.MODELS:
            self.meter.register(key)
        put(self.folder/key/"state.json",s)
        self.setkey(key,s)

    def history(self):
        root=self.folder/self.key
        events=[]
        for p in sorted(root.glob("day-*.json")):
            if int(p.stem[4:])<self.s["day"]:
                events.extend(json.loads(p.read_text(encoding="utf8")))
        return events+self.s["events"]

    def info(self):
        s=self.s
        phases=[row[:2] for row in g.SCHEDULE]
        if s.get("rules")=="Hybrid":
            phases=[[row[0],label] for row,label in zip(phases,hybrid.PERIODS)]
        return dict(key=self.key,revision=self.revision,busy=self.busy,running=self.running,
                    parallel=self.parallel and (self.running or self.busy),pending=self.pending[:],
                    end=self.end,speed=self.speed,error=self.error,auto=self.unattended,
                    actor=g.next_actor(s),date=g.today(s),time=g.SCHEDULE[s["phase"]][0],
                    period=phases[s["phase"]][1],staff=g.STAFF,kits=g.KITS,
                    phases=phases,nightCount=len(self.night),
                    cloud=self.meter.info(self.key))

    def data(self,version):
        self.last=time.monotonic()
        if version==str(self.revision):
            return {"same":True}
        s=dict(self.s)
        s.pop("memories",None)
        if s.get("rules")=="Hybrid":
            s["ranking"]=[p["id"] for p in hybrid.standings(s)]
            if s["duel"]:
                s["duel"]={k:v for k,v in s["duel"].items() if k not in ("sealed","review")}
                if referee.pending(self.s): s["duel"]["reviewing"]=True
        s["events"]=(getattr(self,"tail",[])+s["events"])[-55:]
        return dict(self.info(),state=s)

    def command(self,body):
        op=body.get("op")
        self.last=time.monotonic()
        if op in ("step","run"):
            if self.running or self.busy or self.ticket: return
            if self.s["closed"]: raise ValueError(self.s["closed"])
            parallel=body.get("parallel",False)
            if type(parallel) is not bool or (parallel and (
                    op!="run" or self.s.get("rules")!="Hybrid" or self.s["mode"] not in cloud.MODELS)):
                raise ValueError("Parallel decisions require a Hybrid cloud Run.")
            if self.s["mode"] in cloud.MODELS:
                if body.get("cloudSchool")!=self.key or body.get("cloudModel")!=self.s["mode"]:
                    raise ValueError("Confirm this school's OpenAI settings before starting.")
                self.meter.authorize(self.key,body.get("limit"))
            self.error=""
            self.end=self.s["day"]+max(1,min(365,int(body.get("days",7))))
            self.unattended=bool(body.get("auto"))
            self.parallel=parallel
            self.running=op=="run"
            self.ticket=int(op=="step")
            self.when=0
        elif op=="pause":
            self.running=False
            self.ticket=0
        elif op=="speed":
            if body.get("speed") not in [1,2,4]: raise ValueError("Invalid speed")
            self.speed=body["speed"]
        elif op in ("new","resume"):
            if self.running or self.busy or self.ticket: raise ValueError("Pause and wait for the current decision.")
            if op=="new":
                mode=body.get("mode")
                interval=int(body["interval"])
                if interval not in (7,14,28): raise ValueError("Unknown school settings")
                population=body.get("population", ORIGINAL)
                if population not in POPULATIONS:
                    raise ValueError("Unknown population.")
                roster_seed=body.get("roster_seed")
                if population==GENERATED and roster_seed is None:
                    roster_seed=secrets.randbelow(10_000_000)
                self.create(int(body["seed"])%10000000,mode,interval,population,roster_seed,
                            body.get("reflections",False),body.get("rules","Classic"),body.get("persistent",False),
                            body.get("referee",False))
            else:
                key=body["key"]
                self.setkey(key,self.load(key))
            self.tail=[e for e in self.history() if e["day"]<self.s["day"]][-55:]
        else: raise ValueError("Unknown control")
        self.revision+=1

    def cloud_request(self):
        if self.s["mode"] in cloud.MODELS:
            return partial(self.meter.ask,self.key,self.s["mode"])
        return None

    def night_queue(self):
        s=self.s
        if not s.get("reflections") or s["phase"]!=7:
            return []
        done={row["id"] for row in self.night}
        return [p for p in g.living(s) if p["id"] not in done]

    def save_reflection(self,row):
        rows=sorted([*self.night,row],key=lambda r:r["id"])
        put(self.folder/self.key/f"reflections-{self.s['day']:05}.json",rows)
        with self.lock:
            self.night=rows

    def observe_one(self):
        waiting=self.night_queue()
        if not waiting: return False
        self.save_reflection(reflect(self.s["day"],waiting[0],self.cloud_request()))
        return True

    def commit(self,choice,actor=None):
        # Only the clock writes to the school. Save each successful answer
        # immediately, even when the other request fails or finishes later.
        # Archive rows are append-only. Share immutable past entries across snapshots.
        archive=self.s.get("memories",[])
        s=copy.deepcopy(self.s,{id(archive):archive[:]})
        if actor is not None:
            duel=s["duel"]
            if referee.pending(s) or actor not in duel["ids"] or (duel["sealed"] is not None and actor!=duel["actor"]):
                raise ValueError("Unexpected fighter for this round.")
            duel["actor"]=actor
        g.advance(s,choice)
        root=self.folder/self.key
        old=[]
        if s["day"]!=self.s["day"]:
            old=[e for e in s["events"] if e["day"]<s["day"]]
            put(root/f"day-{self.s['day']:05}.json",old)
            s["events"]=[e for e in s["events"] if e["day"]==s["day"]]
        saved=s
        if s.get("persistent"):
            if s["day"]!=self.s["day"]:
                old_facts=[r for r in s["memories"] if r["day"]==self.s["day"]]
                put(root/f"memory-{self.s['day']:05}.json",old_facts)
            saved=dict(s,memories=[r for r in s["memories"] if r["day"]==s["day"]])
        put(root/"state.json",saved)
        with self.lock:
            if old: self.tail=(self.tail+old)[-55:]
            if s["day"]!=self.s["day"]: self.night=[]
            self.s=s
            self.when=time.monotonic()+{1:1.5,2:.55,4:0}[self.speed]
            if s["day"]>=self.end or s["closed"]: self.running=False

    def parallel_group(self):
        if not (self.parallel and self.running): return []
        d=self.s["duel"]
        if d and not referee.pending(self.s) and d["sealed"] is None:
            return d["ids"][:]
        return [p["id"] for p in self.night_queue()[:4]]

    def run_group(self):
        # The snapshot stays unchanged while workers read it. No thread gets
        # another fighter's reply in its prompt, even if it starts later.
        snapshot=self.s
        ask=self.cloud_request()
        if not ask: raise ValueError("Parallel requests require a cloud school.")
        night=snapshot["phase"]==7

        failure=None
        for i,job in independent_requests(snapshot,self.pending,ask):
            try:
                result=job.result()
                if night: self.save_reflection(result)
                else: self.commit(result,i)
            except Exception as exc:
                # Drain this group and keep completed replies. A manual
                # restart requests only those still missing.
                if failure is None: failure=exc
                with self.lock:
                    self.running=False
            finally:
                with self.lock:
                    self.pending.remove(i)
                    self.revision+=1
        if failure is not None: raise failure

    def decide_one(self):
        ask=self.cloud_request()
        if referee.pending(self.s):
            self.commit(referee.ask_one(self.s,ask or g.ask_gemma,g.KITS))
        else:
            choice=g.infer(self.s,ask) if ask and g.next_actor(self.s) is not None else None
            self.commit(choice)

    def loop(self):
        self.tail=[e for e in self.history() if e["day"]<self.s["day"]][-55:]
        while True:
            time.sleep(.045)
            with self.lock:
                now=time.monotonic()
                if self.running and not self.unattended and now-self.last>100:
                    self.running=False
                    self.revision+=1
                if not (self.running or self.ticket) or self.busy or now<self.when: continue
                self.ticket=0
                self.busy=True
                self.pending=self.parallel_group()
                self.revision+=1
            try:
                if self.pending:
                    self.run_group()
                    continue
                if self.observe_one():
                    continue
                self.decide_one()
            except Exception as ex:
                with self.lock:
                    self.error=str(ex) or "Turn interrupted. Try again."
                    self.running=False
                    print("Paused:",self.error,flush=True)
            finally:
                with self.lock:
                    self.busy=False
                    self.pending=[]
                    self.revision+=1

    def archive(self):
        out=[]
        for k in sorted(self.files(),reverse=True):
            try:
                s=self.load(k,with_memories=False)
                out.append({"key":k,"day":s["day"],"seed":s["seed"],"mode":s["mode"],
                            "calls":s["calls"],"interval":s["interval"],"rules":s.get("rules","Classic"),
                            "referee":s.get("referee",False),"reflections":s.get("reflections",False),"persistent":s.get("persistent",False),
                            "population":s.get("population",BLANK),"roster_seed":s.get("roster_seed")})
            except (ValueError,OSError,KeyError):
                continue
        return out

class SchoolServer(ThreadingHTTPServer):
    # On Windows address reuse lets two launchers serve the same saves at once.
    # Let the second launcher reconnect to the first instance instead.
    allow_reuse_address = os.name != "nt"

class View(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,data,mime="application/json",status=200,download=None):
        if not isinstance(data,bytes):
            data=json.dumps(data,ensure_ascii=False).encode("utf8")
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Cache-Control","private, max-age=3600" if mime=="image/png" else "no-store")
        self.send_header("Content-Length",str(len(data)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        if download: self.send_header("Content-Disposition",'attachment; filename="'+download+'"')
        self.end_headers()
        try: self.wfile.write(data)
        except (ConnectionError,BrokenPipeError): pass
    def valid(self):
        return self.headers.get("Host")==URL[7:]
    def do_GET(self):
        if not self.valid(): return self.send_error(403)
        name,_,version=self.path[1:].partition("?")
        name=name or "index.html"
        if name in ASSETS:
            return self.send((HOME/name).read_bytes(),ASSETS[name])
        with clock.lock:
            if name=="state": return self.send(clock.data(version))
            if name=="schools": return self.send(clock.archive())
            if name=="journal": return self.send(clock.history())
            if name=="memories":
                key,_,person=version.partition("&")
                if (key!=clock.key or not clock.s.get("persistent") or not person.isdecimal()
                        or len(person)>9 or int(person)>=len(clock.s["people"])):
                    return self.send_error(404)
                i=int(person)
                rows=[{k:v for k,v in row.items() if k!="seen"} for row in clock.s["memories"]
                      if i in row["seen"]]
                return self.send(rows)
            if name=="reflections":
                key,_,day=version.partition("&")
                if (not clock.s.get("reflections") or key!=clock.key or not day.isdecimal()
                        or len(day)>9 or not 1<=int(day)<=clock.s["day"]):
                    return self.send_error(404)
                return self.send(read_night(clock.folder/key,int(day)))
            if name=="export":
                s=clock.s
                names=g.school_names(s)
                population=s.get("population",BLANK)
                if population==GENERATED:
                    population+=f" | Roster {s['roster_seed']}"
                if s.get("rules")=="Hybrid":
                    population+=" | Hybrid"
                if s.get("persistent"):
                    population+=" | Persistent memory"
                if s.get("referee"):
                    population+=f" | Practice referee | {s['referee_calls']} completed reviews"
                rows=[f"Pompeii | {clock.key} | {s['mode']} | Seed {s['seed']} | {population}",""]
                for e in clock.history():
                    quote=' '+names[e.get("speaker",e["who"][0])]+': “'+e['quote']+'”' if e['quote'] else ''
                    rows.append(f"Day {e['day']}  {e['time']}   [{e['kind']}]  {e['text']}{quote}")
                return self.send("\r\n".join(rows).encode("utf-8-sig"),"text/plain; charset=utf-8",download=clock.key+".txt")
            if name=="identity": return self.send({"app":"Ludus Pompeii","home":str(HOME)})
        self.send_error(404)
    def do_POST(self):
        if not self.valid() or self.path!="/control" or self.headers.get("Origin")!=URL or self.headers.get("Content-Type")!="application/json":
            return self.send_error(403)
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 1<=length<=2048: raise ValueError("Invalid request size")
            body=json.loads(self.rfile.read(length))
            with clock.lock:
                if body.get("op")=="quit":
                    if clock.busy: raise ValueError("Pause and wait for the current choice before closing.")
                    clock.running=False
                    clock.ticket=0
                    threading.Thread(target=self.server.shutdown,daemon=True).start()
                    return self.send({"quit":True})
                clock.command(body)
                return self.send(clock.data(None))
        except (ValueError,KeyError,TypeError,AttributeError,OSError) as exc:
            return self.send({"error":str(exc)},status=400)

if __name__=="__main__":
    if "--test" in sys.argv:
        PORT=8761
        URL=f"http://127.0.0.1:{PORT}"
    try:
        server=SchoolServer(("127.0.0.1",PORT),View)
    except OSError:
        try:
            import http.client
            c=http.client.HTTPConnection("127.0.0.1",PORT,timeout=3)
            c.request("GET","/identity")
            if json.load(c.getresponse())!={"app":"Ludus Pompeii","home":str(HOME)}: raise ValueError()
        except Exception:
            raise SystemExit("The local port is in use. Close any other copy of the school.")
        if "--quiet" not in sys.argv: webbrowser.open(URL)
        raise SystemExit(0)
    clock=Clock(HOME/("test-data" if "--test" in sys.argv else "saves"))
    threading.Thread(target=clock.loop,daemon=True).start()
    print("Ludus v3.0 | Pompeii, AD 70\nOpen",URL,"\nKeep this window open while watching. Close it to stop.\nEach completed choice is saved.",flush=True)
    if "--quiet" not in sys.argv: webbrowser.open(URL)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()


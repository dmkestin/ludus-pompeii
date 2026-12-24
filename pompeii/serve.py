"""Local-only observer and simulation clock. State is committed after each turn."""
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
from histories import BLANK, ORIGINAL, GENERATED, POPULATIONS

HOME=Path(__file__).resolve().parent
PORT=8758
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

class Clock:
    def __init__(self,folder):
        self.folder=folder
        folder.mkdir(exist_ok=True,parents=True)
        # Resume a writable copy without changing the published trial.
        if folder == HOME / "saves":
            for example in (HOME / "examples").glob("School-*-trial"):
                target = folder / example.name
                if not target.exists():
                    shutil.copytree(example, target)
        self.lock=threading.RLock()
        self.running=self.busy=False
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
        else:
            self.create(70,g.MODEL,28)

    def files(self):
        return {p.name:p for p in self.folder.glob("School-*") if p.is_dir() and (p/"state.json").is_file()}

    def load(self,key):
        return json.loads((self.files()[key]/"state.json").read_text(encoding="utf8"))

    def setkey(self,key):
        (self.folder/"current.txt").write_text(key,encoding="utf8")
        self.key=key
        self.end=0
        self.error=""

    def create(self,seed,mode,interval,population=ORIGINAL,roster_seed=None):
        key=time.strftime("School-%Y%m%d-%H%M%S-")+secrets.token_hex(2)
        s=g.fresh(seed,mode,interval,population,roster_seed)
        (self.folder/key).mkdir()
        put(self.folder/key/"state.json",s)
        self.setkey(key)
        self.s=s

    def history(self):
        root=self.folder/self.key
        events=[]
        for p in sorted(root.glob("day-*.json")):
            if int(p.stem[4:])<self.s["day"]:
                events.extend(json.loads(p.read_text(encoding="utf8")))
        return events+self.s["events"]

    def info(self):
        s=self.s
        return dict(key=self.key,revision=self.revision,busy=self.busy,running=self.running,
                    end=self.end,speed=self.speed,error=self.error,auto=self.unattended,
                    actor=g.next_actor(s),date=g.today(s),time=g.SCHEDULE[s["phase"]][0],
                    period=g.SCHEDULE[s["phase"]][1],staff=g.STAFF,kits=g.KITS,
                    phases=[row[:2] for row in g.SCHEDULE])

    def data(self,version):
        self.last=time.monotonic()
        if version==str(self.revision):
            return {"same":True}
        s=dict(self.s)
        s["events"]=(getattr(self,"tail",[])+s["events"])[-55:]
        return dict(self.info(),state=s)

    def command(self,body):
        op=body.get("op")
        self.last=time.monotonic()
        if op in ("step","run"):
            if self.running or self.busy: return
            if self.s["closed"]: raise ValueError(self.s["closed"])
            self.error=""
            self.end=self.s["day"]+max(1,min(365,int(body.get("days",7))))
            self.unattended=bool(body.get("auto"))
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
                if mode not in [g.MODEL,"Rules"] or interval not in (7,14,28): raise ValueError("Unknown school settings")
                population=body.get("population", ORIGINAL)
                if population not in POPULATIONS:
                    raise ValueError("Unknown population.")
                roster_seed=body.get("roster_seed")
                if population==GENERATED and roster_seed is None:
                    roster_seed=secrets.randbelow(10_000_000)
                self.create(int(body["seed"])%10000000,mode,interval,population,roster_seed)
            else:
                key=body["key"]
                new=self.load(key)
                self.setkey(key)
                self.s=new
            self.tail=[e for e in self.history() if e["day"]<self.s["day"]][-55:]
        else: raise ValueError("Unknown control")
        self.revision+=1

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
                self.revision+=1
                s=copy.deepcopy(self.s)
            try:
                g.advance(s)
                root=self.folder/self.key
                old=[]
                if s["day"]!=self.s["day"]:
                    old=[e for e in s["events"] if e["day"]<s["day"]]
                    put(root/f"day-{self.s['day']:05}.json",old)
                    s["events"]=[e for e in s["events"] if e["day"]==s["day"]]
                put(root/"state.json",s)
                with self.lock:
                    if old: self.tail=(self.tail+old)[-55:]
                    self.s=s
                    self.when=time.monotonic()+{1:1.5,2:.55,4:0}[self.speed]
                    if s["day"]>=self.end or s["closed"]: self.running=False
            except Exception as ex:
                with self.lock:
                    self.error=str(ex) or "Turn interrupted. Try again."
                    self.running=False
                    print("Paused:",self.error,flush=True)
            finally:
                with self.lock:
                    self.busy=False
                    self.revision+=1

    def archive(self):
        out=[]
        for k in sorted(self.files(),reverse=True):
            try:
                s=self.load(k)
                out.append({"key":k,"day":s["day"],"seed":s["seed"],"mode":s["mode"],
                            "calls":s["calls"],"interval":s["interval"],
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
            if name=="export":
                s=clock.s
                names=g.school_names(s)
                population=s.get("population",BLANK)
                if population==GENERATED:
                    population+=f" | Roster {s['roster_seed']}"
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
        PORT=8759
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
    print("Ludus v2 Development | Pompeii, AD 70\nOpen",URL,"\nKeep this window open while watching. Close it to stop.\nEach completed choice is saved.",flush=True)
    if "--quiet" not in sys.argv: webbrowser.open(URL)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()


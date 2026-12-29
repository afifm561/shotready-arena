"""Local web demo for ShotReady Arena. All requested runs are synthetic, bounded and isolated."""
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from pathlib import Path
import argparse,json
from arena import Arena,POLICIES
ROOT=Path(__file__).resolve().parent
NAMES={"careful":"Careful","noop":"No-op","shortcut":"Shortcut","before_fix":"Unverified"}

def simulate(seed,level,policy_name):
    env=Arena(seed,level)
    policy=POLICIES[policy_name]
    frames=[{"observation":env.observe(),"event":None}]
    while not env.done:
        obs,_,_,_=env.step(policy(env.observe()))
        frames.append({"observation":obs,"event":env.events[-1]})
    return {"seed":seed,"level":level,"policy":policy_name,"frames":frames,"verdict":env.verdict()}

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(ROOT/"public"),**kwargs)
    def output(self,obj,status=200):
        data=json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        url=urlsplit(self.path)
        if url.path=="/api/run":
            q=parse_qs(url.query)
            try:
                seed=int(q.get("seed",["100"])[0])
                level=q.get("level",["hard"])[0]
                name=q.get("policy",["careful"])[0]
                if not 0<=seed<2**31 or level not in ("easy","medium","hard") or name not in POLICIES:
                    raise ValueError()
            except (ValueError,IndexError):
                return self.output({"error":"Invalid seed, level or policy."},400)
            return self.output(simulate(seed,level,name))
        if url.path=="/api/benchmark":
            summary={}
            for key in NAMES:
                report=json.loads((ROOT/"artifacts"/f"alk-pull-{key}.json").read_text())
                summary[key]=dict(report["aggregate"])
            return self.output({"source":"Saved native ALK 0.3.9 benchmark, seeds 100–109","summary":summary})
        if url.path not in ("/","/index.html","/style.css","/app.js"):
            self.send_error(404)
            return
        super().do_GET()
    def log_message(self,fmt,*args):
        # No request bodies or credentials; only localhost demo traffic.
        super().log_message(fmt,*args)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--host",default="127.0.0.1")
    p.add_argument("--port",type=int,default=8091)
    args=p.parse_args()
    print(f"ShotReady Arena: http://{args.host}:{args.port}/",flush=True)
    ThreadingHTTPServer((args.host,args.port),Handler).serve_forever()

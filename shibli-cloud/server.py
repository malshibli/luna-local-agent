import os, json, time, threading, subprocess, urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MODEL="qwen2.5:0.5b"
BASE="http://127.0.0.1:11434"
ready=threading.Event()
busy=threading.Lock()
quota=deque()
def req(path, payload=None, timeout=5):
    data=None if payload is None else json.dumps(payload).encode()
    r=urllib.request.Request(BASE+path,data=data,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(r,timeout=timeout) as f:
        return json.load(f)
def start_model():
    env=dict(os.environ,OLLAMA_HOST="127.0.0.1:11434",OLLAMA_NUM_PARALLEL="1",OLLAMA_MAX_LOADED_MODELS="1",OLLAMA_KEEP_ALIVE="2m")
    proc=subprocess.Popen(["ollama","serve"],env=env)
    try:
        for _ in range(60):
            try: req("/api/tags"); break
            except Exception: time.sleep(1)
        subprocess.run(["ollama","pull",MODEL],env=env,check=True,timeout=600)
        ready.set()
        print("Dragon model ready",flush=True)
        proc.wait()
    except Exception as e:
        print("Model initialization failed:",type(e).__name__,flush=True)
    finally: ready.clear()
threading.Thread(target=start_model,daemon=True).start()
class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)
    def respond(self,code,obj,mime="application/json"):
        b=json.dumps(obj,ensure_ascii=False).encode() if mime=="application/json" else obj
        self.send_response(code); self.send_header("Content-Type",mime); self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        path=self.path.split("?")[0]
        if path=="/health":
            self.respond(200,{"status":"ok","mode":"local-model-browser","model":MODEL,"model_ready":ready.is_set(),"luna_connected":False})
        elif path=="/":
            self.respond(200,Path(__file__).with_name("index.html").read_bytes(),"text/html; charset=utf-8")
        else: self.send_error(404)
    def do_POST(self):
        if self.path!="/api/chat": self.send_error(404); return
        if not ready.is_set(): self.respond(503,{"error":"The model is loading. Try again after the status becomes ready."}); return
        if self.headers.get("Content-Type","").split(";")[0]!="application/json": self.respond(415,{"error":"JSON required"}); return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=16000: raise ValueError()
            body=json.loads(self.rfile.read(n))
            prompt=body["text"]
            if not isinstance(prompt,str) or not 0<len(prompt.strip())<=1000: raise ValueError()
            history=body.get("history",[])
            if not isinstance(history,list): raise ValueError()
            msgs=[{"role":"system","content":"You are SHIBLI Dragon, a friendly little animated AI companion. Answer the actual question clearly, briefly and accurately, in the user's language. You are software, not a real dragon. Do not claim to execute actions or access devices. Admit uncertainty."}]
            for m in history[-6:]:
                if isinstance(m,dict) and m.get("role") in ("user","assistant") and isinstance(m.get("content"),str):
                    msgs.append({"role":m["role"],"content":m["content"][:600]})
            msgs.append({"role":"user","content":prompt})
        except Exception: self.respond(400,{"error":"Invalid message"}); return
        if not busy.acquire(False): self.respond(429,{"error":"Dragon is busy. Try again shortly."}); return
        try:
            now=time.monotonic()
            while quota and now-quota[0]>3600: quota.popleft()
            if len(quota)>=60: self.respond(429,{"error":"Public demo hourly limit reached."}); return
            quota.append(now)
            result=req("/api/chat",{"model":MODEL,"messages":msgs,"stream":False,"options":{"num_predict":180,"num_ctx":2048,"temperature":0.6}},timeout=90)
            reply=result.get("message",{}).get("content","").strip()
            if not reply: raise ValueError()
            self.respond(200,{"reply":reply,"model":MODEL})
        except Exception: self.respond(502,{"error":"Local model could not complete this request."})
        finally: busy.release()
ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT","8080"))),Handler).serve_forever()

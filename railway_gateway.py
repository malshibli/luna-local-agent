import os, hmac, base64, asyncio
from aiohttp import web, ClientSession, ClientTimeout
from urllib.parse import urlsplit
LOCAL="http://127.0.0.1:8792"
PASSWORD=os.environ.get("LUNA_ACCESS_PASSWORD","")
HOP={"connection","keep-alive","proxy-authenticate","proxy-authorization","te","trailers","transfer-encoding","upgrade","content-length"}
async def proxy(req):
    if req.path=="/" or req.path=="/demo" or req.path.startswith("/demo/"):
        return await demo(req)
    if len(PASSWORD)<16:
        return web.Response(status=503,text="Private Luna: configure LUNA_ACCESS_PASSWORD in Railway.")
    auth=req.headers.get("Authorization","")
    expected="Basic "+base64.b64encode(("luna:"+PASSWORD).encode()).decode()
    if not hmac.compare_digest(auth.encode(),expected.encode()):
        return web.Response(status=401,text="Private Luna",headers={"WWW-Authenticate":'Basic realm="Luna private access"',"Cache-Control":"no-store"})
    origin=req.headers.get("Origin")
    host=req.host
    if origin and origin!="https://"+host:
        return web.Response(status=403,text="Origin refused")
    if req.headers.get("Sec-Fetch-Site")=="cross-site":
        return web.Response(status=403,text="Cross-site request refused")
    if req.method not in ("GET","HEAD","POST"):
        return web.Response(status=405)
    if req.path=="/":
        raise web.HTTPFound("/chat/")
    headers={k:v for k,v in req.headers.items() if k.lower() not in HOP|{"authorization","host","origin","cookie","forwarded","x-forwarded-for","x-forwarded-host","x-forwarded-proto"}}
    headers["Host"]="127.0.0.1:8792"
    if origin: headers["Origin"]=LOCAL
    try:
        async with req.app["client"].request(req.method,LOCAL+req.rel_url.raw_path_qs,headers=headers,data=await req.read(),allow_redirects=False) as upstream:
            out={k:v for k,v in upstream.headers.items() if k.lower() not in HOP|{"set-cookie","server"}}
            if "Location" in out:
                dest=out["Location"]
                if dest.startswith(LOCAL+"/"): out["Location"]=dest[len(LOCAL):]
                elif not dest.startswith("/") or dest.startswith("//"): return web.Response(status=502,text="Redirect refused")
            out["Cache-Control"]="no-store"
            out["X-Frame-Options"]="DENY"
            # Original UI uses same-origin portrait frames; allow those only.
            out["X-Frame-Options"]="SAMEORIGIN"
            response=web.StreamResponse(status=upstream.status,headers=out)
            await response.prepare(req)
            async for chunk in upstream.content.iter_any(): await response.write(chunk)
            await response.write_eof()
            return response
    except (OSError,asyncio.TimeoutError):
        return web.Response(status=503,text="Luna is starting or unavailable.")
async def startup(app): app["client"]=ClientSession(timeout=ClientTimeout(total=None,sock_connect=5,sock_read=300),auto_decompress=False)
async def cleanup(app): await app["client"].close()

# Public demo is isolated from Luna's private chat, tools, history and live events.
import time, json, re
from pathlib import Path
ROOT=Path("/app/portrait").resolve()
DEMO_HTML="""<!doctype html><meta name=viewport content="width=device-width,initial-scale=1"><title>Luna Original Demo</title><style>body{margin:0;background:#110c1d;color:#eee;font:16px system-ui}main{max-width:650px;margin:auto;padding:16px}iframe{width:100%;height:52vh;border:0;border-radius:18px;background:#20152e}form{display:flex;gap:8px}input{flex:1;min-width:0;padding:12px;border-radius:10px;border:0}button{padding:12px;border:0;border-radius:10px;background:#e07ac8;color:#161022}#reply{white-space:pre-wrap;min-height:54px}small{color:#b9a9cb}</style><main><h2>LUNA ORIGINAL</h2><small>Public demo · 3D dragon portrait · isolated Qwen conversation</small><iframe src="/demo/portrait/dragon.html" title="Luna 3D dragon"></iframe><p id=reply>Say hello to Luna.</p><form id=f><input id=q maxlength=300 required placeholder="Talk to Luna"><button>Send</button></form><p><small>No personal memory or tools. Voice synchronization is not enabled in this demo.</small></p></main><script>const state=s=>document.querySelector('iframe').contentWindow.postMessage({lunaState:s},location.origin);f.onsubmit=async e=>{e.preventDefault();let msg=q.value.trim();if(!msg)return;let b=f.querySelector('button');b.disabled=true;reply.textContent='Thinking…';state('thinking');try{let r=await fetch('/demo/say',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:msg})});let j=await r.json();reply.textContent=j.reply||j.error||'Unavailable';if(j.reply&&'speechSynthesis'in window){speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(j.reply);u.onstart=()=>state('speaking');u.onend=u.onerror=()=>state('idle');speechSynthesis.speak(u)}}catch{reply.textContent='Demo unavailable'}finally{state('idle');b.disabled=false;q.value=''}};</script>"""
last=0.0
busy=asyncio.Lock()
voice_busy=asyncio.Lock()
voice_last=[0.0]
async def demo(req):
    global last
    path=req.path
    if req.method=="GET" and path in ("/","/demo","/demo/"):
        return web.Response(text=(ROOT/"viewer"/"dragon-v2.html").read_text(encoding="utf-8"),content_type="text/html",headers={"Cache-Control":"no-store"})
    if path=="/demo/voice" and req.method=="POST":
        if req.headers.get("Origin")!="https://"+req.host or req.headers.get("Sec-Fetch-Site")=="cross-site":
            return web.json_response({"error":"Origin refused"},status=403)
        if req.content_length is None or req.content_length>4096:
            return web.json_response({"error":"Message too large"},status=413)
        try:
            data=await req.json()
            msg=data.get("text","")
            if not isinstance(msg,str) or not 1<=len(msg.strip())<=500: raise ValueError()
        except Exception:
            return web.json_response({"error":"Invalid text"},status=400)
        if voice_busy.locked() or time.monotonic()-voice_last[0]<5:
            return web.json_response({"error":"Voice busy"},status=429)
        async with voice_busy:
            voice_last[0]=time.monotonic()
            try:
                async with req.app["client"].post("http://127.0.0.1:8899/tts",json={"text":msg},timeout=ClientTimeout(total=45)) as r:
                    if r.status!=200: raise ValueError()
                    wav=await r.read()
                    if not wav.startswith(b"RIFF") or len(wav)>8000000: raise ValueError()
                    return web.Response(body=wav,content_type="audio/wav",headers={"Cache-Control":"no-store"})
            except Exception:
                return web.json_response({"error":"Voice unavailable; use browser speech"},status=503)
    if path=="/demo/say" and req.method=="POST":
        if req.headers.get("Origin")!="https://"+req.host or req.headers.get("Sec-Fetch-Site")=="cross-site":
            return web.json_response({"error":"Origin refused"},status=403)
        if req.content_length is None or req.content_length>2048:
            return web.json_response({"error":"Message too large"},status=413)
        try:
            data=await req.json(); msg=data.get("text","")
            if not isinstance(msg,str) or not 1<=len(msg.strip())<=300: raise ValueError()
        except Exception: return web.json_response({"error":"Invalid message"},status=400)
        if busy.locked() or time.monotonic()-last<8:
            return web.json_response({"error":"Demo busy. Try again shortly."},status=429)
        async with busy:
            last=time.monotonic()
            try:
                async with req.app["client"].post("http://127.0.0.1:11434/v1/chat/completions",json={"model":os.environ.get("LUNA_MODEL","qwen2.5:1.5b"),"messages":[{"role":"system","content":"You are Luna, a friendly public demonstration AI. Answer briefly. You have no tools or personal memory."},{"role":"user","content":msg}],"max_tokens":100,"stream":False},timeout=ClientTimeout(total=120)) as r:
                    r.raise_for_status(); j=await r.json()
                    return web.json_response({"reply":j["choices"][0]["message"]["content"]})
            except Exception as e:
                print("Qwen request failed:",type(e).__name__,str(e)[:240],flush=True)
                return web.json_response({"error":"Model unavailable; please retry"},status=503)
    if path.startswith("/demo/portrait/") and req.method=="GET":
        rel=path[len("/demo/portrait/"):]
        if rel=="events":
            return web.Response(text=": isolated demo\n\n",content_type="text/event-stream")
        if rel=="config.json":
            return web.json_response({"model":"models/luna/robot_default.vrm","frame":"bust","scene":"2d","fan":{"cast":False},"clips":[],"sounds":False,"hologram":{"enabled":False},"live2d":{},"vrm":{},"gestures":"keywords","clothes":"model","chat_gestures":False})
        if rel in ("gestures/index.json","props/index.json","models.json"): return web.json_response([])
        if rel in ("sounds/index.json","props/props.json","touch.json","cards/index.json","cards/yours.json"): return web.json_response({})
        if any(x in rel.lower().split("/") for x in ("private","backup","cards")): return web.Response(status=404)
        if not rel: rel="index.html"
        for base in (ROOT/"viewer",ROOT):
            p=(base/rel).resolve()
            if p.is_relative_to(base) and p.is_file() and p.suffix.lower() in (".html",".js",".css",".json",".vrm",".glb",".png",".jpg",".webp",".moc3",".vrma",".wasm"):
                return web.FileResponse(p)
        return web.Response(status=404)
    return web.Response(status=404)

app=web.Application(client_max_size=12*1024*1024)
app.on_startup.append(startup);app.on_cleanup.append(cleanup)
app.router.add_route("*","/{tail:.*}",proxy)
web.run_app(app,host="0.0.0.0",port=int(os.environ.get("PORT","8080")),access_log=None)

"""Local-only browser bridge for the upstream Holoscope protocol.
Run on a computer on the fan LAN, not on Railway.
"""
import argparse, importlib.util, ipaddress, json, sys, urllib.request, urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit
p=argparse.ArgumentParser()
p.add_argument("--fan-ip",required=True,help="Private IPv4 address of your fan")
p.add_argument("--port",type=int,default=8788)
p.add_argument("--fps",type=int,choices=(15,20),default=20)
args=p.parse_args()
ip=ipaddress.ip_address(args.fan_ip)
if ip.version!=4 or not (ip.is_private or ip.is_link_local) or ip.is_loopback or ip.is_unspecified: p.error("Use a private fan IPv4 address")
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("holofan_local",ROOT/"web"/"holofan.py")
fan=importlib.util.module_from_spec(spec)
spec.loader.exec_module(fan)
fan.config=None
fan.logbook=None
original_setting=fan._setting
fan._setting=lambda key,default: {"ip":str(ip),"fps":args.fps}.get(key,default)
# Accept only the selected device, including on a shared LAN.
fan._local=lambda address:address==str(ip)
# Avoid unrelated broadcast discovery: announce only to the chosen device.
def announce(_):
    import socket,time
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        while True:
            if not fan.status()["connected"]:
                for addr in fan._own_ips(str(ip)):
                    try: sock.sendto((addr+"HS").encode(),(str(ip),fan.UDP_PORT))
                    except OSError: pass
            time.sleep(3)
fan._announce=announce
UP="https://luna-original-production.up.railway.app"
class Handler(BaseHTTPRequestHandler):
    def send(self,status,body,kind="application/json"):
        self.send_response(status);self.send_header("Content-Type",kind);self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
    def js(self,status,obj):self.send(status,json.dumps(obj).encode())
    def trusted(self):
        host=self.headers.get("Host",""); allowed={f"127.0.0.1:{args.port}",f"localhost:{args.port}"}
        origin=self.headers.get("Origin")
        return host in allowed and (not origin or origin=="http://"+host) and self.headers.get("Sec-Fetch-Site")!="cross-site"
    def handle_request(self):
        if not self.trusted():return self.js(403,{"error":"Local bridge only"})
        path=urlsplit(self.path).path
        if self.command=="GET" and path=="/demo/portrait/fan/status":
            s=fan.status()
            s["handshake"]={"tcp_connected":s["connected"],"model_reported":bool(s["type"]),"cast_ack":fan._s.cast_ok.is_set() and s["casting"],"target_fps":args.fps}
            if s.get("geometry",{} ) and s["geometry"].get("support")!="jpeg":s["connected"]=False;s["error"]="Legacy live frame format unverified"
            return self.js(200,s)
        if self.command=="POST" and path=="/demo/portrait/fan/frame":
            if self.headers.get("Origin")!="http://"+self.headers.get("Host"):return self.js(403,{"error":"Origin required"})
            try:n=int(self.headers.get("Content-Length","0"))
            except ValueError:return self.js(400,{"error":"Invalid length"})
            if not 4<=n<=fan.MAX_JPEG:return self.js(413,{"error":"Invalid frame size"})
            s=fan.status()
            if not s["connected"] or not s.get("geometry") or s["geometry"]["support"]!="jpeg":return self.js(409,{"error":"No compatible connected fan"})
            ok,active=fan.push(self.rfile.read(n),self.headers.get("X-Fan-Sender","")[:64])
            return self.js(200 if ok else 400,{"ok":ok,"active":active})
        # Cloud API is limited to the already public, rate-limited demo.
        if self.command=="GET" and path=="/":
            html=(ROOT/"portrait"/"viewer"/"dragon-v2.html").read_text(encoding="utf-8")
            html=html.replace("dragon.html?fan=1&amp;native=fusion&amp;v=1000","dragon.html?fan=1&amp;native=local&amp;v=1000")
            return self.send(200,html.encode(),"text/html; charset=utf-8")
        if self.command=="POST" and path in ("/demo/say","/demo/voice"):
            if self.headers.get("Origin")!="http://"+self.headers.get("Host"):return self.js(403,{"error":"Origin required"})
            try:n=int(self.headers.get("Content-Length","0"))
            except ValueError:return self.js(400,{"error":"Invalid length"})
            if not 1<=n<=4096:return self.js(413,{"error":"Invalid message size"})
            request=urllib.request.Request(UP+path,data=self.rfile.read(n),headers={"Content-Type":"application/json","Origin":UP},method="POST")
            try:
                with urllib.request.urlopen(request,timeout=130) as res:
                    return self.send(res.status,res.read(8000000),res.headers.get("Content-Type","application/json"))
            except urllib.error.HTTPError as e:
                return self.send(e.code,e.read(4096),e.headers.get("Content-Type","application/json"))
            except (urllib.error.URLError,TimeoutError):return self.js(502,{"error":"Cloud AI unavailable"})
        if self.command!="GET" or not path.startswith("/demo/portrait/"):return self.js(404,{"error":"Not found"})
        # Serve the checked-out local renderer; no cross-origin private-network requests.
        import mimetypes
        from urllib.parse import unquote
        rel=unquote(path[len("/demo/portrait/"):])
        base=(ROOT/"portrait"/"viewer").resolve()
        file=(base/rel).resolve()
        if not file.is_relative_to(base) or not file.is_file() or file.suffix.lower() not in (".html",".js",".css",".json",".wasm",".png",".jpg",".webp"):return self.js(404,{"error":"Not found"})
        return self.send(200,file.read_bytes(),"text/javascript" if file.suffix==".js" else mimetypes.guess_type(str(file))[0] or "application/octet-stream")
    do_GET=handle_request
    do_POST=handle_request
if not fan.start():sys.exit("Could not start native fan listener on TCP 6666")
print(f"Open http://127.0.0.1:{args.port}/ on this computer. Target fan: {ip}",flush=True)
ThreadingHTTPServer(("127.0.0.1",args.port),Handler).serve_forever()

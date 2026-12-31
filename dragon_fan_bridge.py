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
fan._setting=lambda key,default: {"ip":str(ip),"fps":15}.get(key,default)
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
            if s.get("geometry",{} ) and s["geometry"].get("support")!="jpeg":s["connected"]=False;s["error"]="Legacy live frame format unverified"
            return self.js(200,s)
        if self.command=="POST" and path=="/demo/portrait/fan/frame":
            if self.headers.get("Origin")!="http://"+self.headers.get("Host"):return self.js(403,{"error":"Origin required"})
            n=int(self.headers.get("Content-Length","0"))
            if not 4<=n<=fan.MAX_JPEG:return self.js(413,{"error":"Invalid frame size"})
            s=fan.status()
            if not s["connected"] or not s.get("geometry") or s["geometry"]["support"]!="jpeg":return self.js(409,{"error":"No compatible connected fan"})
            ok,active=fan.push(self.rfile.read(n),self.headers.get("X-Fan-Sender","")[:64])
            return self.js(200 if ok else 400,{"ok":ok,"active":active})
        if self.command=="GET" and path=="/":
            self.send_response(302);self.send_header("Location","/demo/portrait/dragon.html?native=local&fan=1");self.end_headers();return
        if self.command!="GET" or not path.startswith("/demo/portrait/"):return self.js(404,{"error":"Not found"})
        # Same-origin rendering without exposing the LAN protocol to the cloud.
        try:
            with urllib.request.urlopen(UP+self.path,timeout=20) as res:
                self.send(res.status,res.read(30*1024*1024),res.headers.get("Content-Type","application/octet-stream"))
        except (urllib.error.URLError,TimeoutError):self.js(502,{"error":"Cloud assets unavailable"})
    do_GET=handle_request
    do_POST=handle_request
if not fan.start():sys.exit("Could not start native fan listener on TCP 6666")
print(f"Open http://127.0.0.1:{args.port}/ on this computer. Target fan: {ip}",flush=True)
ThreadingHTTPServer(("127.0.0.1",args.port),Handler).serve_forever()

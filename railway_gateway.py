import os, hmac, base64, asyncio
from aiohttp import web, ClientSession, ClientTimeout
from urllib.parse import urlsplit
LOCAL="http://127.0.0.1:8792"
PASSWORD=os.environ.get("LUNA_ACCESS_PASSWORD","")
HOP={"connection","keep-alive","proxy-authenticate","proxy-authorization","te","trailers","transfer-encoding","upgrade","content-length"}
async def proxy(req):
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
app=web.Application(client_max_size=12*1024*1024)
app.on_startup.append(startup);app.on_cleanup.append(cleanup)
app.router.add_route("*","/{tail:.*}",proxy)
web.run_app(app,host="0.0.0.0",port=int(os.environ.get("PORT","8080")),access_log=None)

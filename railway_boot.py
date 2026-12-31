import json, os, subprocess, time, urllib.request
from pathlib import Path
model=os.environ.get("LUNA_MODEL","qwen2.5:1.5b")
p=subprocess.Popen(["ollama","serve"])
voice=subprocess.Popen(["/opt/kokoro-venv/bin/python","/opt/kokoro-reader/server/kokoro_server.py"],env=dict(os.environ,KOKORO_HOST="127.0.0.1",KOKORO_DEVICE="cpu"))
gateway=subprocess.Popen(["python","railway_gateway.py"])
try:
    for i in range(90):
        if p.poll() is not None: raise RuntimeError("Ollama exited")
        try:
            with urllib.request.urlopen("http://127.0.0.1:11434/api/tags",timeout=2) as r: break
        except Exception: time.sleep(1)
    else: raise RuntimeError("Ollama did not start")
    subprocess.run(["ollama","pull",model],check=True,timeout=1200)
    config=Path("config.json")
    data=json.loads(config.read_text()) if config.exists() else {}
    data.setdefault("llm",{}).update({"backend":"lmstudio","lmstudio_url":"http://127.0.0.1:11434/v1/chat/completions","model":model})
    data.setdefault("monitor",{}).update({"enabled":True,"tray":False})
    config.write_text(json.dumps(data,indent=2))
    print("Model installed; launching original Luna",flush=True)
    raise SystemExit(subprocess.call(["python","main.py","--web"]))
finally:
    gateway.terminate()
    voice.terminate()
    p.terminate()

"""Cloud startup configuration; original Luna application is unchanged."""
import json, os, sys
from pathlib import Path

key = os.environ.get("OPENAI_API_KEY", "").strip()
if not key:
    sys.exit("OPENAI_API_KEY is missing. Set it as a Railway secret variable.")
model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
# Original Luna supports reading credentials from this private file.
secret_dir = Path.home() / ".config" / "ai-voice"
secret_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
secret_file = secret_dir / "llm.json"
fd = os.open(secret_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as handle:
    json.dump({"api_key": key}, handle)
secret_file.chmod(0o600)
# Do not print credentials or persist them in the repository.
config = Path("config.json")
data = json.loads(config.read_text()) if config.exists() else {}
data.setdefault("llm", {}).update({
    "backend": "lmstudio",
    "lmstudio_url": "https://api.openai.com/v1/chat/completions",
    "model": model,
    "api_key": ""
})
data.setdefault("generation", {}).update({"reasoning": "", "max_tokens": 1500})
data.setdefault("monitor", {}).update({"enabled": True, "tray": False})
config.write_text(json.dumps(data, indent=2))
print("Starting original Luna with OpenAI model:", model, flush=True)
os.execv(sys.executable, [sys.executable, "main.py", "--web"])

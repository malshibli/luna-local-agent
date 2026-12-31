# LUNA Dragon V3.0 native fan laboratory

Cloud demo: https://luna-original-production.up.railway.app/demo/portrait/dragon.html?fan=1&native=sim
The simulator reuses upstream fan.js GPU polar transcoding, packs JPEG into 20,480-byte frames and decodes them in-browser with P56 geometry. It is not a physical fan and does not verify network timing or firmware.

## Physical fan
Use a computer on the same trusted Wi-Fi as your Holoscope-compatible fan. Install Python 3.10+ and Git. Clone this branch:
```sh
git clone -b railway-dragon-v3 https://github.com/malshibli/luna-local-agent.git
cd luna-local-agent
python dragon_fan_bridge.py --fan-ip 192.168.4.1
```
Use the actual private IPv4 address of your fan (192.168.4.1 is only an example). Open http://127.0.0.1:8788/ on that computer. The bridge accepts only that fan address on TCP 6666 and sends targeted UDP discovery on 8988. Allow TCP 6666 on your trusted private network if required; do not forward ports to the internet. The HTTP interface listens only on loopback. Keep the tab visible. The local bridge sends conversation and speech requests to the public Railway demo; it does not need a paid API key. Stop the bridge with Ctrl+C.
The upstream source describes P56 as tested by its developer; other JPEG geometries are experimental for this project. Legacy polar formats are blocked by the bridge until verified. Frame brightness, orientation and mirror are image transforms, not motor/LED hardware settings. Actual hardware brightness is read from the fan when reported; no unsupported hardware command is sent. Do not operate an unenclosed spinning fan near people.

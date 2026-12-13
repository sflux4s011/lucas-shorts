import os, subprocess
from kokoro_onnx import Kokoro
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
os.makedirs(D, exist_ok=True)
for f in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin"):
    p = os.path.join(D, f)
    if not os.path.exists(p): subprocess.run(["curl", "-sSL", "-o", p, URL + f], check=True)
k = Kokoro(os.path.join(D, "kokoro-v1.0.int8.onnx"), os.path.join(D, "voices-v1.0.bin"))
def say(text, voice="af_heart", speed=1.05):
    return k.create(text, voice=voice, speed=speed, lang="en-us")

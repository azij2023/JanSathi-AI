"""Explicit Windows x64 setup. Download only pinned artifacts, never user input."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from urllib.request import urlopen

TARGET = Path.home()/".cache"/"jansathi-speech"/"vosk-b"
FILES = {
    "vosk-0.3.45-py3-none-win_amd64.whl":"6994ddc68556c7e5730c3b6f6bad13320e3519b13ce3ed2aa25a86724e7c10ac",
    "cffi-1.17.1-cp311-cp311-win_amd64.whl":"caaf0640ef5f5517f49bc275eca1406b0ffa6aa184892812030f04c2abf589a0",
    "pycparser-2.22-py3-none-any.whl":"c3702b6d3dd8c7abc1afa565d7e63d53a1d0bd86cdc24edd75470f4de499cfcc",
    "srt-3.5.3.tar.gz":"4884315043a4f0740fd1f878ed6caa376ac06d70e135f306a6dc44632eed0cc0",
    "vosk-model-small-hi-0.22.zip":"7c50a10866889f0ac21d912c20537a055a597ed09fc1d3e5bcd798f9f0017e48",
}


def download(name):
    if name.endswith(".zip"):
        url = "https://alphacephei.com/vosk/models/"+name
    else:
        package, version = name.removesuffix(".tar.gz").split("-")[:2]
        with urlopen(f"https://pypi.org/pypi/{package}/{version}/json",timeout=30) as r:
            url = next(f["url"] for f in json.load(r)["urls"] if f["filename"]==name)
    with urlopen(url,timeout=60) as response:
        return response.read(60_000_000)


def main():
    if sys.platform!="win32" or sys.version_info[:2]!=(3,11):
        raise SystemExit("Requires Windows x64 and Python 3.11")
    TARGET.mkdir(exist_ok=True,parents=True)
    for name,digest in FILES.items():
        path = TARGET/name
        data = path.read_bytes() if path.exists() else download(name)
        if sha256(data).hexdigest()!=digest:
            raise ValueError("Checksum mismatch for "+name)
        if not path.exists():
            path.write_bytes(data)
    # Extract just the standalone subtitle module without running setup.py.
    with tarfile.open(TARGET/"srt-3.5.3.tar.gz") as archive:
        source = archive.extractfile("srt-3.5.3/srt.py").read()
    if not (TARGET/"srt.py").exists():
        (TARGET/"srt.py").write_bytes(source)
    if not (TARGET/"lib").exists():
        subprocess.run([sys.executable,"-m","pip","install","--no-index","--no-deps","--target",str(TARGET/"lib"),
                        *[str(TARGET/f) for f in FILES if f.endswith(".whl")]],check=True)
    print("Verified five local assets. Run the offline Vosk evaluation to unpack the model.")


if __name__=="__main__":
    main()

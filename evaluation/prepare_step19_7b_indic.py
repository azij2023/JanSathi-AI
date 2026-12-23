"""Download gated snapshots using the local Hugging Face login. Never log credentials or URLs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import logging
import os
from pathlib import Path
import sys
import json
import shutil
import tarfile
import time
import warnings

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.voice.indic_assets import SNAPSHOTS, directory, NEMO


def install(model):
    from huggingface_hub import hf_hub_download, model_info
    name, revision = SNAPSHOTS[model]
    repo = "ai4bharat/" + name
    target = directory(model)
    marker = target / (revision + ".verified")
    marker.unlink(missing_ok=True)
    info = model_info(repo, revision=revision, token=True, files_metadata=True)

    def fetch(file):
        for attempt in range(4):
            try:
                path = Path(hf_hub_download(repo, file.rfilename, revision=revision, token=True,
                                            local_dir=target, force_download=attempt > 0))
                if path.stat().st_size != file.size:
                    raise ValueError("size mismatch")
                if file.lfs:
                    with path.open("rb") as stream:
                        digest = hashlib.file_digest(stream, "sha256").hexdigest()
                    if digest != file.lfs.sha256:
                        raise ValueError("digest mismatch")
                else:
                    header = f"blob {file.size}\0".encode()
                    if hashlib.sha1(header + path.read_bytes()).hexdigest() != file.blob_id:
                        raise ValueError("blob mismatch")
                return file.size
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)

    with ThreadPoolExecutor(6) as pool:
        total = sum(pool.map(fetch, info.siblings))
    if model == "indic_hi":
        import yaml
        with tarfile.open(target / NEMO) as archive:
            config = yaml.safe_load(archive.extractfile("./model_config.yaml"))
            start = config["joint"]["language_keys"].index("hi") * 256
            vocab = config["joint"]["vocabulary"][start:start+256]
            (target / "hi.json").write_text(json.dumps(vocab), encoding="utf8")
            with (target / "hindi.ckpt").open("wb") as stream:
                shutil.copyfileobj(archive.extractfile("./model_weights.ckpt"), stream)
    marker.touch()
    print(model, revision, len(info.siblings), total, "bytes verified", flush=True)


if __name__ == "__main__":
    os.environ.update(HF_HUB_DISABLE_TELEMETRY="1", HF_HUB_DISABLE_PROGRESS_BARS="1",
                      HF_HUB_DISABLE_XET="1", HF_HUB_DOWNLOAD_TIMEOUT="180")
    logging.disable(logging.CRITICAL)
    warnings.simplefilter("ignore")
    for model in sys.argv[1:] or SNAPSHOTS:
        try:
            install(model)
        except Exception as exc:
            code = getattr(getattr(exc, "response", None), "status_code", None)
            sys.exit(f"Installation failed ({type(exc).__name__}, HTTP {code}). Check login, access and disk.")

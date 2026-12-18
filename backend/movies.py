import os
import re
import shutil
import subprocess
from pathlib import Path

DATA_DIR = Path(os.environ.get("COUCH_DATA", "data"))
ALLOWED_EXT = {".mp4", ".m4v", ".webm", ".mkv"}
MIME = {
    ".mp4": "video/mp4",
    ".m4v": "video/mp4",
    ".webm": "video/webm",
    ".mkv": "video/x-matroska",
}
CHUNK = 4 * 1024 * 1024


def room_dir(code):
    d = DATA_DIR / "movies" / code.lower()
    d.mkdir(parents=True, exist_ok=True)
    return d


def sanitize(name):
    name = Path(name).name
    name = re.sub(r"[^\w.\- ]+", "_", name)[:120]
    return name.strip() or "movie"


def list_movies(code):
    d = room_dir(code)
    out = []
    for f in sorted(d.iterdir()):
        if f.is_file() and f.suffix.lower() in ALLOWED_EXT and not f.name.startswith("."):
            out.append({"name": f.name, "size": f.stat().st_size})
    return out


def movie_path(code, name):
    p = room_dir(code) / sanitize(name)
    return p if p.is_file() else None


def content_type(name):
    return MIME.get(Path(name).suffix.lower(), "application/octet-stream")


def needs_faststart(path):
    if path.suffix.lower() not in (".mp4", ".m4v"):
        return False
    try:
        with open(path, "rb") as f:
            head = f.read(2 * 1024 * 1024)
        i_moov = head.find(b"moov")
        i_mdat = head.find(b"mdat")
        if i_moov < 0:
            return False
        return i_mdat >= 0 and i_mdat < i_moov
    except Exception:
        return False


def fix_faststart(path):
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    tmp = path.with_suffix(".fixing.mp4")
    try:
        r = subprocess.run(
            [ff, "-y", "-loglevel", "error", "-i", str(path),
             "-c", "copy", "-movflags", "+faststart", str(tmp)],
            timeout=1800,
        )
        if r.returncode == 0 and tmp.exists():
            os.replace(tmp, path)
            return True
    except Exception:
        pass
    tmp.unlink(missing_ok=True)
    return False

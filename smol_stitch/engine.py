"""The stitch engine: ZigZag (github.com/simpsoka/zigzag, Apache-2.0).

ZigZag turns shapes into real embroidery (fill with underlay, satin
columns, pull compensation, lock stitches) and traces PNG logos. We call
its command line and keep everything beginner-facing on our side.
"""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile

MACHINE = "brother-4x4-wlan"      # ZigZag's profile for the SE700
REPO = "simpsoka/zigzag"
TEAM_ID = "QH3XZ8FLRN"            # the Apple developer ID ZigZag is signed with

# setup installs only ZigZag's command-line tool here, with the fonts it
# looks for beside itself and its license files; not the 108 MB editor.
ENGINE_DIR = os.path.expanduser("~/.local/share/smol-stitch/zigzag")

CANDIDATES = [
    os.environ.get("SMOL_STITCH_ZIGZAG", ""),
    os.path.join(ENGINE_DIR, "zigzag"),
    os.path.expanduser("~/Applications/ZigZag.app/Contents/MacOS/zigzag"),
    "/Applications/ZigZag.app/Contents/MacOS/zigzag",
]


class EngineError(RuntimeError):
    pass


def find():
    for path in CANDIDATES:
        if path and os.access(path, os.X_OK):
            return path
    return shutil.which("zigzag")


def version(binary):
    out = subprocess.run([binary, "--version"], capture_output=True, text=True)
    return out.stdout.strip() or out.stderr.strip()


def convert(binary, src, outputs, fabric=None, hat=False, extra=None):
    """Run `zigzag convert`. Returns its warning lines."""
    cmd = [binary, "convert", src, "--machine", MACHINE]
    for out in outputs:
        cmd += ["-o", out]
    if fabric:
        cmd += ["--fabric", fabric]
    if hat:
        cmd.append("--hat")
    cmd += extra or []
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise EngineError((res.stderr or res.stdout).strip() or "zigzag convert failed")
    return [ln for ln in (res.stderr + res.stdout).splitlines()
            if ln.startswith(("warning:", "note:", "error:"))]


def send_wlan(binary, pes, host):
    """ZigZag's own Wi-Fi sender: our fallback if ours is refused."""
    res = subprocess.run([binary, "wlan", "send", pes, "--to", host],
                         capture_output=True, text=True)
    if res.returncode != 0:
        raise EngineError((res.stderr or res.stdout).strip())
    return res.stdout.strip()


# ---------------------------------------------------------------- install

def _fetch(url, dest=None):
    """Download with macOS's curl, which trusts the system's certificates.
    (Python from python.org has none until its Install Certificates step
    is run, so urllib fails there.)"""
    cmd = ["/usr/bin/curl", "-fsSL", "--retry", "2", "-A", "smol-stitch",
           "-H", "Accept: application/vnd.github+json", url]
    if dest:
        cmd += ["-o", dest]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        raise EngineError(f"couldn't download {url}: {r.stderr.decode().strip() or 'curl failed'}")
    return r.stdout


def latest_release():
    rel = json.loads(_fetch(f"https://api.github.com/repos/{REPO}/releases/latest"))
    assets = {a["name"]: a for a in rel["assets"]}
    dmg = next((a for n, a in assets.items() if n.endswith(".dmg") and n != "ZigZag.dmg"), None)
    sums = assets.get("SHA256SUMS.txt")
    if not dmg or not sums:
        raise EngineError("the latest ZigZag release has no Mac download")
    return rel["tag_name"], dmg, sums


def _signed_by_author(path):
    """True if macOS checks the file's signature and it is ZigZag's author's."""
    req = f'=anchor apple generic and certificate leaf[subject.OU] = "{TEAM_ID}"'
    r = subprocess.run(["/usr/bin/codesign", "--verify", "--strict", "-R", req, path],
                       capture_output=True)
    return r.returncode == 0


def install(say=print):
    """Download the latest ZigZag for Mac, check its checksum and Apple
    signature, and copy just its command-line tool to ENGINE_DIR (no admin
    needed). The visual editor in the app is left out."""
    tag, dmg, sums = latest_release()
    say(f"Downloading ZigZag {tag} ({dmg['size'] / 1e6:.0f} MB) from github.com/{REPO} ...")
    tmp = tempfile.mkdtemp(prefix="smol-stitch-")
    dmg_path = os.path.join(tmp, dmg["name"])
    _fetch(dmg["browser_download_url"], dmg_path)
    expected = {line.split()[1]: line.split()[0]
                for line in _fetch(sums["browser_download_url"]).decode().splitlines()
                if line.strip()}
    h = hashlib.sha256()
    with open(dmg_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    if expected.get(dmg["name"]) != h.hexdigest():
        shutil.rmtree(tmp, ignore_errors=True)
        raise EngineError("the download's checksum doesn't match the release; not installing")
    say("Checksum matches. Opening the disk image ...")
    mount = os.path.join(tmp, "mnt")
    subprocess.run(["/usr/bin/hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint",
                    mount, dmg_path], check=True, capture_output=True)
    staging = ENGINE_DIR + ".new"
    try:
        app = os.path.join(mount, "ZigZag.app")
        check = subprocess.run(["/usr/sbin/spctl", "-a", "-vv", app], capture_output=True, text=True)
        if "accepted" not in (check.stdout + check.stderr):
            raise EngineError("macOS didn't accept ZigZag's signature; not installing")
        shutil.rmtree(staging, ignore_errors=True)
        os.makedirs(staging)
        contents = os.path.join(app, "Contents")
        subprocess.run(["/usr/bin/ditto", os.path.join(contents, "MacOS", "zigzag"),
                        os.path.join(staging, "zigzag")], check=True)
        for name in ("fonts", "LICENSE", "NOTICE"):
            src = os.path.join(contents, "Resources", name)
            if os.path.exists(src):
                subprocess.run(["/usr/bin/ditto", src, os.path.join(staging, name)], check=True)
    finally:
        subprocess.run(["/usr/bin/hdiutil", "detach", mount], capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
    if not _signed_by_author(os.path.join(staging, "zigzag")):
        shutil.rmtree(staging, ignore_errors=True)
        raise EngineError("the zigzag tool isn't signed by ZigZag's author; not installing")
    shutil.rmtree(ENGINE_DIR, ignore_errors=True)
    os.rename(staging, ENGINE_DIR)
    say(f"Installed ZigZag {tag}'s command-line tool (no editor) to {ENGINE_DIR.replace(os.path.expanduser('~'), '~')}")
    return find()

"""Send a design to a Brother SE700 over Wi-Fi from a Mac.

Brother's own way is Design Database Transfer, a Windows-only app. The
machine side is a small HTTPS server, and others have documented what that
app sends (credits in NOTICE). This is our own implementation of it:

- HTTPS on port 443, self-signed certificate, no pairing or password.
  Firmware differs: an SE700 on firmware 1.72 (tested 2026-11-30) takes
  only ECDHE-RSA ciphers, which Python allows by default; other projects
  report machines that take only static RSA, which Python refuses. So we
  allow both for this one local connection, and fall back to the system
  `curl` if Python's TLS library still refuses.
- An idle machine's Wi-Fi sleeps and can take about 20 s to answer the
  first knock; `wake` keeps knocking before giving up. Once it answers,
  its first requests can still drop, so `wake_and_ask` keeps asking.
- GET /info: JSON with the machine's name, sewing field and APIs.
- POST /sewing/sewing.cgi, req_appstate=2: memory status (XML).
- POST /sewing/sewing.cgi, req_appstate=3, multipart with the file:
  the design lands in the machine's Wi-Fi pocket.

The machine only answers requests whose User-Agent is Brother's app, so we
send that. Nothing here deletes files on the machine.
"""

import concurrent.futures as cf
import http.client
import ipaddress
import json
import os
import re
import secrets
import socket
import ssl
import subprocess
import tempfile
import time

UA = "Design Database Transfer"
APP_ID = "23"
SEWING = "/sewing/sewing.cgi"
FORMATS = {".pes", ".phc", ".dst", ".pen"}   # what the SE700 reads

SCHEME = os.environ.get("SMOL_STITCH_SCHEME", "https")    # "http" only for tests
PORT = int(os.environ.get("SMOL_STITCH_PORT", "443" if SCHEME == "https" else "80"))


class MachineError(RuntimeError):
    pass


class Unreachable(MachineError):
    """Nothing usable answered: the connection dropped or timed out."""


def _tls_context():
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE          # self-signed, on your own network
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2   # the machine speaks TLS 1.2
    try:
        ctx.set_ciphers("ALL:@SECLEVEL=0")   # ECDHE, and static RSA for older firmware
    except ssl.SSLError:
        ctx.set_ciphers("ALL")
    return ctx


def _python_request(ip, method, path, body, headers, timeout):
    if SCHEME == "http":
        conn = http.client.HTTPConnection(ip, PORT, timeout=timeout)
    else:
        conn = http.client.HTTPSConnection(ip, PORT, timeout=timeout, context=_tls_context())
    try:
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        return resp.status, resp.read()
    finally:
        conn.close()


def _curl_request(ip, method, path, body, headers, timeout):
    """Same request through /usr/bin/curl, whose TLS library still speaks
    static RSA on every macOS version."""
    url = f"{SCHEME}://{ip}:{PORT}{path}"
    cmd = ["/usr/bin/curl", "-sk", "--max-time", str(int(timeout)), "-X", method,
           "-o", "-", "-w", "\n%{http_code}", "-H", "Expect:"]
    for k, v in headers.items():
        cmd += ["-H", f"{k}: {v}"]
    tmp = None
    if body is not None:
        tmp = tempfile.NamedTemporaryFile(delete=False)
        tmp.write(body)
        tmp.close()
        cmd += ["--data-binary", f"@{tmp.name}"]
    cmd.append(url)
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=timeout + 5).stdout
    finally:
        if tmp:
            os.unlink(tmp.name)
    data, _, code = out.rpartition(b"\n")
    if not code.strip().isdigit() or code.strip() == b"000":
        raise Unreachable(f"couldn't reach {ip}")
    return int(code), data


def request(ip, method, path, body=None, headers=None, timeout=10):
    h = {"User-Agent": UA, "Accept-Language": "1046", "Cache-Control": "no-cache"}
    h.update(headers or {})
    try:
        return _python_request(ip, method, path, body, h, timeout)
    except (ssl.SSLError, ConnectionResetError):
        if SCHEME != "https":
            raise
        return _curl_request(ip, method, path, body, h, timeout)


def info(ip, timeout=5):
    status, data = request(ip, "GET", "/info", timeout=timeout)
    if status != 200:
        raise MachineError(f"{ip} answered HTTP {status} to /info: not a Brother machine?")
    try:
        return json.loads(data)
    except ValueError:
        raise MachineError(f"{ip} didn't answer like a Brother machine")


def takes_designs(machine_info):
    return "pedxml" in (machine_info.get("apis") or {})


def field_mm(machine_info):
    f = machine_info.get("features") or {}
    w, h = f.get("embwidth"), f.get("embheight")
    return (w / 10.0, h / 10.0) if w and h else None


def _tag(xml, name):
    m = re.search(rf"<{name}>(.*?)</{name}>", xml, re.S)
    return m.group(1).strip() if m else None


def status(ip):
    body = f"req_sessionid=0&req_appid={APP_ID}&req_appver=1.2.0&req_appstate=2"
    code, data = request(ip, "POST", SEWING, body=body.encode(),
                         headers={"Content-Type": "application/x-www-form-urlencoded"})
    xml = data.decode("utf-8", "replace")
    err = _tag(xml, "error_code")
    if code != 200 or err is None:
        raise MachineError(f"machine status failed (HTTP {code})")
    if err != "0":
        raise MachineError(f"machine refused the status request (error {err})")
    return {
        "total": int(_tag(xml, "upload_size") or 0),
        "free": int(_tag(xml, "upload_freesize") or 0),
        "files": re.findall(r"<file_name>(.*?)</file_name>", xml),
    }


def upload_body(filename, design, boundary=None):
    """The multipart body, byte for byte as Brother's app sends it (the
    firmware wants its unusual header spacing)."""
    boundary = boundary or "-" * 27 + secrets.token_hex(6)
    params = f"req_sessionid=0&req_appid={APP_ID}&req_appver=100&req_appstate=3"
    crlf = b"\r\n"
    body = b"".join([
        b"--", boundary.encode(), crlf,
        b'Content-Disposition:form-data;name="req_parameter";filename="req_parameter"', crlf,
        b"Content-Type:application/x-www-form-urlencoded", crlf, crlf,
        params.encode(), crlf,
        b"--", boundary.encode(), crlf,
        b'Content-Disposition:form-data;name="myfile";filename="', filename.encode(), b'"', crlf,
        b"Content-Type:application/octet-stream", crlf, crlf,
        design, crlf,
        b"--", boundary.encode(), b"--", crlf,
    ])
    return boundary, body


def send(ip, path):
    ext = os.path.splitext(path)[1].lower()
    if ext not in FORMATS:
        raise MachineError(f"{ext} isn't a format the SE700 reads ({', '.join(sorted(FORMATS))})")
    with open(path, "rb") as f:
        design = f.read()
    free = status(ip)["free"]
    if free and len(design) > free:
        raise MachineError(f"the design is {len(design):,} bytes but the machine's Wi-Fi "
                           f"pocket has {free:,} free. Turn the machine off and on to empty it.")
    name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(path))
    boundary, body = upload_body(name, design)
    code, data = request(ip, "POST", SEWING, body=body, timeout=60, headers={
        "Content-Type": f"multipart/form-data;boundary={boundary}",
        "Content-Length": str(len(body)),
        "Accept-Encoding": "gzip,deflate",
        "Connection": "Keep-Alive",
    })
    if code not in (200, 204):
        raise MachineError(f"the machine refused the design (HTTP {code})")
    return len(design)


# ---------------------------------------------------------------- finding it

def _local_networks():
    out = subprocess.run(["/sbin/ifconfig"], capture_output=True, text=True).stdout
    nets = set()
    for ip in re.findall(r"inet (\d+\.\d+\.\d+\.\d+)", out):
        a = ipaddress.ip_address(ip)
        if a.is_private and not a.is_loopback and not a.is_link_local:
            nets.add(ipaddress.ip_network(f"{ip}/24", strict=False))
    return sorted(nets)


# An idle SE700's Wi-Fi sleeps: measured on a real one, the first contact
# went unanswered for about 20 s, then it answered in under a second.
WAKE_SECONDS = 35


def wake(ip, seconds=WAKE_SECONDS):
    """Knock on the machine's port until it answers. True once it does;
    False if nothing listens there (refused) or it stays asleep."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((ip, PORT), timeout=min(4, max(0.5, deadline - time.monotonic()))):
                return True
        except ConnectionRefusedError:
            return False                      # awake, but not a machine
        except OSError:
            time.sleep(0.5)                   # asleep or slow: knock again
    return False


def wake_and_ask(ip, seconds=WAKE_SECONDS):
    """Wake the machine and return its /info, or None if it never woke.

    A waking SE700 (measured 2026-12-02) accepts the connection a few
    seconds before its web server answers: the first requests drop. So
    keep asking for at least 15 s after it wakes before giving up.
    """
    start = time.monotonic()
    if not wake(ip, seconds):
        return None
    deadline = max(start + seconds, time.monotonic() + 15)
    while True:
        try:
            return info(ip, timeout=8)
        except (Unreachable, OSError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(1)


def _probe(ip, connect_timeout=1.5):
    try:
        with socket.create_connection((ip, PORT), timeout=connect_timeout):
            pass
        return _ask(ip)
    except Exception:
        return None


def _ask(ip):
    try:
        i = info(ip, timeout=8)
        return (ip, i) if takes_designs(i) else None
    except Exception:
        return None


def _neighbors(nets):
    """Addresses this Mac has seen on its networks lately (the ARP cache):
    every device actually present, asleep or not."""
    out = subprocess.run(["/usr/sbin/arp", "-an"], capture_output=True, text=True).stdout
    seen = set()
    for ip, mac in re.findall(r"\((\d+\.\d+\.\d+\.\d+)\) at ([0-9a-f:]+)", out):
        a = ipaddress.ip_address(ip)
        if any(a in n for n in nets) and mac != "ff:ff:ff:ff:ff:ff":
            seen.add(ip)
    return sorted(seen)


def find(wake_seconds=WAKE_SECONDS):
    """[(ip, info)] for every Brother Wi-Fi machine on this Mac's networks.

    Brother's app finds machines the same way: it asks each address. There
    is no announcement to listen for. A quick pass asks every address (and
    so wakes sleeping Wi-Fi devices); if that finds nothing, the devices
    present on the network are knocked on until they wake.
    """
    nets = _local_networks()
    hosts = [str(h) for n in nets for h in n.hosts()]
    with cf.ThreadPoolExecutor(64) as pool:
        hits = [hit for hit in pool.map(_probe, hosts) if hit]
    if hits:
        return hits
    present = _neighbors(nets)
    if not present:
        return []

    def woken(ip):
        try:
            i = wake_and_ask(ip, wake_seconds)
        except Exception:
            return None
        return (ip, i) if i and takes_designs(i) else None

    with cf.ThreadPoolExecutor(len(present)) as pool:
        return [hit for hit in pool.map(woken, present) if hit]

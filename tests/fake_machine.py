"""A stand-in for the SE700's Wi-Fi side, for tests.

Serves /info and /sewing/sewing.cgi like the machine, over HTTPS limited to
TLS 1.2 with static-RSA ciphers (the strictest case other projects report;
SE700 firmware 1.72 takes ECDHE instead), with a self-signed
certificate. Records each upload so tests can compare bytes. Set `groggy`
to hang up on that many connections first, like a machine still waking.
"""

import json
import os
import re
import ssl
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

INFO = {
    "name": "Test SE700", "model": 99, "version": "1.00", "serial": "X0",
    "features": {"embwidth": 1000, "embheight": 1000, "postsize": 1048576},
    "apis": {"pedxml": {"version": 1}},
}
STATUS_XML = ("<?xml version=\"1.0\"?><respose_info><error_code>0</error_code>"
              "<upload_size>1048576</upload_size><upload_freesize>{free}</upload_freesize>"
              "<file_list><file_name>32770.PES</file_name></file_list></respose_info>")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def handle(self):
        if self.server.groggy > 0:            # still waking: hang up unanswered
            self.server.groggy -= 1
            return
        super().handle()

    def _reply(self, code, body=b"", ctype="text/xml"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("User-Agent") != "Design Database Transfer":
            return self._reply(403)
        if self.path == "/info":
            return self._reply(200, json.dumps(INFO).encode(), "application/json")
        self._reply(404)

    def do_POST(self):
        if self.headers.get("User-Agent") != "Design Database Transfer":
            return self._reply(403)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if b"req_appstate=2" in body:
            return self._reply(200, STATUS_XML.format(free=self.server.free).encode())
        if b"req_appstate=3" in body:
            m = re.search(rb'name="myfile";filename="([^"]+)"\r\n'
                          rb"Content-Type:application/octet-stream\r\n\r\n(.*)\r\n--",
                          body, re.S)
            if not m:
                return self._reply(500)
            self.server.uploads.append((m.group(1).decode(), m.group(2)))
            return self._reply(204)
        self._reply(500)


def start(free=900000, tls=True):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    srv.free, srv.uploads, srv.groggy = free, [], 0
    if tls:
        d = tempfile.mkdtemp()
        key, crt = os.path.join(d, "k.pem"), os.path.join(d, "c.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-keyout", key, "-out", crt, "-days", "1", "-subj", "/CN=se700"],
                       check=True, capture_output=True)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.maximum_version = ssl.TLSVersion.TLSv1_2
        ctx.set_ciphers("AES128-SHA256:AES256-SHA256:AES128-SHA:@SECLEVEL=0")  # static RSA only
        ctx.load_cert_chain(crt, key)
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

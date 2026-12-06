# -*- coding: utf-8 -*-
"""BorgUIClient verifies TLS and has no switch to turn it off.

A local HTTPS server with a self-signed certificate stands in for borg-ui.
The client refuses it, then accepts it once that certificate is in the
trust store (SSL_CERT_FILE), which is how a private CA is trusted.
"""

import datetime
import json
import ssl
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

# Importing the sibling test module sets up the fake ansible_collections
# namespace and exposes the real client classes.
from .test_borg_ui_client import BorgUIClient, client_mod


@pytest.fixture(scope="module")
def https(tmp_path_factory):
    x509 = pytest.importorskip("cryptography.x509")
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.oid.NameOID.COMMON_NAME, "localhost")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder().subject_name(name).issuer_name(name)
        .public_key(key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=1))
        .not_valid_after(now + datetime.timedelta(days=1))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]), critical=False)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    d = tmp_path_factory.mktemp("pki")
    (d / "cert.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (d / "key.pem").write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            return

        def do_GET(self):
            body = json.dumps({"ok": True}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = HTTPServer(("127.0.0.1", 0), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(str(d / "cert.pem"), str(d / "key.pem"))
    server.socket = ctx.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield "https://localhost:{0}".format(server.server_address[1]), str(d / "cert.pem")
    server.shutdown()


def _client(url):
    return BorgUIClient(base_url=url, token="t", timeout=5)


def test_untrusted_certificate_is_refused(https, monkeypatch):
    url, _ = https
    monkeypatch.delenv("SSL_CERT_FILE", raising=False)
    with pytest.raises(client_mod.BorgUIClientError) as exc:
        _client(url).get("/api/ping")
    assert "certificate" in str(exc.value).lower() or "ssl" in str(exc.value).lower()


def test_trusted_certificate_is_accepted(https, monkeypatch):
    url, cert = https
    monkeypatch.setenv("SSL_CERT_FILE", cert)
    monkeypatch.setattr(urllib.request, "_opener", None)  # drop any cached default context
    assert _client(url).get("/api/ping") == {"ok": True}


def test_no_insecure_option_exists():
    with pytest.raises(TypeError):
        BorgUIClient(base_url="https://x", token="t", insecure=True)

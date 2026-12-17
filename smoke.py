"""Offline integration test. Run from the repo root after mvn package."""
import http.cookiejar
import json
import os
import socket
import subprocess
import threading
import time
import urllib.request
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


SERVER_PORT = free_port()
CLIENT_PORT = free_port()
BASE = f"http://127.0.0.1:{CLIENT_PORT}"
calls = []


class ModelStub(BaseHTTPRequestHandler):
    """Issue a real tool call on the first turn, then return a fixed answer."""

    def do_POST(self):
        if self.headers.get("Transfer-Encoding", "").lower() == "chunked":
            body = bytearray()
            while size := int(self.rfile.readline().split(b";")[0], 16):
                body.extend(self.rfile.read(size))
                self.rfile.readline()
            self.rfile.readline()
        else:
            body = self.rfile.read(int(self.headers["Content-Length"]))
        request = json.loads(body)
        calls.append(request)
        message = {"role": "assistant", "content": "done"}
        finish = "stop"
        if len(calls) == 1:
            finish = "tool_calls"
            message = {"role": "assistant", "tool_calls": [{
                "id": "call_1", "type": "function",
                "function": {"name": "getCompanyByName",
                             "arguments": json.dumps({"companyName": "OCP"})}
            }]}
        body = json.dumps({"id": "stub", "object": "chat.completion", "created": 1,
                           "model": "stub", "choices": [{"index": 0, "message": message,
                                                        "finish_reason": finish}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@contextmanager
def app(module, port, *options):
    jar, = Path(module, "target").glob("*.jar")
    if module == "mcp-clit":
        options = (*options, f"--spring.ai.mcp.client.sse.connections.company.url=http://127.0.0.1:{SERVER_PORT}")
    proc = subprocess.Popen(["java", "-jar", str(jar), f"--server.port={port}", *options],
                            env={**os.environ, "OPENAI_API_KEY": "offline-test"})
    try:
        for _ in range(240):
            if proc.poll() is not None:
                raise RuntimeError(f"{module} failed to start")
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.25)
        else:
            raise TimeoutError(module)
        yield
    finally:
        proc.terminate()
        proc.wait(timeout=15)


def check_tools():
    with urllib.request.urlopen(BASE + "/tools", timeout=15) as response:
        names = set(json.load(response))
    assert names == {"getAllCompanies", "getCompanyByName", "getStockByCompany"}, names
    for name, expected in [("getAllCompanies", "Maroc Telecom"),
                           ("getCompanyByName", "20000"), ("getStockByCompany", "OCP")]:
        args = {} if name == "getAllCompanies" else {"companyName": "OCP"}
        request = urllib.request.Request(BASE + "/tools/" + name, json.dumps(args).encode(),
                                         {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=15) as response:
            result = json.load(response)
        assert not result.get("isError") and expected in str(result["content"]), result
    print("PASS: MCP discovery and all three remote calls", flush=True)


def check_chat():
    def session():
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    first = session()
    for browser, question in [(first, "Look up OCP"), (first, "How many employees?"),
                              (session(), "Hello")]:
        request = urllib.request.Request(BASE + "/chat", question.encode(), {"Content-Type": "text/plain"})
        with browser.open(request, timeout=20) as response:
            assert response.read() == b"done"
    assert "getCompanyByName" in str(calls[0]["tools"])
    assert any(m["role"] == "tool" and "20000" in m["content"] for m in calls[1]["messages"])
    assert "Look up OCP" in str(calls[2]["messages"])
    assert "Look up OCP" not in str(calls[3]["messages"])
    print("PASS: local model stub, MCP callback, memory and separate sessions", flush=True)


if __name__ == "__main__":
    with app("mcp-server", SERVER_PORT):
        with app("mcp-clit", CLIENT_PORT):
            check_tools()
        with HTTPServer(("127.0.0.1", 0), ModelStub) as stub:
            threading.Thread(target=stub.serve_forever, daemon=True).start()
            with app("mcp-clit", CLIENT_PORT, "--spring.profiles.active=chat",
                     f"--spring.ai.openai.base-url=http://127.0.0.1:{stub.server_port}"):
                check_chat()
            stub.shutdown()

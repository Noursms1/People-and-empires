"""A headless Chrome driven over the DevTools protocol.

The page tests that only read the DOM use `--dump-dom`. The ones that need a click, a
viewport of an exact width, a measurement of where something landed, or a screenshot need a
channel to the browser: this is that channel, and nothing else. It skips (raises
unittest.SkipTest) where there is no Chrome or no websocket client, like the other DOM tests.
"""
import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest
import urllib.request

try:                                    # the DevTools channel is a websocket
    import websocket
except ImportError:                     # pragma: no cover - depends on the machine
    websocket = None


def chrome_binary():
    return (shutil.which("google-chrome") or shutil.which("chromium")
            or shutil.which("chromium-browser"))


class Chrome:
    """One browser, one page, one viewport. Use as a context manager."""

    def __init__(self, width=900, height=900):
        self.binary = chrome_binary()
        if not self.binary or websocket is None:
            raise unittest.SkipTest("no headless Chrome with a DevTools channel on this machine")
        self.width, self.height = width, height
        self.profile = tempfile.mkdtemp(prefix="pe-cdp-")
        self.proc = subprocess.Popen(
            [self.binary, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
             "--remote-debugging-port=0", "--user-data-dir=%s" % self.profile,
             "--window-size=%d,%d" % (width, height), "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        self.ws = self._connect()

    def _connect(self):
        deadline = time.time() + 30
        url = None
        while time.time() < deadline and url is None:
            line = self.proc.stderr.readline()
            if not line:
                break
            match = re.search(r"DevTools listening on (ws://\S+)", line)
            if match:
                url = match.group(1)
        if url is None:
            raise unittest.SkipTest("headless Chrome did not open a DevTools channel")
        host_port = re.match(r"ws://([^/]+)", url).group(1)
        for _ in range(100):
            try:
                with urllib.request.urlopen("http://%s/json/list" % host_port, timeout=5) as r:
                    pages = json.load(r)
                break
            except Exception:
                time.sleep(0.1)
        else:
            raise unittest.SkipTest("headless Chrome listed no page")
        page = next(p for p in pages if p.get("type") == "page")
        self.ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=60)
        self.next_id = 0
        self.host_port = host_port
        self.send("Page.enable")
        self.send("Runtime.enable")
        self.send("Emulation.setDeviceMetricsOverride", width=self.width, height=self.height,
                  deviceScaleFactor=1, mobile=False)
        return self.ws

    def send(self, method, **params):
        self.next_id += 1
        self.ws.send(json.dumps({"id": self.next_id, "method": method, "params": params}))
        while True:
            message = json.loads(self.ws.recv())
            if message.get("id") == self.next_id:
                if "error" in message:
                    raise RuntimeError("%s: %s" % (method, message["error"]))
                return message.get("result", {})

    def open(self, url, wait=1.5):
        self.send("Page.navigate", url=url)
        time.sleep(wait)                 # the page fetches its payloads, then renders
        return self

    def eval(self, expression):
        result = self.send("Runtime.evaluate", expression=expression, returnByValue=True,
                           awaitPromise=True)
        if result.get("exceptionDetails"):
            raise RuntimeError(result["exceptionDetails"].get("text") or "evaluate failed")
        return result["result"].get("value")

    def wait_for(self, expression, timeout=30):
        """Poll an expression until it is truthy, then return it."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            value = self.eval(expression)
            if value:
                return value
            time.sleep(0.2)
        raise AssertionError("timed out waiting for: %s" % expression)

    def screenshot(self, path):
        data = self.send("Page.captureScreenshot", format="png")["data"]
        with open(path, "wb") as f:
            f.write(base64.b64decode(data))
        return path

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        if self.proc.stderr:
            self.proc.stderr.close()
        shutil.rmtree(self.profile, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

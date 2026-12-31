"""A headless Chrome over the DevTools protocol, with the events the capture needs.

`tests/cdp.py` is the test-scoped channel: it sends a command and reads until that
command's answer, which is all a DOM assertion needs. The capture needs something else —
the frames Chrome pushes while nobody is asking anything — so this client keeps a handler
for events and a pump that drains them. Nothing in the capture reads a frame it did not
receive from the browser.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request

import websocket


def chrome_binary():
    return (shutil.which("google-chrome") or shutil.which("chromium")
            or shutil.which("chromium-browser"))


class Browser:
    """One browser, one page, one viewport, and the events it sends."""

    def __init__(self, width=1440, height=900, device_scale_factor=1):
        self.binary = chrome_binary()
        if not self.binary:
            raise RuntimeError("no headless Chrome on this machine: the capture needs a browser")
        self.width, self.height = width, height
        self.dpr = device_scale_factor
        self.profile = tempfile.mkdtemp(prefix="pe-session-")
        self.proc = subprocess.Popen(
            [self.binary, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
             "--mute-audio", "--remote-debugging-port=0", "--user-data-dir=%s" % self.profile,
             "--window-size=%d,%d" % (width, height), "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        self.handlers = {}
        self.next_id = 0
        self._connect()

    # -- plumbing -------------------------------------------------------------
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
            raise RuntimeError("headless Chrome did not open a DevTools channel")
        host_port = re.match(r"ws://([^/]+)", url).group(1)
        pages = None
        for _ in range(100):
            try:
                with urllib.request.urlopen("http://%s/json/list" % host_port, timeout=5) as r:
                    pages = json.load(r)
                break
            except Exception:
                time.sleep(0.1)
        if not pages:
            raise RuntimeError("headless Chrome listed no page")
        page = next(p for p in pages if p.get("type") == "page")
        self.ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=60)
        self.send("Page.enable")
        self.send("Runtime.enable")
        self.send("Emulation.setDeviceMetricsOverride", width=self.width, height=self.height,
                  deviceScaleFactor=self.dpr, mobile=False)

    def on(self, method, handler):
        self.handlers.setdefault(method, []).append(handler)

    def _dispatch(self, message):
        method = message.get("method")
        if not method:
            return
        for handler in self.handlers.get(method, []):
            handler(message.get("params") or {})

    def send(self, method, **params):
        self.next_id += 1
        wanted = self.next_id
        self.ws.send(json.dumps({"id": wanted, "method": method, "params": params}))
        while True:
            message = json.loads(self.ws.recv())
            if message.get("id") == wanted:
                if "error" in message:
                    raise RuntimeError("%s: %s" % (method, message["error"]))
                return message.get("result", {})
            self._dispatch(message)

    def send_nowait(self, method, **params):
        self.next_id += 1
        self.ws.send(json.dumps({"id": self.next_id, "method": method, "params": params}))

    def pump(self, seconds):
        """Read whatever the browser sends for a while, dispatching events."""
        end = time.time() + seconds
        previous = self.ws.gettimeout()
        self.ws.settimeout(max(0.05, seconds))
        try:
            while time.time() < end:
                try:
                    message = json.loads(self.ws.recv())
                except websocket.WebSocketTimeoutException:
                    return
                except Exception:
                    return
                if message.get("method"):
                    self._dispatch(message)
        finally:
            self.ws.settimeout(previous)

    # -- the page -------------------------------------------------------------
    def navigate(self, url, wait=2.5):
        self.send("Page.navigate", url=url)
        time.sleep(wait)
        return self

    def eval(self, expression):
        result = self.send("Runtime.evaluate", expression=expression, returnByValue=True,
                           awaitPromise=True)
        if result.get("exceptionDetails"):
            raise RuntimeError(result["exceptionDetails"].get("text") or "evaluate failed")
        return result["result"].get("value")

    def wait_for(self, expression, timeout=30, label=None):
        deadline = time.time() + timeout
        while time.time() < deadline:
            value = self.eval(expression)
            if value:
                return value
            time.sleep(0.15)
        raise AssertionError("timed out waiting for: %s" % (label or expression))

    def screenshot(self, path):
        """The emulated viewport as one PNG, at the size the record will name.

        A plain capture takes whatever the window shows, which is smaller than the layout
        viewport the page reports. The clip is the viewport the page was given, so the
        picture and the recorded screen size are the same rectangle.
        """
        data = self.send("Page.captureScreenshot", format="png",
                         clip={"x": 0, "y": 0, "width": self.width, "height": self.height, "scale": 1},
                         captureBeyondViewport=True)["data"]
        with open(path, "wb") as handle:
            handle.write(base64.b64decode(data))
        return path

    # -- screencast -----------------------------------------------------------
    def start_screencast(self, on_frame, max_width=1100, quality=60, every_nth=1):
        """Every frame Chrome pushes, handed over with its own timestamp.

        The ack goes back immediately: Chrome stops sending while a frame is unacknowledged,
        and a stopped stream looks exactly like a quiet page.
        """
        state = {"n": 0}

        def handler(params):
            self.send_nowait("Page.screencastFrameAck", sessionId=params.get("sessionId"))
            state["n"] += 1
            if every_nth > 1 and state["n"] % every_nth:
                return
            metadata = params.get("metadata") or {}
            on_frame(state["n"], float(metadata.get("timestamp") or 0.0),
                     base64.b64decode(params.get("data") or ""))

        self.on("Page.screencastFrame", handler)
        self.send("Page.startScreencast", format="jpeg", quality=quality,
                  maxWidth=max_width, maxHeight=int(max_width * self.height / self.width),
                  everyNthFrame=1)
        return state

    def stop_screencast(self):
        self.send("Page.stopScreencast")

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

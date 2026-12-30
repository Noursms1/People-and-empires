# -*- coding: utf-8 -*-
"""Measure the settlements layer on the real page, and photograph it.

Run:  python3 tools/measure_settlements.py

It starts the game's own server (play_game.Handler), opens the real page, and at each
viewport and each zoom asks the page for its own counts: what it drew, what it left hidden
by zoom, and what fell outside the viewport. The three add up to the model's total, and a
count that did not would be a drawing bug, not a slow frame.

The numbers are a local measurement on the machine and the browser named in the file, over
the number of repetitions named in the file. They are not a promise about another machine.
"""
import hashlib
import json
import os
import platform
import statistics
import sys
import threading
import time
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import play_game  # noqa: E402
from cdp import Chrome  # noqa: E402

WIDTHS = (390, 900)
HEIGHTS = {390: 844, 900: 1000}
ZOOMS = (1.0, 2.5, 8.0)
REPS = 5
SHOTS = os.path.join(ROOT, "docs", "settlements")
OUT = os.path.join(ROOT, "data", "settlements-perf.json")


def centre(zoom):
    """Zoom 1 shows the whole world; a closer zoom centres on the player's own country."""
    if zoom <= 1.0:
        return (960.0, 480.0)
    with open(os.path.join(ROOT, "play", "centroids.json"), encoding="utf-8") as f:
        centroids = json.load(f)
    lat, lon = centroids[play_game.game_state()["player"]]
    return ((lon + 180.0) / 360.0 * 1920, (90.0 - lat) / 180.0 * 960)


def measure(browser, zoom, width, height):
    cx, cy = centre(zoom)
    runs, borders, settlements = [], [], []
    counts = None
    for _ in range(REPS):
        out = browser.eval(
            "(function(){var t0=performance.now();var c=window.peSetZoom(%s,%s,%s);"
            "var t1=performance.now();var t=window.PE_SETTLEMENTS_TIMING;"
            "return {ms:t1-t0,counts:c,timing:t};})()" % (zoom, cx, cy))
        runs.append(out["ms"])
        borders.append(out["timing"]["borders_ms"])
        settlements.append(out["timing"]["settlements_ms"])
        counts = out["counts"]
    return {"zoom": zoom, "width": width, "height": height,
            "centre": [round(cx, 2), round(cy, 2)],
            "elements": {"drawn": counts["drawn"], "hidden_by_zoom": counts["hidden_by_zoom"],
                         "outside_viewport": counts["outside_viewport"], "total": counts["total"],
                         "sum": counts["drawn"] + counts["hidden_by_zoom"] + counts["outside_viewport"]},
            "labels": {"drawn": counts["names_drawn"], "hidden_by_collision": counts["names_hidden_collision"],
                       "hidden_by_cap": counts["names_hidden_cap"], "cap": counts["max_names"],
                       "candidates": counts["name_candidates"], "focus": counts["focus"]},
            "radius_px": {k: round(v, 2) for k, v in counts["radius_px"].items()},
            "dom_markers": browser.eval("document.querySelectorAll('#pe-settlements circle').length"),
            "ms": [round(v, 2) for v in runs],
            "ms_min": round(min(runs), 2), "ms_median": round(statistics.median(runs), 2),
            "ms_max": round(max(runs), 2),
            "ms_borders": {"median": round(statistics.median(borders), 2), "max": round(max(borders), 2)},
            "ms_settlements": {"median": round(statistics.median(settlements), 2),
                               "max": round(max(settlements), 2)}}


def main():
    os.makedirs(SHOTS, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/" % port
    started = time.perf_counter()
    scenarios, browser_info, shots = [], None, []
    try:
        for width in WIDTHS:
            height = HEIGHTS[width]
            with Chrome(width, height) as browser:
                version = browser.send("Browser.getVersion")
                # The window is per scenario, not per browser: both viewports run on the
                # same build, and one window size written here would mislabel half of them.
                browser_info = {"product": version.get("product"),
                                "user_agent": version.get("userAgent"),
                                "protocol": version.get("protocolVersion")}
                browser.open(url, wait=3)
                browser.wait_for("window.PE_SETTLEMENTS_META ? 1 : 0", timeout=30)
                # The sheet takes half the page: folded, the map is the thing being looked at.
                browser.eval("(function(){var s=document.getElementById('pe-sheet');"
                             "if(s&&!s.classList.contains('pe-collapsed'))s.classList.add('pe-collapsed');"
                             "if(window.render)window.render();return 1;})()")
                for zoom in ZOOMS:
                    row = measure(browser, zoom, width, height)
                    scenarios.append(row)
                    path = os.path.join(SHOTS, "settlements-%d-z%s.png" % (width, zoom))
                    browser.screenshot(path)
                    shots.append({"path": os.path.relpath(path, ROOT),
                                  "bytes": os.path.getsize(path),
                                  "zoom": zoom, "width": width})
                    print("%4d  z%-4s drawn %3d  hidden %4d  outside %4d  sum %d  names %3d/%3d  "
                          "median %5.1f ms  max %5.1f ms  (borders %5.1f / places %5.1f)"
                          % (width, zoom, row["elements"]["drawn"], row["elements"]["hidden_by_zoom"],
                             row["elements"]["outside_viewport"], row["elements"]["sum"],
                             row["labels"]["drawn"], row["labels"]["hidden_by_collision"],
                             row["ms_median"], row["ms_max"],
                             row["ms_borders"]["median"], row["ms_settlements"]["median"]))
    finally:
        server.shutdown()
        server.server_close()
    with open(os.path.join(ROOT, "data", "settlements.json"), "rb") as f:
        model_sha = hashlib.sha256(f.read()).hexdigest()
    doc = {
        "what": "رسم طبقة المواضع على الصفحة الحقيقية — قياس محلي، مش وعد أداء عام",
        "note": "الأرقام دي على الجهاز والمتصفح المكتوبين هنا، بعدد التكرار المكتوب هنا. "
                "ms = زمن نداء الرسم جوه الصفحة (بناء العناصر + قياس التخطيط)، مش زمن الطلاء الكامل، "
                "ومش رقم هارنس: دي صفحة اللعبة الحقيقية عبر /api/settlements، والنموذج محمّل من القرص. "
                "الزمن مفصول: ms_borders هو رسم حدود الدول (شغل الخريطة)، وms_settlements هو رسم طبقة المواضع.",
        "model": "data/settlements.json",
        "model_sha256": model_sha,
        "device": {"platform": platform.platform(), "machine": platform.machine(),
                   "processor": platform.processor() or "غير معلن", "cpu_count": os.cpu_count(),
                   "python": platform.python_version()},
        "browser": browser_info,
        "reps_per_scenario": REPS,
        "zooms": list(ZOOMS),
        "scenarios": scenarios,
        "screenshots": shots,
        "wall_seconds": round(time.perf_counter() - started, 1),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print("written", os.path.relpath(OUT, ROOT), "· screenshots", len(shots))


if __name__ == "__main__":
    main()

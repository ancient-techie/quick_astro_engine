import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

from quick_astro_engine.server import _Handler, handle

Q = {
    "date": ["1990-05-01"],
    "time": ["10:30"],
    "lat": ["13.0827"],
    "lon": ["80.2707"],
    "tz": ["Asia/Kolkata"],
}


def test_handle_endpoints():
    assert json.loads(handle("/v1/health", {})[1])["status"] == "ok"
    status, body = handle("/v1/chart", Q)
    assert status == 200 and json.loads(body)["kind"] == "rasi_chart"
    status, body = handle("/v1/dasha", {**Q, "depth": ["2"]})
    assert len(json.loads(body)["data"]) == 9
    status, body = handle("/v1/panchang", {k: v for k, v in Q.items() if k != "time"})
    assert json.loads(body)["kind"] == "panchangam"
    assert handle("/nope", {})[0] == 404


def test_http_round_trip():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never via a proxy
    try:
        with opener.open(f"http://127.0.0.1:{port}/v1/health", timeout=10) as r:
            assert json.load(r)["status"] == "ok"
        try:
            opener.open(f"http://127.0.0.1:{port}/v1/chart?date=bad", timeout=10)
        except urllib.error.HTTPError as err:
            assert err.code == 400
        else:  # pragma: no cover
            raise AssertionError("expected HTTP 400")
    finally:
        httpd.shutdown()
        httpd.server_close()

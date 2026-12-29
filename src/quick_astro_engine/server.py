"""Optional local HTTP API (standard library only, offline).

    qae serve --port 8765         # binds to 127.0.0.1 by default

Endpoints (GET, query parameters as in the CLI; JSON envelope responses):

    /v1/chart      date, time, lat, lon, tz | offset [, ayanamsa, nodes, houses]
    /v1/horoscope  same as /v1/chart
    /v1/dasha      same + depth (1-5)
    /v1/panchang   date, lat, lon, tz | offset
    /v1/health

This is a convenience for local apps.  It has no authentication, so it
listens on localhost only unless told otherwise; put a real web framework
and auth in front of it before exposing it to a network.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import __version__
from .chart.birth import BirthData
from .output import to_json
from .settings import HouseSystem, NodeType, Settings
from .sidereal.ayanamsa import Ayanamsa


def _one(q: dict[str, list[str]], key: str, default: str | None = None) -> str:
    if key in q:
        return q[key][0]
    if default is None:
        raise ValueError(f"missing parameter: {key}")
    return default


def _birth(q: dict[str, list[str]]) -> BirthData:
    t = _one(q, "time")
    t = t if t.count(":") == 2 else t + ":00"
    offset = q.get("offset")
    return BirthData(
        datetime.fromisoformat(f"{_one(q, 'date')}T{t}"),
        float(_one(q, "lat")),
        float(_one(q, "lon")),
        timezone=q["tz"][0] if "tz" in q else None,
        utc_offset_hours=float(offset[0]) if offset else None,
        lmt=_one(q, "lmt", "false").lower() == "true",
    )


def _settings(q: dict[str, list[str]]) -> Settings:
    return Settings(
        ayanamsa=Ayanamsa(_one(q, "ayanamsa", Ayanamsa.LAHIRI.value)),
        node_type=NodeType(_one(q, "nodes", NodeType.MEAN.value)),
        house_system=HouseSystem(_one(q, "houses", HouseSystem.WHOLE_SIGN.value)),
    )


def handle(path: str, q: dict[str, list[str]]) -> tuple[int, str]:
    """Pure request handler (also used by tests)."""
    if path == "/v1/health":
        return 200, json.dumps({"status": "ok", "engine_version": __version__})
    if path == "/v1/chart":
        from .chart.rasi import rasi_chart

        return 200, to_json(rasi_chart(_birth(q), _settings(q)), "rasi_chart")
    if path == "/v1/horoscope":
        from .report import horoscope

        return 200, to_json(horoscope(_birth(q), _settings(q)), "horoscope")
    if path == "/v1/dasha":
        from .chart.rasi import rasi_chart
        from .dasha import vimshottari

        depth = int(_one(q, "depth", "2"))
        tl = vimshottari(rasi_chart(_birth(q), _settings(q)))

        def node(p, d):
            out = {"lord": p.lord.value, "start": p.start.isoformat(), "end": p.end.isoformat()}
            if d > 1:
                out["sub_periods"] = [node(c, d - 1) for c in p.sub_periods()]
            return out

        body = {
            "schema": "qae/1",
            "kind": "vimshottari",
            "data": [node(m, depth) for m in tl.mahadashas],
        }
        return 200, json.dumps(body)
    if path == "/v1/panchang":
        from .panchang import panchangam

        offset = q.get("offset")
        pc = panchangam(
            date.fromisoformat(_one(q, "date")),
            float(_one(q, "lat")),
            float(_one(q, "lon")),
            timezone=q["tz"][0] if "tz" in q else None,
            utc_offset_hours=float(offset[0]) if offset else None,
        )
        return 200, to_json(pc, "panchangam")
    return 404, json.dumps({"error": f"unknown endpoint {path}"})


class _Handler(BaseHTTPRequestHandler):
    server_version = f"quick_astro_engine/{__version__}"

    def do_GET(self) -> None:
        url = urlparse(self.path)
        try:
            status, body = handle(url.path, parse_qs(url.query))
        except (ValueError, KeyError) as exc:
            status, body = 400, json.dumps({"error": str(exc)})
        data = body.encode("utf-8")
        self.send_response(HTTPStatus(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    httpd = ThreadingHTTPServer((host, port), _Handler)
    print(f"quick_astro_engine API on http://{host}:{port}/v1/health (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()

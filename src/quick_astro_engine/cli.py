"""Command-line interface: ``qae <command> [options]``.

Runs fully offline.  Every command prints a readable table by default or
the versioned JSON envelope with ``--json``.

Examples::

    qae chart --date 1990-05-01 --time 10:30 --lat 13.0827 --lon 80.2707 --tz Asia/Kolkata
    qae chart ... --json > chart.json
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from datetime import datetime

from .chart.birth import BirthData
from .output import to_json
from .settings import HouseSystem, NodeType, Settings
from .sidereal.ayanamsa import Ayanamsa

Command = Callable[[argparse.Namespace], int]
COMMANDS: dict[str, tuple[str, Callable[[argparse.ArgumentParser], None], Command]] = {}


def command(name: str, help_text: str, configure: Callable[[argparse.ArgumentParser], None]):
    def register(fn: Command) -> Command:
        COMMANDS[name] = (help_text, configure, fn)
        return fn

    return register


# -- shared options -------------------------------------------------------------


def add_place(p: argparse.ArgumentParser) -> None:
    p.add_argument("--place", help='city name, e.g. "Chennai" or "Hyderabad, PK" (offline lookup)')
    p.add_argument("--lat", type=float, help="latitude, degrees north")
    p.add_argument("--lon", type=float, help="longitude, degrees east")
    p.add_argument("--elevation", type=float, default=0.0, help="metres above sea level")
    zone = p.add_mutually_exclusive_group()
    zone.add_argument("--tz", help="IANA time zone, e.g. Asia/Kolkata")
    zone.add_argument("--offset", type=float, help="fixed UTC offset in hours, e.g. 5.5")
    zone.add_argument("--lmt", action="store_true", help="local mean time from longitude")
    p.add_argument("--fold", type=int, choices=(0, 1), help="repeated DST hour: 0 first, 1 second")


def add_birth(p: argparse.ArgumentParser) -> None:
    p.add_argument("--date", required=True, help="YYYY-MM-DD (local)")
    p.add_argument("--time", required=True, help="HH:MM or HH:MM:SS (local)")
    add_place(p)


def add_settings(p: argparse.ArgumentParser) -> None:
    p.add_argument("--ayanamsa", default=Ayanamsa.LAHIRI.value, choices=[a.value for a in Ayanamsa])
    p.add_argument("--nodes", default=NodeType.MEAN.value, choices=[n.value for n in NodeType])
    p.add_argument(
        "--houses", default=HouseSystem.WHOLE_SIGN.value, choices=[h.value for h in HouseSystem]
    )
    p.add_argument("--outer", action="store_true", help="include Uranus, Neptune, Pluto")
    p.add_argument("--json", action="store_true", help="print the JSON envelope")


def resolve_place(args: argparse.Namespace) -> None:
    """Fill lat/lon/tz from --place; check that a location and zone are given."""
    if getattr(args, "place", None):
        from .places import find_place

        found = find_place(args.place, limit=1)
        if not found:
            raise ValueError(f"place not found: {args.place}")
        pl = found[0]
        args.lat = pl.latitude if args.lat is None else args.lat
        args.lon = pl.longitude if args.lon is None else args.lon
        if args.tz is None and args.offset is None and not args.lmt:
            args.tz = pl.timezone
        print(
            f"# {pl.name}, {pl.country}: {pl.latitude:.4f}, {pl.longitude:.4f}, {pl.timezone}",
            file=sys.stderr,
        )
    if args.lat is None or args.lon is None:
        raise ValueError("give --place or both --lat and --lon")
    if args.tz is None and args.offset is None and not args.lmt:
        raise ValueError("give --tz, --offset or --lmt (or a --place)")


def birth_from(args: argparse.Namespace) -> BirthData:
    resolve_place(args)
    t = args.time if args.time.count(":") == 2 else args.time + ":00"
    local = datetime.fromisoformat(f"{args.date}T{t}")
    return BirthData(
        local,
        args.lat,
        args.lon,
        timezone=args.tz,
        utc_offset_hours=args.offset,
        lmt=bool(args.lmt),
        fold=args.fold,
        elevation_m=args.elevation,
    )


def settings_from(args: argparse.Namespace) -> Settings:
    return Settings(
        ayanamsa=Ayanamsa(args.ayanamsa),
        node_type=NodeType(args.nodes),
        house_system=HouseSystem(args.houses),
        include_outer_planets=args.outer,
    )


def dms(value: float) -> str:
    d = int(value)
    m_float = (value - d) * 60
    m = int(m_float)
    s = round((m_float - m) * 60)
    if s == 60:
        m, s = m + 1, 0
    if m == 60:
        d, m = d + 1, 0
    return f"{d:2d}°{m:02d}′{s:02d}″"


# -- commands -----------------------------------------------------------------------


@command("chart", "D1 (Rasi) chart", lambda p: (add_birth(p), add_settings(p)))
def cmd_chart(args: argparse.Namespace) -> int:
    from .chart.rasi import rasi_chart

    chart = rasi_chart(birth_from(args), settings_from(args))
    if args.json:
        print(to_json(chart, "rasi_chart"))
        return 0
    print(
        f"UTC {chart.moment_utc.isoformat()}  ayanamsa {chart.ayanamsa_deg:.6f}°  ({chart.ephemeris})"
    )
    lg = chart.lagna
    print(f"{'Lagna':8s} {lg.sign:12s} {dms(lg.degree_in_sign)}  {lg.nakshatra:17s} {lg.pada}")
    for g in chart.grahas.values():
        s = g.sidereal
        flag = "R" if g.retrograde else " "
        print(
            f"{g.body.value:8s} {s.sign:12s} {dms(s.degree_in_sign)} {flag} "
            f"{s.nakshatra:17s} {s.pada}  house {g.house:2d}"
        )
    return 0


def _chart(args: argparse.Namespace):
    from .chart.rasi import rasi_chart

    return rasi_chart(birth_from(args), settings_from(args))


def _dasha_options(p: argparse.ArgumentParser) -> None:
    add_birth(p)
    add_settings(p)
    p.add_argument("--depth", type=int, default=2, choices=range(1, 6), help="levels to list")
    from .dasha import YearLength

    p.add_argument(
        "--year",
        default=YearLength.JULIAN_365_25.value,
        choices=[y.value for y in YearLength if y.name != "CUSTOM"],
        help="dasha year length",
    )


def _periods(period, depth: int) -> dict:
    node = {
        "lord": period.lord.value,
        "level": period.level,
        "start": period.start.isoformat(),
        "end": period.end.isoformat(),
    }
    if depth > 1:
        node["sub_periods"] = [_periods(p, depth - 1) for p in period.sub_periods()]
    return node


@command("dasha", "Vimshottari dasha periods", _dasha_options)
def cmd_dasha(args: argparse.Namespace) -> int:
    import json

    from .dasha import DashaSettings, YearLength, to_birth_timezone, vimshottari
    from .output import provenance

    birth = birth_from(args)
    chart = _chart(args)
    timeline = vimshottari(chart, DashaSettings(year_length=YearLength(args.year)))
    if args.json:
        doc = {
            "schema": "qae/1",
            "kind": "vimshottari",
            "provenance": provenance(chart),
            "data": {
                "year_length": args.year,
                "balance_years": float(timeline.balance_years),
                "periods": [_periods(m, args.depth) for m in timeline.mahadashas],
            },
        }
        print(json.dumps(doc, indent=2))
        return 0

    def show(period, depth: int) -> None:
        start = to_birth_timezone(period.start, birth).strftime("%Y-%m-%d %H:%M")
        end = to_birth_timezone(period.end, birth).strftime("%Y-%m-%d %H:%M")
        names = "-".join(lord.value for lord in period.lords)
        print(f"{'  ' * (period.level - 1)}{names:30s} {start}  to  {end}")
        if depth > 1:
            for child in period.sub_periods():
                show(child, depth - 1)

    print(f"Balance at birth: {float(timeline.balance_years):.4f} years ({args.year})")
    for m in timeline.mahadashas:
        show(m, args.depth)
    return 0


def _varga_options(p: argparse.ArgumentParser) -> None:
    add_birth(p)
    add_settings(p)
    p.add_argument("--division", "-d", type=int, default=9, help="e.g. 9 for D9")
    from .vargas import VargaConvention

    p.add_argument("--convention", choices=[c.value for c in VargaConvention], help="default: BPHS")


@command("varga", "Divisional chart (D2-D60)", _varga_options)
def cmd_varga(args: argparse.Namespace) -> int:
    from .vargas import VargaConvention, varga_chart

    conv = VargaConvention(args.convention) if args.convention else None
    vc = varga_chart(_chart(args), args.division, conv)
    if args.json:
        print(to_json(vc, f"varga_d{args.division}"))
        return 0
    print(f"D{vc.division} ({vc.convention.value}){'  UNVERIFIED' if vc.unverified else ''}")
    rows = [("Lagna", vc.lagna)] + [(b.value, p) for b, p in vc.grahas.items()]
    for name, p in rows:
        print(f"{name:8s} {p.sign:12s} house {p.house:2d}")
    return 0


def _birth_settings(p: argparse.ArgumentParser) -> None:
    add_birth(p)
    add_settings(p)


@command("strength", "Shadbala, Bhava Bala and Ashtakavarga", _birth_settings)
def cmd_strength(args: argparse.Namespace) -> int:
    from .strength import ashtakavarga, bhava_bala, shadbala

    birth, settings = birth_from(args), settings_from(args)
    chart = _chart(args)
    sb = shadbala(birth, settings, chart=chart)
    av = ashtakavarga(chart)
    if args.json:
        bb = bhava_bala(birth, settings, chart=chart)
        print(to_json({"shadbala": sb, "bhava_bala": bb, "ashtakavarga": av}, "strength"))
        return 0
    print(f"{'Planet':8s} {'Rupas':>7s} {'Need':>5s} {'Ratio':>6s}  Ishta  Kashta")
    for body, p in sb.planets.items():
        print(
            f"{body.value:8s} {p.total_rupas:7.2f} {p.required_rupas:5.1f} {p.ratio:6.2f} "
            f"{p.ishta_phala:6.2f} {p.kashta_phala:6.2f}"
        )
    print(
        "\nSarvashtakavarga (Aries..Pisces):",
        " ".join(f"{x:2d}" for x in av.sav),
        f"= {av.sav_total}",
    )
    return 0


def _yoga_options(p: argparse.ArgumentParser) -> None:
    _birth_settings(p)
    p.add_argument(
        "--all", action="store_true", help="include non-default and later-tradition rules"
    )


@command("yogas", "Yogas and doshas with explanations", _yoga_options)
def cmd_yogas(args: argparse.Namespace) -> int:
    from .rules import find_yogas
    from .strength import shadbala

    chart = _chart(args)
    ratios = {
        b: p.ratio
        for b, p in shadbala(birth_from(args), settings_from(args), chart=chart).planets.items()
    }
    report = find_yogas(chart, profile="all" if args.all else None, strength=ratios)
    if args.json:
        print(to_json(report, "yogas"))
        return 0
    if not report.matches:
        print("No yogas from the selected rules.")
    for m in report.matches:
        who = ", ".join(getattr(b, "value", str(b)) for b in m.participants)
        flag = "" if m.tradition.value == "classical" else f"  [{m.tradition.value}]"
        print(f"{m.name} ({m.status.value}){flag}: {who}")
        print(f"    {m.explanation}")
    return 0


@command("horoscope", "Everything: D1, vargas, dasha, strength, yogas (JSON)", _birth_settings)
def cmd_horoscope(args: argparse.Namespace) -> int:
    from .report import horoscope

    print(to_json(horoscope(birth_from(args), settings_from(args)), "horoscope"))
    return 0


def _local(dt: datetime, zone) -> str:
    return dt.astimezone(zone).strftime("%d %b %H:%M:%S")


def _panchang_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("--date", required=True, help="civil date YYYY-MM-DD")
    add_place(p)
    p.add_argument("--json", action="store_true")


@command(
    "panchang", "Panchangam for a date and place (Tamil Thirukanitha style)", _panchang_options
)
def cmd_panchang(args: argparse.Namespace) -> int:
    from datetime import date

    from .panchang import panchangam

    resolve_place(args)
    if args.lmt:
        raise ValueError("panchang needs --tz or --offset")
    pc = panchangam(
        date.fromisoformat(args.date),
        args.lat,
        args.lon,
        timezone=args.tz,
        utc_offset_hours=args.offset,
        elevation_m=args.elevation,
    )
    if args.json:
        print(to_json(pc, "panchangam"))
        return 0
    z = pc.zone
    td = pc.tamil_date
    print(
        f"{pc.date}  {pc.vara.name} ({pc.vara.tamil})  {td.month} {td.day}  {pc.samvatsara.name} year"
    )
    print(
        f"Sunrise {_local(pc.sunrise, z)}  Sunset {_local(pc.sunset, z)}  ({pc.settings.sunrise.value})"
    )
    for label, spans in (
        ("Tithi", pc.tithis),
        ("Nakshatra", pc.nakshatras),
        ("Yoga", pc.yogas),
        ("Karana", pc.karanas),
    ):
        for sp in spans:
            print(f"{label:10s} {sp.name:18s} {_local(sp.start, z)} - {_local(sp.end, z)}")
    for w in (pc.rahu_kalam, pc.yamagandam, pc.kuligai, pc.abhijit):
        print(f"{w.name:16s} {_local(w.start, z)} - {_local(w.end, z)}")
    for label, ws in (
        ("Durmuhurtam", pc.durmuhurtam),
        ("Varjyam", pc.varjyam),
        ("Amrita Kalam", pc.amrita_kalam),
    ):
        for w in ws:
            print(f"{label:16s} {_local(w.start, z)} - {_local(w.end, z)}")
    for w in pc.nalla_neram:
        print(f"{'Nalla Neram':16s} {_local(w.start, z)} - {_local(w.end, z)}")
    for y in pc.tamil_yogam:
        print(f"{y.name + ' yogam':16s} {_local(y.start, z)} - {_local(y.end, z)}  ({y.nakshatra})")
    s = pc.soolam
    if s is not None:
        when = f"  {_local(s.start, z)} - {_local(s.end, z)}" if s.start and s.end else ""
        print(f"{'Soolam':16s} {s.direction}, parigaram {s.parigaram or '-'}{when}")
    return 0


def _transit_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("--body", required=True, help="Sun, Moon, Mars, ..., Rahu, Ketu")
    p.add_argument("--from", dest="start", required=True, help="YYYY-MM-DD (UTC)")
    p.add_argument("--to", dest="end", required=True, help="YYYY-MM-DD (UTC)")
    p.add_argument("--kind", default="sign", choices=["sign", "nakshatra", "pada"])
    p.add_argument("--ayanamsa", default=Ayanamsa.LAHIRI.value, choices=[a.value for a in Ayanamsa])
    p.add_argument("--nodes", default=NodeType.MEAN.value, choices=[n.value for n in NodeType])
    p.add_argument("--json", action="store_true")


@command("ingress", "Sidereal sign / nakshatra ingress times", _transit_options)
def cmd_ingress(args: argparse.Namespace) -> int:
    from datetime import UTC

    from .constants import Body
    from .transit import IngressKind, find_ingresses

    start = datetime.fromisoformat(args.start).replace(tzinfo=UTC)
    end = datetime.fromisoformat(args.end).replace(tzinfo=UTC)
    settings = Settings(ayanamsa=Ayanamsa(args.ayanamsa), node_type=NodeType(args.nodes))
    found = find_ingresses(
        Body(args.body.capitalize()), start, end, IngressKind(args.kind), settings
    )
    if args.json:
        print(to_json(list(found), "ingresses"))
        return 0
    for ing in found:
        print(f"{ing.moment_utc.isoformat()}  {ing.body.value:8s} {ing.from_name} -> {ing.to_name}")
    return 0


def _sadesati_options(p: argparse.ArgumentParser) -> None:
    _birth_settings(p)
    p.add_argument("--from", dest="start", help="YYYY-MM-DD (default: birth)")
    p.add_argument("--to", dest="end", help="YYYY-MM-DD (default: birth + 100 years)")


@command("sadesati", "Sade Sati, Ashtama and Kantaka Shani periods", _sadesati_options)
def cmd_sadesati(args: argparse.Namespace) -> int:
    from datetime import UTC, timedelta

    from .transit import saturn_transits_for_chart

    chart = _chart(args)
    start = (
        datetime.fromisoformat(args.start).replace(tzinfo=UTC) if args.start else chart.moment_utc
    )
    end = (
        datetime.fromisoformat(args.end).replace(tzinfo=UTC)
        if args.end
        else start + timedelta(days=36525)
    )
    from .astronomy.skyfield_backend import get_backend

    be = get_backend()
    last = be._ts.tdb_jd(be.coverage_jd_tdb[1] - 1.0).utc_datetime()
    end = min(end, last)  # stay inside the ephemeris file
    rep = saturn_transits_for_chart(chart, start, end, settings_from(args), be)
    if args.json:
        print(to_json(rep, "saturn_transits"))
        return 0
    for w in rep.sade_sati:
        print(f"Sade Sati      {w.start_utc:%Y-%m-%d} to {w.end_utc:%Y-%m-%d}")
    for p in rep.ashtama:
        print(f"Ashtama Shani  {p.start_utc:%Y-%m-%d} to {p.end_utc:%Y-%m-%d}")
    return 0


def _match_options(p: argparse.ArgumentParser) -> None:
    for who in ("bride", "groom"):
        p.add_argument(f"--{who}-date", required=True)
        p.add_argument(f"--{who}-time", required=True)
        p.add_argument(f"--{who}-lat", type=float, required=True)
        p.add_argument(f"--{who}-lon", type=float, required=True)
        p.add_argument(f"--{who}-tz", required=True, help="IANA zone")
    p.add_argument("--json", action="store_true")


@command("match", "Marriage matching: Ashtakoota and Tamil 10 Porutham", _match_options)
def cmd_match(args: argparse.Namespace) -> int:
    from .chart.rasi import rasi_chart
    from .transit import ashtakoota, porutham

    charts = {}
    for who in ("bride", "groom"):
        t = getattr(args, f"{who}_time")
        t = t if t.count(":") == 2 else t + ":00"
        local = datetime.fromisoformat(f"{getattr(args, f'{who}_date')}T{t}")
        b = BirthData(
            local,
            getattr(args, f"{who}_lat"),
            getattr(args, f"{who}_lon"),
            timezone=getattr(args, f"{who}_tz"),
        )
        charts[who] = rasi_chart(b)
    ak = ashtakoota(charts["bride"], charts["groom"])
    pr = porutham(charts["bride"], charts["groom"])
    if args.json:
        print(to_json({"ashtakoota": ak, "porutham": pr}, "matching"))
        return 0
    print(f"Ashtakoota {ak.total:g} / {ak.max_total:g}")
    for k in ak.kootas:
        print(f"  {k.name:12s} {k.points:4g} / {k.max_points:g}  {k.detail}")
    print(
        f"Porutham {pr.matched_count} / {len(pr.items)} (Rajju and Vedha {'OK' if pr.essential_matched else 'NOT OK'})"
    )
    for it in pr.items:
        print(f"  {it.name:16s} {'yes' if it.matched else 'no ':3s}  {it.reason}")
    return 0


def _serve_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("--host", default="127.0.0.1", help="default: localhost only")
    p.add_argument("--port", type=int, default=8765)


@command("serve", "Local JSON HTTP API (offline, no auth; localhost by default)", _serve_options)
def cmd_serve(args: argparse.Namespace) -> int:
    from .server import serve

    serve(args.host, args.port)
    return 0


def _place_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("query")
    p.add_argument("--country", help="ISO country code, e.g. IN")
    p.add_argument("--limit", type=int, default=5)


@command("place", "Offline place lookup (GeoNames, CC BY 4.0)", _place_options)
def cmd_place(args: argparse.Namespace) -> int:
    from .places import find_place

    for pl in find_place(args.query, country=args.country, limit=args.limit):
        print(
            f"{pl.name}, {pl.country}  {pl.latitude:.4f} {pl.longitude:.4f}  {pl.timezone}  pop {pl.population}"
        )
    return 0


def _eclipse_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("--from", dest="start", required=True, help="YYYY-MM-DD (UTC)")
    p.add_argument("--to", dest="end", required=True, help="YYYY-MM-DD (UTC)")


@command("eclipses", "Solar and lunar eclipses (global)", _eclipse_options)
def cmd_eclipses(args: argparse.Namespace) -> int:
    from datetime import UTC

    from .astronomy.eclipses import lunar_eclipses, solar_eclipses

    start = datetime.fromisoformat(args.start).replace(tzinfo=UTC)
    end = datetime.fromisoformat(args.end).replace(tzinfo=UTC)
    rows = [("solar", e) for e in solar_eclipses(start, end)] + [
        ("lunar", e) for e in lunar_eclipses(start, end)
    ]
    for kind, e in sorted(rows, key=lambda r: r[1].instant):
        print(f"{e.instant:%Y-%m-%d %H:%M} UTC  {kind:5s} {e.kind.value}")
    return 0


def _choghadiya_options(p: argparse.ArgumentParser) -> None:
    p.add_argument("--date", required=True)
    add_place(p)


@command("choghadiya", "Choghadiya day and night segments", _choghadiya_options)
def cmd_choghadiya(args: argparse.Namespace) -> int:
    from datetime import date

    from .panchang.choghadiya import choghadiya

    resolve_place(args)
    ch = choghadiya(
        date.fromisoformat(args.date),
        args.lat,
        args.lon,
        timezone=args.tz,
        utc_offset_hours=args.offset,
    )
    for label, segs in (("Day", ch.day), ("Night", ch.night)):
        for sg in segs:
            print(
                f"{label:5s} {sg.name.value:6s} {sg.nature.value:8s} {sg.start.astimezone(ch.zone):%H:%M} - {sg.end.astimezone(ch.zone):%H:%M}"
            )
    return 0


# -- entry point ---------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qae", description="Offline Vedic astrology engine")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, (help_text, configure, fn) in COMMANDS.items():
        p = sub.add_parser(name, help=help_text)
        configure(p)
        p.set_defaults(func=fn)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:  # e.g. `qae ... | head`
        import os

        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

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
    p.add_argument("--lat", type=float, required=True, help="latitude, degrees north")
    p.add_argument("--lon", type=float, required=True, help="longitude, degrees east")
    p.add_argument("--elevation", type=float, default=0.0, help="metres above sea level")
    zone = p.add_mutually_exclusive_group(required=True)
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


def birth_from(args: argparse.Namespace) -> BirthData:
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


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

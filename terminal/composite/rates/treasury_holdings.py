"""Foreign Treasury positions and transactions: U.S. Treasury TIC Table 3.
Fork research extension; original Libre Terminal attribution and licence remain unchanged.
"""

from __future__ import annotations

import calendar
import csv
import datetime as dt
import io
import re

import composite as C

ROOT = "https://ticdata.treasury.gov/resource-center/data-chart-center/tic/Documents/"
CURRENT_URL = ROOT + "slt_table3.txt"
HISTORY_URL = ROOT + "slt3d_globl.csv"
CURRENT = C.src("U.S. Treasury TIC", "Table 3: monthly holdings, net U.S. sales and long-term valuation changes, USD millions", CURRENT_URL)
HISTORY = C.src("U.S. Treasury TIC", "Historical Table 3D: monthly holdings, USD millions (before 2020)", HISTORY_URL)
TTL = 12 * 3600
TOTAL = "99996"
EUROPE = "19992"
SCOPES = {
    "europe": ("Europe and global comparators", [("Europe", EUROPE), ("Japan", "Japan"), ("Mainland China", "China, Mainland")]),
    "hubs": ("European financial centres", [(n, n) for n in ("United Kingdom", "Belgium", "Ireland", "Luxembourg", "Switzerland", "Netherlands")]),
    "europe_total": ("Europe total", [("Europe", EUROPE)]),
}
METRICS = {
    "holdings": ("Total holdings", "for_treas_pos"),
    "share": ("Share of all foreign holdings", "for_treas_pos"),
    "net_sales": ("Net U.S. sales to foreigners", "for_treas_net"),
    "valuation": ("Long-term valuation change", "for_lt_treas_valchg"),
    "long_term": ("Long-term holdings", "for_lt_treas_pos"),
    "short_term": ("Short-term holdings", "for_st_treas_pos"),
}
RANGES = {"1Y": 12, "3Y": 36, "5Y": 60, "10Y": 120, "MAX": None}
POSITION_METRICS = {"holdings", "share", "long_term", "short_term"}
FIELDS = ("for_treas_pos", "for_treas_net", "for_lt_treas_pos", "for_lt_treas_net", "for_lt_treas_valchg", "for_st_treas_pos", "for_st_treas_net")
HIST_FIELDS = ("for_treas_pos", "for_lt_treas_pos", "for_st_treas_pos")


def options(spec):
    return [{"label": v[0], "value": k} for k, v in spec.items()]


def month_end(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", value):
        return None
    y, m = map(int, value.split("-"))
    if not 2011 <= y <= 9999 or not 1 <= m <= 12:
        return None
    return dt.date(y, m, calendar.monthrange(y, m)[1]).isoformat()


def parse_table(text, historical=False):
    """Read official TXT or legacy CSV rows; keep missing observations as None."""
    rows = csv.reader(io.StringIO(text.lstrip("\ufeff")), delimiter="," if historical else "\t")
    result = {}
    cols = None
    for row in rows:
        if not historical and row and row[0].strip().lower() == "country" and "for_treas_pos" in row:
            cols = {k.strip(): i for i, k in enumerate(row)}
            if not {"country", "country_code", "date", *FIELDS} <= cols.keys():
                raise C.CompositeError("TIC Table 3 column schema changed.", kind="upstream")
            continue
        if historical:
            if len(row) < 6:
                continue
            name, code, period = (v.strip() for v in row[:3])
            values = dict(zip(HIST_FIELDS, row[3:6]))
        else:
            if cols is None or len(row) <= max(cols.values()):
                continue
            name, code, period = (row[cols[k]].strip() for k in ("country", "country_code", "date"))
            values = {k: row[cols[k]] for k in FIELDS if k in cols}
        date = month_end(period)
        if not date or not code.isdigit() or not name or (historical and period >= "2020-01"):
            continue
        entry = {k: C.num(v.replace(",", "")) for k, v in values.items()}
        result.setdefault(code, {})[date] = entry
        result.setdefault(name, {})[date] = entry
    if not result.get(TOTAL) or not result.get(EUROPE):
        raise C.CompositeError("TIC table is missing the Europe or worldwide total.", kind="upstream")
    return result


def _current():
    return C.cached_disk("tic_treasury_current_v1", TTL, lambda: parse_table(C.fetch(CURRENT_URL, parse="text")))


def _history():
    return C.cached_disk("tic_treasury_history_v1", TTL, lambda: parse_table(C.fetch(HISTORY_URL, parse="text"), historical=True))


def _series(dataset, key, dates, metric):
    field = METRICS[metric][1]
    result = []
    for date in dates:
        value = dataset.get(key, {}).get(date, {}).get(field)
        if metric not in POSITION_METRICS and date < "2023-02-01":
            value = None
        if metric == "share":
            total = dataset.get(TOTAL, {}).get(date, {}).get(field)
            value = 100 * value / total if value is not None and total and total > 0 else None
        elif value is not None:
            value /= 1000
        result.append(None if value is None else round(value, 3))
    return result


def treasury_holdings(scope="europe", metric="holdings", range="MAX"):
    """Monthly holdings since 2011, transactions/valuation since Feb 2023 when available."""
    if scope not in SCOPES or metric not in METRICS or range not in RANGES:
        raise C.CompositeError("Choose a supported Treasury scope, metric and range.", kind="input", status=400)
    recent = _current()
    latest = max((d for d, v in recent[TOTAL].items() if v.get("for_treas_pos") is not None), default=None)
    if latest is None:
        raise C.CompositeError("TIC Table 3 has no worldwide holdings observations.", kind="upstream")
    months = RANGES[range]
    start = C.minus_months(dt.date.fromisoformat(latest), months - 1).replace(day=1).isoformat() if months else "2011-01-01"
    data = recent
    sources = [CURRENT]
    if metric in POSITION_METRICS and start < "2020-01-01":
        try:
            old = _history()
            data = {k: {**old.get(k, {}), **recent.get(k, {})} for k in old.keys() | recent.keys()}
            sources.append(HISTORY)
        except C.CompositeError as exc:
            C.partial_from(exc, "TIC pre-2020 history")
            C.note_partial(["TIC pre-2020 history"])
    dates = sorted(d for d in data[TOTAL] if start <= d <= latest and (metric in POSITION_METRICS or d >= "2023-02-01"))
    traces = []
    missing = []
    for label, key in SCOPES[scope][1]:
        vals = _series(data, key, dates, metric)
        if not any(v is not None for v in vals):
            missing.append(label)
        traces.append({"type": "scatter", "mode": "lines", "name": label, "x": dates, "y": vals, "connectgaps": False})
    as_of = next((d for i, d in reversed(list(enumerate(dates))) if any(t["y"][i] is not None for t in traces)), None)
    if as_of is None:
        raise C.CompositeError("No TIC observations for this selection.", kind="not_covered", status=404)
    unit = "%" if metric == "share" else "USD bn"
    layout = C._layout(len(traces) > 1)
    layout["yaxis"].update(title={"text": unit}, ticksuffix="%" if metric == "share" else "")
    layout["annotations"] = [C._note(f"TIC · monthly · through {as_of}")]
    notes = [
        "TIC reports holdings by recorded foreign residency/custody, not necessarily ultimate beneficial ownership. Europe is the published TIC regional total, not the EU.",
        "Changes in outstanding positions are not net purchases: valuation, benchmark revisions and custody changes also matter.",
        "Net sales and long-term valuation changes are available on the expanded SLT basis from February 2023; earlier values are not estimated.",
    ]
    if missing:
        notes.append("No observations for: " + ", ".join(missing))
    return {"data": traces, "layout": layout, "as_of": as_of, "sources": sources, "notes": notes,
            "status": "partial" if missing else "ok", "currency": "USD",
            "units": {metric: "pct" if metric == "share" else "usd_bn"},
            "convention": METRICS[metric][0] + " (" + unit + "); monthly, end-period positions or monthly flows",
            "controls": {"freq": "monthly", "ranges": list(RANGES), "range": range}}


def static_sources(name, params=None):
    return [CURRENT, HISTORY] if (params or {}).get("metric", "holdings") in POSITION_METRICS else [CURRENT]

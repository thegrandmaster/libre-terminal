"""Offline foreign Treasury holdings: source shape, conversions, date and missing data."""

from _common import check, check_as_of, done

import composite as C
from composite.rates import treasury_holdings as tic
import xwidgets
from dashboards.layouts import DASHBOARDS

HEADER = "country\tcountry_code\tdate\t" + "\t".join(tic.FIELDS)
CURRENT = "\n".join([HEADER,
    "Grand Total\t99996\t2026-10\t9000000\t40000\t8000000\t30000\t10000\t1000000\t10000",
    "Total Europe\t19992\t2026-10\t3600000\t20000\t3000000\t15000\t-5000\t600000\t5000",
    "Ireland\t10502\t2026-10\t300000\t-2000\t250000\t-1000\t-500\t50000\t-1000",
    "Grand Total\t99996\t2023-01\t8000000\tn.a.\t7000000\tn.a.\tn.a.\t1000000\t20000",
    "Total Europe\t19992\t2023-01\t2400000\tn.a.\t2100000\tn.a.\tn.a.\t300000\t10000",
    "Grand Total\t99996\t2020-01\t7000000\tn.a.\t6000000\tn.a.\tn.a.\t1000000\tn.a.",
    "Total Europe\t19992\t2020-01\t2100000\tn.a.\t1800000\tn.a.\tn.a.\t300000\tn.a.",
])
HISTORY = '\n'.join([
    '"Grand Total",99996,"2019-12","6,000,000","5,000,000","1,000,000"',
    '"Total Europe",19992,"2019-12","1,800,000","1,500,000","300,000"',
    '"Total Europe",19992,"2020-01","1,000,000","900,000","100,000"',
])
current, history = tic.parse_table(CURRENT), tic.parse_table(HISTORY, historical=True)
check(current["Ireland"]["2026-10-31"]["for_treas_net"] == -2000, "negative net sales retained")
check(current[tic.EUROPE]["2023-01-31"]["for_treas_net"] is None, "missing value stays null")
check("2020-01-31" not in history[tic.EUROPE], "historical overlap excluded")
check(tic.month_end("2024-02") == "2024-02-29" and tic.month_end("2024-13") is None, "calendar month ends")
saved = tic._current, tic._history
try:
    tic._current = lambda: current
    tic._history = lambda: history
    out = C.dispatch("treasury_holdings", {"scope": "europe_total", "metric": "holdings"})
    check_as_of("treasury_holdings", out, "2026-10-31")
    check(out["data"][0]["y"] == [1800, 2100, 2400, 3600], "USD millions converted to billions; current and historical stitched")
    check(len(out["sources"]) == 2, "both sources credited")
    out = C.dispatch("treasury_holdings", {"scope": "europe_total", "metric": "share"})
    check(out["data"][0]["y"] == [30, 30, 30, 40], "share denominator worldwide foreign holdings")
    out = C.dispatch("treasury_holdings", {"scope": "europe_total", "metric": "net_sales"})
    check_as_of("treasury_holdings", out, "2026-10-31", "flow")
    check(out["data"][0]["y"] == [20] and len(out["sources"]) == 1, "flows not backfilled before 2023-02")
    out = C.dispatch("treasury_holdings", {"scope": "europe_total", "metric": "valuation"})
    check(out["data"][0]["y"] == [-5], "negative valuation change in USD bn")
    out = C.dispatch("treasury_holdings", {"scope": "hubs", "metric": "holdings", "range": "1Y"})
    check(out["status"] == "partial" and out["data"][2]["y"] == [300], "missing hubs not treated as zero")
    check(len(out["sources"]) == 1, "one-year range needs no historical file")

    def denied():
        raise C.CompositeError("Historical file unavailable.", kind="upstream")

    tic._history = denied
    out = C.dispatch("treasury_holdings", {"scope": "europe_total"})
    check(out["status"] == "partial" and out["data"][0]["y"] == [2100, 2400, 3600], "history outage visibly degrades")
    try:
        C.dispatch("treasury_holdings", {"metric": "bad"})
    except C.CompositeError as exc:
        check(exc.kind == "input", "unknown metric rejected")
    else:
        check(False, "unknown metric accepted")
finally:
    tic._current, tic._history = saved

widget = xwidgets.widgets()["x_treasury_holdings"]
check(widget["endpoint"] == "/x/treasury_holdings", "native widget registration")
dashboard = next(d for d in DASHBOARDS if d["id"] == "treasury-demand")
check(len(dashboard["tabs"][0]["rows"]) == 3, "six dashboard cards registered")
check(C.provider_of(tic.CURRENT_URL) == "treasury_tic", "TIC provider throttling")
done("test_treasury_holdings")

"""
Headline card for the top of the README (outputs/figures/headline_card.png).

The numbers come from small summary tables in outputs/tables/, which are committed,
so the card can be redrawn without the raw data. Run with --refresh after a new
build to recompute those tables from flights.duckdb.

Usage (from the repo root):
  python scripts/headline_card.py --refresh   # recompute tables, then draw
  python scripts/headline_card.py             # draw from the committed tables
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"
OUT = ROOT / "outputs" / "figures" / "headline_card.png"

BG, INK, MUTED, RUST, GRAY, TRACK = "#fafaf7", "#1a1a1a", "#6b6b6b", "#c0623a", "#a3a29e", "#e6e4df"


def refresh() -> None:
    import duckdb

    con = duckdb.connect(str(ROOT / "flights.duckdb"), read_only=True)
    con.execute("SET enable_progress_bar = false")
    TABLES.mkdir(parents=True, exist_ok=True)

    # On-time share by year, January to October only so every year covers the same months.
    con.sql("""
        select d.year,
               sum(scheduled_flights) as flights,
               (sum(completed_flights) - sum(arr_delayed_15_flights)) * 100.0 / sum(scheduled_flights) as ontime_pct
        from marts.fct_route_month f join marts.dim_date d on d.date_key = f.month_date_key
        where d.month <= 10 group by 1 order by 1
    """).df().to_csv(TABLES / "ontime_by_year.csv", index=False)

    # On-time share by scheduled departure hour, latest 12 months.
    con.sql("""
        select hour, count(*) as flights,
               avg(case when not is_cancelled and not is_diverted and not is_arr_delayed_15 then 1 else 0 end) * 100 as ontime_pct
        from marts.fct_flight join marts.dim_time_of_day using (time_of_day_key)
        where date_key >= (select max(date_key) - 10000 from marts.fct_flight)
        group by hour order by hour
    """).df().to_csv(TABLES / "ontime_by_hour.csv", index=False)

    # Share of delay minutes by cause, latest year in the data (January to October).
    con.sql("""
        with t as (
            select sum(late_aircraft_delay_min) as "Late-arriving plane",
                   sum(carrier_delay_min)       as "Airline (crew, maintenance, etc.)",
                   sum(nas_delay_min)           as "Air traffic and airport congestion",
                   sum(weather_delay_min)       as "Severe weather",
                   sum(security_delay_min)      as "Security"
            from marts.fct_route_month f join marts.dim_date d on d.date_key = f.month_date_key
            where d.year = (select max(year) from marts.dim_date d2 join marts.fct_route_month f2 on d2.date_key = f2.month_date_key)
        )
        unpivot t on columns(*) into name cause value minutes
    """).df().assign(share_pct=lambda d: d.minutes * 100 / d.minutes.sum()) \
        .to_csv(TABLES / "delay_cause_share.csv", index=False)
    print("tables refreshed in", TABLES)


def draw() -> None:
    years = pd.read_csv(TABLES / "ontime_by_year.csv")
    hours = pd.read_csv(TABLES / "ontime_by_hour.csv").query("5 <= hour <= 23")
    causes = pd.read_csv(TABLES / "delay_cause_share.csv").sort_values("share_pct", ascending=False)

    first, last = years.iloc[0], years.iloc[-1]
    h5 = hours.loc[hours.hour == 5, "ontime_pct"].item()
    worst = hours.loc[hours.ontime_pct.idxmin()]
    total_flights = 51.7  # millions, Jan 2019 to Oct 2026 (data/raw/ontime/_manifest.csv)

    plt.rcParams.update({"font.family": "Inter", "text.color": INK})
    fig = plt.figure(figsize=(7.2, 9.0), dpi=200, facecolor=BG)

    def txt(x, y, s, size, color=INK, weight="normal", **kw):
        fig.text(x, y, s, fontsize=size, color=color, fontweight=weight, va="top", **kw)

    L = 0.06
    txt(L, 0.975, "U.S. flights arrive on time\nless often than before the pandemic", 20, weight="bold", linespacing=1.1)
    txt(L, 0.888, f"{total_flights} million domestic flights, January 2019 to October 2026", 10.5, MUTED)

    txt(L, 0.85, f"{last.ontime_pct:.1f}%", 44, weight="bold")
    txt(L, 0.765, f"of flights on time, Jan to Oct {int(last.year)}\n({first.ontime_pct:.1f}% in {int(first.year)})", 10.5)
    txt(0.54, 0.85, f"{h5 - worst.ontime_pct:.0f} pts", 44, weight="bold")
    pm = int(worst.hour) - 12
    article = "an" if pm in (8, 11) else "a"
    txt(0.54, 0.765, f"better on-time rate for a 5 AM departure\n({h5:.0f}%) than {article} {pm} PM one ({worst.ontime_pct:.0f}%)", 10.5)

    # Main chart: on-time rate by departure hour
    txt(L, 0.715, "Delays build up through the day", 14, weight="bold")
    txt(L, 0.69, "Share of flights on time by scheduled departure hour, last 12 months", 9.5, MUTED)
    ax = fig.add_axes([L + 0.03, 0.43, 0.86, 0.225], facecolor=BG)
    colors = [RUST if h == 5 else GRAY for h in hours.hour]
    ax.bar(hours.hour, hours.ontime_pct, width=0.72, color=colors)
    ax.set_ylim(50, 95)
    ax.set_yticks([50, 70, 90], ["50%", "70%", "90%"])
    ax.set_xticks([5, 8, 11, 14, 17, 20, 23], ["5 AM", "8 AM", "11 AM", "2 PM", "5 PM", "8 PM", "11 PM"])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK)
    ax.tick_params(colors=MUTED, length=0, labelsize=9)
    ax.yaxis.grid(True, color=TRACK, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.annotate(f"{h5:.0f}%", (5, h5), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9, fontweight="bold")
    ax.annotate(f"{worst.ontime_pct:.0f}%", (worst.hour, worst.ontime_pct), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9, color=MUTED)

    # Ranked bars: what the delay minutes are blamed on
    txt(L, 0.37, "Most delay is passed down from an earlier flight", 14, weight="bold")
    txt(L, 0.345, f"Share of delay minutes by reported cause, Jan to Oct {int(last.year)}", 9.5, MUTED)
    top, step, W = 0.305, 0.046, 0.88
    for i, r in enumerate(causes.itertuples()):
        y = top - i * step
        txt(L, y, r.cause, 10)
        fig.text(L + W, y, f"{r.share_pct:.0f}%" if r.share_pct >= 1 else "<1%", fontsize=10, color=MUTED, ha="right", va="top")
        fig.patches.append(plt.Rectangle((L, y - 0.033), W, 0.012, transform=fig.transFigure, color=TRACK, zorder=1))
        fig.patches.append(plt.Rectangle((L, y - 0.033), W * r.share_pct / 100, 0.012, transform=fig.transFigure,
                                         color=RUST if i == 0 else GRAY, zorder=2))

    txt(L, 0.068, "On time = arrived within 15 minutes of schedule; cancelled and diverted flights count as not on time.\n"
                  "Causes are reported only for flights 15+ minutes late. Hours are local time at the departure airport.\n"
                  "Source: Bureau of Transportation Statistics, Reporting Carrier On-Time Performance. Chart: Percy Thomas.",
        7.2, MUTED, linespacing=1.35)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, facecolor=BG)
    print("saved", OUT)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--refresh", action="store_true")
    if p.parse_args().refresh:
        refresh()
    draw()

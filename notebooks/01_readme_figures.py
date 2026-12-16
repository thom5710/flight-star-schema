"""Charts for the README. Reads the marts in flights.duckdb; run from the repo root."""

from pathlib import Path

import duckdb
import matplotlib.pyplot as plt

BLUE, TEXT, MUTED, GRID = "#257de0", "#191919", "#666666", "#e5e5e5"
OUT = Path("outputs/figures")
OUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect("flights.duckdb", read_only=True)
con.execute("SET enable_progress_bar = false")


def style(ax, title, subtitle):
    ax.set_title(title, loc="left", fontsize=14, color=TEXT, pad=26, fontweight="bold")
    ax.text(0, 1.035, subtitle, transform=ax.transAxes, fontsize=10, color=MUTED)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


# 1. On-time rate by scheduled departure hour, latest 12 months
hours = con.sql("""
    select hour,
           avg(case when not is_cancelled and not is_diverted and not is_arr_delayed_15 then 1 else 0 end) * 100 as pct,
           count(*) as n
    from marts.fct_flight join marts.dim_time_of_day using (time_of_day_key)
    where date_key >= (select max(date_key) - 10000 from marts.fct_flight)
      and hour between 5 and 23
    group by hour order by hour
""").df()
fig, ax = plt.subplots(figsize=(9, 4.6), dpi=200)
ax.bar(hours["hour"], hours["pct"], width=0.7, color=BLUE)
ax.set_ylim(50, 95)
ax.set_xticks(hours["hour"], [f"{h % 12 or 12} {'AM' if h < 12 else 'PM'}" if h % 2 == 1 else "" for h in hours["hour"]])
ax.set_ylabel("% of scheduled flights on time", color=MUTED)
first, worst = hours.iloc[0], hours.loc[hours["pct"].idxmin()]
ax.annotate(f"{first.pct:.0f}%", (first.hour, first.pct), xytext=(0, 4), textcoords="offset points", ha="center", color=TEXT)
ax.annotate(f"{worst.pct:.0f}%", (worst.hour, worst.pct), xytext=(0, 4), textcoords="offset points", ha="center", color=TEXT)
style(ax, "Book the first flight of the day",
      "On-time rate by scheduled departure hour (5 AM to 11 PM local), Nov 2025 to Oct 2026")
fig.tight_layout()
fig.savefig(OUT / "ontime_by_hour.png")

# 2. On-time rate by year, January to October so every year is comparable
years = con.sql("""
    select d.year,
           (sum(completed_flights) - sum(arr_delayed_15_flights)) * 100.0 / sum(scheduled_flights) as pct
    from marts.fct_route_month f join marts.dim_date d on d.date_key = f.month_date_key
    where d.month <= 10 group by 1 order by 1
""").df()
fig, ax = plt.subplots(figsize=(9, 4.6), dpi=200)
ax.plot(years["year"], years["pct"], color=BLUE, linewidth=2, marker="o", markersize=7)
ax.set_ylim(70, 86)
ax.set_xticks(years["year"])
ax.set_ylabel("% of scheduled flights on time", color=MUTED)
for _, r in years.iterrows():
    ax.annotate(f"{r.pct:.1f}%", (r.year, r.pct), xytext=(0, 11), textcoords="offset points", ha="center", color=TEXT, fontsize=9)
style(ax, "On-time performance is below 2019 and still slipping",
      "Share of scheduled flights arriving on time, January to October of each year")
fig.tight_layout()
fig.savefig(OUT / "ontime_by_year.png")
print("saved", list(OUT.glob("*.png")))

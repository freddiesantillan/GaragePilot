"""Compare event totals with daily rates across complete synthetic months."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

m = pd.read_csv("data/processed/monthly_kpis.csv").sort_values("month")
m.index = pd.PeriodIndex(m.month, freq="M")
if len(m) != 12 or not m.index.equals(pd.period_range(m.index[0], periods=12, freq="M")):
    raise ValueError("Expected 12 consecutive full months.")
if m.total_events.isna().any() or (m.total_events < 0).any():
    raise ValueError("Invalid event count")

# The simulator covers every day of each month, including weekends.
m["daily"] = m.total_events / m.index.days_in_month
m["growth"] = m.total_events.pct_change() * 100
m["daily_growth"] = m.daily.pct_change() * 100
print(m[["total_events","daily","growth","daily_growth"]].round(2))
peak = m.daily.idxmax()
swing = (m.daily_growth - m.growth).abs().idxmax()
bg, ink, muted = "#0a0b0d", "#f7f5ef", "#b1b8c2"
plt.rcParams.update({"font.family":"DejaVu Serif","text.color":ink})
fig = plt.figure(figsize=(12,6.6), facecolor=bg)
def caption(y,text,size,color=ink):
    fig.text(.065,y,text,fontsize=size,color=color)
caption(.927,"GARAGEPILOT    /    SIMULATED DATA                  "+m.index[0].strftime("%b %Y")+"  –  "+m.index[-1].strftime("%b %Y"),11,muted)
caption(.825,f"{peak.strftime('%B')} averaged {m.daily[peak]:.1f} events per day",25)
caption(.755,f"{m.total_events.sum():,} events across ten garages   /   Full-year average of {m.total_events.sum()/sum(m.index.days_in_month):.1f} per day",13)
for field,y,heading,fmt in [('total_events',.48,'Monthly events',',.0f'),('daily',.205,'Events per day','.1f')]:
    ax=fig.add_axes([.19,y,.77,.19],facecolor=bg)
    fig.text(.036,y+.08,heading,fontsize=12)
    colors=[ink if n==m[field].max() else '#8394a8' for n in m[field]]
    bars=ax.bar(range(len(m)),m[field],color=colors,width=.64)
    ax.bar_label(bars,labels=[format(n,fmt) for n in m[field]],padding=4,fontsize=10,color=ink)
    ax.set(ylim=(0,m[field].max()*1.28),xlim=(-.5,11.5),yticks=[],xticks=range(len(m)),xticklabels=m.index.strftime("%b"))
    ax.tick_params(colors=muted,length=0,pad=6)
    ax.spines[:].set_visible(False)
caption(.086,f"{swing.strftime('%B')} vs. {(swing-1).strftime('%B')}     /     Total events {m.growth[swing]:+.2f}%      ·      Events per day {m.daily_growth[swing]:+.2f}%",13)
caption(.035,"Use monthly totals to estimate volume. Use daily averages to compare months of different lengths.",10,muted)
Path("docs").mkdir(exist_ok=True)
fig.savefig("docs/activity.png",dpi=165)

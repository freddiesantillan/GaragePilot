"""Run from the GaragePilot project root after transform_events.py."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

m = pd.read_csv("data/processed/monthly_kpis.csv").sort_values("month")
months = pd.PeriodIndex(m.month, freq="M")
if len(m) != 12 or not months.equals(pd.period_range(months[0], periods=12, freq="M")):
    raise ValueError("Expected 12 consecutive months")
if not (m.manual_openings + m.automated_openings).equals(m.total_openings):
    raise ValueError("Opening counts do not reconcile")
if (m.total_openings <= 0).any() or (m.total_openings % 2).any():
    raise ValueError("Check opening pairs in this synthetic run")

# Specific to the paired-trip generator. Every trip has a manual exit
# opening and a return opening. Never apply this inference to live data.
auto = m.automated_openings
returns = m.total_openings // 2
if (auto > returns).any():
    raise ValueError("More automated openings than return trips")
all_share = auto / m.total_openings
return_share = auto / returns
print(f"{m.total_events.sum():,} events | {auto.sum():,} automated openings")
print(f"All openings {auto.sum()/m.total_openings.sum():.2%}")
print(f"Return openings {auto.sum()/returns.sum():.2%}")

bg, white, muted, silver = "#0a0b0d", "#f7f5ef", "#b1b8c2", "#97acc2"
plt.rcParams.update({"font.family":"DejaVu Serif","text.color":white})
fig = plt.figure(figsize=(12,6.6),facecolor=bg)
def title(y,text,size,color=white):
    fig.text(.065,y,text,fontsize=size,color=color)
title(.925,"GARAGEPILOT     /     SIMULATED DATA                                   "+months[0].strftime("%b %Y")+"  –  "+months[-1].strftime("%b %Y"),11,muted)
title(.825,"How often did the garage open automatically?",24)
title(.758,f"Across ten simulated garages, {auto.sum():,} of {returns.sum():,} returns were automated ({auto.sum()/returns.sum():.1%}).",13)
ax = fig.add_axes([.092,.205,.71,.485],facecolor=bg)
ax.set(ylim=(0,1),xlim=(-.1,11.1),xticks=range(12),xticklabels=months.strftime("%b"))
ax.yaxis.set_major_formatter(PercentFormatter(1,0))
ax.tick_params(colors=muted,length=0,pad=10,labelsize=11)
ax.spines[:].set_visible(False)
ax.grid(axis="y",color="#2c3036")
for vals,name,color,style in [(return_share,"Return openings",white,"-"),(all_share,"All openings",silver,"--")]:
    ax.plot(range(12),vals,color=color,ls=style,lw=2,marker="o",ms=5)
    ax.annotate(f"{vals.iloc[-1]:.1%}\n{name}",(11,vals.iloc[-1]),xytext=(16,0),textcoords="offset points",va="center",color=color,fontsize=11)
title(.077,"Each simulated trip starts with a manual opening. Only the return can be automated.",11)
title(.036,"The generator increases automation probability over time. This chart checks that assumption.",10,muted)
out=Path("docs/automation.png")
out.parent.mkdir(exist_ok=True)
fig.savefig(out,dpi=165)

"""Rebuild the figure from the stored accuracy and threshold sweep."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from prepare import ROOT
from engine import read

folder = ROOT/"results"
data = read(folder/"qwen/metrics.json")
curve = read(folder/"qwen/sweep.json")
installed = {f.name for f in font_manager.fontManager.ttflist}
family = next((f for f in ("Microsoft YaHei","Noto Sans CJK SC","SimHei","PingFang SC","SimSun") if f in installed),"DejaVu Sans")
plt.rcParams.update({"font.family":[family],
                     "text.color":"#193A39","axes.labelcolor":"#344F51",
                     "xtick.color":"#46605C","ytick.color":"#46605C","axes.spines.top":False,
                     "axes.spines.right":False,"axes.spines.left":False,"axes.spines.bottom":False})
fig,(a,b)=plt.subplots(1,2,figsize=(12.8,4.75),gridspec_kw={"wspace":.23})
fig.subplots_adjust(left=.065, right=.976, top=.81, bottom=.18)
for ax in [a,b]:
    ax.set_ylim(0,110)
    ax.set_yticks([0,25,50,75,100])
    ax.set_axisbelow(True)
    ax.grid(axis="y",color="#dce6e2",lw=.8)
    ax.tick_params(length=0,pad=7)
    ax.set_ylabel("准确率（%）")
for i,(group,title,c) in enumerate([("baseline","基线","#b07347"),("enhanced","优化版","#137668")]):
    cats=["单题","复合","追问","边界"]
    values=[100*data[group]["by_type"][x]["accuracy"] for x in cats]
    bars=a.bar([j + (i-.5)*.34 for j in range(4)],values,width=.31,color=c,label=title)
    a.bar_label(bars,fmt="%.1f",padding=3,fontsize=9)
    points=[r for r in curve if r["enhanced"]==bool(i)]
    b.plot([r["cutoff"] for r in points],[100*r["accuracy"] for r in points], color=c,
           marker="o",markersize=4,lw=2,label=title)
a.set_xticks(range(4),["单题 · 36","复合 · 6","追问 · 8","边界 · 10"])
b.set_xlabel("拒答阈值",labelpad=10)
b.set_xticks([0,.1,.2,.3,.4,.5,.6,.7])
a.set_title("按题型比较最终回答",loc="left",fontsize=14,fontweight="bold",pad=18)
b.set_title("抽取模式下的阈值敏感性",loc="left",fontsize=14,fontweight="bold",pad=18)
fig.legend(*a.get_legend_handles_labels(),loc="upper right",bbox_to_anchor=(.99,.995),frameon=False,ncol=2)
fig.savefig(folder/"metrics.png",dpi=160,facecolor="white")

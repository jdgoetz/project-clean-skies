"""Rebuild the original explanatory figures. Requires matplotlib.

Published numbers are transcribed in chart_data.csv; no raw flight-level
observations were downloaded or reanalyzed. The altitude profile is illustrative.
"""
from pathlib import Path
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
NAVY, TEAL, ORANGE = '#17334A', '#007E87', '#BE5C37'
INK, MUTED, LIGHT, BG = '#183446', '#526777', '#DCE7EC', '#FAFCFD'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':16,
    'text.color':INK,'axes.labelcolor':INK,'xtick.color':MUTED,
    'ytick.color':MUTED,'svg.fonttype':'none'})

def canvas(title, subtitle, size=(12,6.4)):
    fig = plt.figure(figsize=size, facecolor=BG)
    fig.text(.055,.92,title,fontsize=25,fontweight='bold',va='top')
    fig.text(.055,.845,subtitle,fontsize=16,color=MUTED,va='top')
    return fig

def save(fig, name):
    for ext in ('png','svg'):
        fig.savefig(HERE/f'{name}.{ext}',dpi=190,facecolor=BG)
    plt.close(fig)

fig=canvas('A modest altitude change can avoid a humid layer',
    'Conceptual example: 35,000 ft to 33,000 ft through one flight segment')
ax=fig.add_axes([.12,.26,.82,.49])
ax.set(xlim=(0,10),ylim=(32000,37000))
layer=FancyBboxPatch((3,34200),4,1700,boxstyle='round,pad=0.0,rounding_size=0.12',
    facecolor='#CFE2EA',edgecolor='none')
ax.add_patch(layer)
ax.plot([0,10],[35000,35000],color=ORANGE,lw=3,ls=(0,(5,4)))
ax.plot([0,1.5,2.8,7.2,8.5,10],[35000,35000,33000,33000,35000,35000],
    color=TEAL,lw=5,solid_capstyle='round')
ax.text(5,36300,'Cold, humid layer\nwhere contrails may persist',ha='center',fontsize=16)
ax.text(5,35180,'Original altitude',ha='center',color=ORANGE,fontsize=16,
    bbox=dict(facecolor='#CFE2EA',edgecolor='none',pad=2))
ax.text(5,32550,'Illustrative avoidance route',ha='center',color=TEAL,fontsize=17,fontweight='bold')
ax.set_yticks([33000,35000,37000],['33,000 ft','35,000 ft','37,000 ft'])
ax.set_xticks([])
ax.spines[['top','right','bottom']].set_visible(False)
ax.spines['left'].set_color(LIGHT)
ax.set_facecolor(BG)
fig.text(.12,.20,'Progress along the flight  →',fontsize=14,color=MUTED)
fig.text(.055,.115,'Schematic only. Conditions and feasible altitudes vary; a 2,000-foot shift is not a universal rule.',fontsize=13)
fig.text(.055,.065,'Concept source: Cambridge Aviation Impact Accelerator / CISL, 18 Nov 2026. Original illustration.',fontsize=12,color=MUTED)
save(fig,'01_altitude_schematic')

fig=canvas('A small share of flights can dominate the impact',
    'Global 2019 modeling result · the same high-impact subset in both bars',size=(12,6.3))
ax=fig.add_axes([.29,.32,.65,.40])
ax.barh([1,0],[100,100],height=.36,color=LIGHT)
ax.barh([1,0],[2.7,80],height=.36,color=TEAL)
ax.set_yticks([1,0],['Share of all flights','Share of net contrail\nenergy forcing'])
ax.tick_params(axis='y',length=0,pad=16,labelsize=16)
ax.set_xticks([0,20,40,60,80,100],['0%','20%','40%','60%','80%','100%'])
ax.set_xlim(0,102)
ax.set_ylim(-.6,1.6)
ax.tick_params(axis='x',length=0,pad=6,labelsize=13)
for spine in ax.spines.values():spine.set_visible(False)
ax.set_facecolor(BG)
ax.text(4.5,1,'2.7%',va='center',fontsize=23,fontweight='bold',color=TEAL)
ax.text(78,0,'80%',ha='right',va='center',fontsize=23,fontweight='bold',color='white')
fig.text(.055,.20,'Each bar has its own denominator. Energy forcing measures accumulated heating effect.',fontsize=13)
fig.text(.055,.145,'This is a retrospective model result, not a guaranteed forecast or measured avoidance benefit.',fontsize=13)
fig.text(.055,.065,'Source: Teoh et al. (2024), Atmospheric Chemistry and Physics · doi:10.5194/acp-24-6071-2024',fontsize=12,color=MUTED)
save(fig,'02_targeted_opportunity')

fig=canvas('A good plan still has to get flown',
    'American Airlines trial · Jan–May 2025 · reduction relative to control flights',size=(12,7.1))
ax=fig.add_axes([.31,.36,.60,.38])
vals=[11.6,62]
ax.barh([1,0],vals,height=.36,color=[NAVY,TEAL])
ax.errorbar(vals,[1,0],xerr=[[9.5,14.9],[8.7,13.3]],fmt='none',
    color=ORANGE,elinewidth=2.7,capsize=7,capthick=2.7)
ax.set_yticks([1,0],['All avoidance-eligible\nassigned flights\nn = 1,232','Followed avoidance\nplans (subgroup)\nn = 112'])
ax.tick_params(axis='y',length=0,pad=18,labelsize=16)
ax.set_xticks([0,20,40,60,80,100],['0%','20%','40%','60%','80%','100%'])
ax.set_xlim(0,100)
ax.set_ylim(-.65,1.65)
ax.tick_params(axis='x',length=0,pad=5,labelsize=14)
ax.set_facecolor(BG)
for spine in ax.spines.values():spine.set_visible(False)
ax.text(22.5,1,'11.6%',va='center',fontsize=23,fontweight='bold',color=NAVY)
ax.text(78,0,'62.0%',va='center',fontsize=23,fontweight='bold',color=TEAL)
fig.text(.31,.30,'Reduction in observed contrail rate',fontsize=15)
fig.text(.055,.225,'Metric: satellite-observed contrail distance per flight distance. Lines show 95% confidence intervals.',fontsize=12.5)
fig.text(.055,.173,'The adherence subgroup is selected, not a second randomized arm. These are not warming percentages.',fontsize=12.5)
fig.text(.055,.12,'Intervals: 2.1–20.3% (assigned group); 47.1–75.3% (adherence subgroup).',fontsize=12.5)
fig.text(.055,.055,'Source: Sankar et al. (2026), JECATS · doi:10.5194/jecats-1-6-2026 · published 19 Nov 2026',fontsize=12,color=MUTED)
save(fig,'03_trial_results')

with (HERE/'chart_data.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['figure','metric','group','value_percent','lower_95_percent','upper_95_percent','n','study_period','source'])
    w.writerow(['02','share of all flights','strongest warming subset',2.7,'','','','2019','https://doi.org/10.5194/acp-24-6071-2024'])
    w.writerow(['02','share of global annual net contrail energy forcing','same subset',80,'','','','2019','https://doi.org/10.5194/acp-24-6071-2024'])
    w.writerow(['03','observed contrail distance per flight distance reduction vs control','intent to treat',11.6,2.1,20.3,1232,'2025-01-15 to 2025-05-13','https://doi.org/10.5194/jecats-1-6-2026'])
    w.writerow(['03','observed contrail distance per flight distance reduction vs control','per protocol',62,47.1,75.3,112,'2025-01-15 to 2025-05-13','https://doi.org/10.5194/jecats-1-6-2026'])
print('Built three PNG/SVG figures and chart_data.csv')

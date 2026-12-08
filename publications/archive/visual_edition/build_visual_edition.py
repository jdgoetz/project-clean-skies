from pathlib import Path
import json, shutil, zipfile, re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT=Path(__file__).resolve().parent
IMG=ROOT/'images'
INK='#17364A'; TEAL='#00818B'; ORANGE='#BF5935'; MUTED='#526B7C'; PALE='#E1EDF1'; BG='#F7FAFC'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':INK,'axes.labelcolor':INK,'svg.fonttype':'none'})

def canvas(h=5.7):
    fig=plt.figure(figsize=(10,h),facecolor=BG)
    ax=fig.add_axes([0,0,1,1]);ax.set_xlim(0,1);ax.set_ylim(0,1);ax.axis('off')
    return fig,ax
def title(ax,kicker,headline):
    ax.text(.055,.94,kicker.upper(),fontsize=10.8,color=TEAL,weight='bold',va='top')
    ax.text(.055,.87,headline,fontsize=23,weight='bold',va='top',linespacing=1.13)
def box(ax,x,y,w,h,main,sub='',color=PALE,fs=17):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.012,rounding_size=0.018',fc=color,ec='none'))
    ax.text(x+w/2,y+h*.65 if sub else y+h/2,main,ha='center',va='center',fontsize=fs,weight='bold')
    if sub: ax.text(x+w/2,y+h*.27,sub,ha='center',va='center',fontsize=12.5,color=MUTED,linespacing=1.2)
def arrow(ax,a,b,color=TEAL):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=17,lw=2,color=color,shrinkA=3,shrinkB=4))
def save(fig,name):
    fig.savefig(IMG/(name+'.png'),dpi=180,facecolor=BG)
    fig.savefig(IMG/(name+'.svg'),facecolor=BG)
    plt.close(fig)

f,a=canvas(4.9)
title(a,'01 / The opportunity','A few flights. A large share of the impact.')
for y,val,label in [(.53,2.7,'Share of all flights'),(.24,80,'Share of net contrail energy forcing')]:
    a.text(.06,y+.12,label,fontsize=15.5,color=MUTED)
    a.add_patch(Rectangle((.06,y),.88,.075,fc=PALE,ec='none'))
    a.add_patch(Rectangle((.06,y),.88*val/100,.075,fc=TEAL,ec='none'))
    a.text(.06+.88*val/100+.016 if val<10 else .06+.88*val/100-.02,y+.0375,f'{val:g}%',fontsize=27,weight='bold',ha='left' if val<10 else 'right',va='center',color=TEAL if val<10 else 'white')
a.text(.06,.065,'Same flight subset; different denominators. Global 2019 model result.',fontsize=11,color=MUTED)
save(f,'01_target_the_impact')

f,a=canvas(5.3)
title(a,'02 / Google’s approach','Turn atmospheric data into a flight decision.')
box(a,.055,.55,.415,.18,'Machine learning','How likely is a contrail?')
box(a,.53,.55,.415,.18,'Atmospheric physics','How much warming could it cause?')
arrow(a,(.26,.55),(.40,.46));arrow(a,(.74,.55),(.60,.46))
box(a,.25,.34,.5,.12,'Combine likelihood + impact',fs=16)
arrow(a,(.5,.34),(.5,.285))
box(a,.20,.16,.6,.115,'Compare feasible flight plans',fs=17)
arrow(a,(.5,.16),(.5,.10))
a.text(.5,.065,'Check the results with satellite observations',fontsize=14,ha='center',weight='bold',color=TEAL)
save(f,'02_data_to_decision')

f,a=canvas(5.3)
title(a,'03 / The maneuver','Sometimes the useful change is altitude.')
a.add_patch(Rectangle((.37,.39),.37,.22,fc='#D4E5ED',ec='none'))
a.text(.555,.66,'Cold, humid air',ha='center',fontsize=16,weight='bold')
a.text(.555,.605,'where contrails can persist',ha='center',fontsize=12.5,color=MUTED)
a.plot([.15,.94],[.47,.47],color=ORANGE,lw=3,ls=(0,(6,4)))
a.plot([.15,.28,.35,.76,.84,.94],[.47,.47,.23,.23,.47,.47],color=TEAL,lw=5,solid_capstyle='round')
a.text(.13,.47,'35,000 ft',ha='right',va='center',fontsize=13.5)
a.text(.13,.23,'33,000 ft',ha='right',va='center',fontsize=13.5)
a.text(.56,.16,'Illustrative avoidance route',ha='center',fontsize=16,weight='bold',color=TEAL)
a.text(.06,.055,'Conceptual example. A 2,000-foot change is not a universal prescription.',fontsize=11,color=MUTED)
save(f,'03_change_the_altitude')

f,a=canvas(5.6)
title(a,'04 / The evidence','A useful plan still has to get flown.')
x0=.43;scale=.49/100
for y,v,lo,hi,label,col in [(.57,11.6,2.1,20.3,'All eligible assigned flights\nn = 1,232',INK),(.31,62,47.1,75.3,'Followed the avoidance plan\nsubgroup, n = 112',TEAL)]:
    a.text(.395,y,label,ha='right',va='center',fontsize=13.3,linespacing=1.5,color=MUTED)
    a.add_patch(Rectangle((x0,y-.044),v*scale,.088,fc=col,ec='none'))
    a.plot([x0+lo*scale,x0+hi*scale],[y,y],color=ORANGE,lw=2.5)
    for z in [lo,hi]:a.plot([x0+z*scale]*2,[y-.017,y+.017],color=ORANGE,lw=2.5)
    a.text(x0+hi*scale+.014,y,f'{v:g}%',ha='left',va='center',fontsize=22,weight='bold',color=col)
for tick in [0,25,50,75,100]:a.text(x0+tick*scale,.15,f'{tick}%',ha='center',fontsize=10.5,color=MUTED)
a.text(.675,.10,'Lower observed contrail rate vs. controls',ha='center',fontsize=11,color=MUTED)
a.text(.055,.035,'American Airlines trial, Jan–May 2025. Whiskers: 95% confidence intervals.',fontsize=10.5,color=MUTED)
save(f,'04_what_the_trial_found')

f,a=canvas(5.7)
title(a,'05 / A proposed incentive','Make the useful adjustment worth doing.')
for x,main,sub in [(.055,'Recommend','A qualifying adjustment'),(.373,'Fly','The approved plan'),(.691,'Record','The flight and fuel')]:
    box(a,x,.53,.254,.18,main,sub,fs=19)
arrow(a,(.31,.62),(.368,.62));arrow(a,(.63,.62),(.685,.62))
arrow(a,(.82,.53),(.60,.40))
box(a,.21,.24,.58,.16,'Qualifying action → annual tax credit','A bounded pilot with a public budget',fs=16)
a.text(.5,.115,'Independent evaluation: did the program reduce net warming?',ha='center',fontsize=12.3,weight='bold',color=TEAL)
a.text(.055,.045,'Policy proposal. This diagram does not describe an existing tax benefit.',fontsize=10.7,color=MUTED)
save(f,'05_make_action_worthwhile')

NASA='https://science.nasa.gov/earth/earth-observatory/the-evolution-of-a-contrail-78154/'
ACP='https://acp.copernicus.org/articles/24/6071/2024/'
GOOGLE='https://developers.google.com/contrails/v1/forecast-description'
TRIAL='https://jecats.copernicus.org/articles/1/6/2026/'
CAMBRIDGE='https://www.cisl.cam.ac.uk/news/cambridge-university-launches-first-uk-focused-policy-proposal-reducing-contrails'
REPO='https://github.com/google-research/google-research/tree/master/contrails'
DATA='https://sites.research.google/gr/contrails/public-datasets/'
BENCH='https://bench.contrails.org/'
CONTRIBUTE='https://github.com/google-research/google-research/blob/master/CONTRIBUTING.md'

article_title='We Can Do Better Than a Sky Full of Contrails'
subtitle='AI, a practical change to flight plans, and an incentive worth testing.'
intro='A sunny afternoon should not come with a milky layer of airline cloud cover. I think it is ugly. Some of those lingering trails also trap heat. The encouraging part: we can tackle this with planes already flying.'
sections=[
 {'heading':'A thin streak can become a much bigger cloud.',
  'text':'In cold, humid air, aircraft trails can persist and spread. They reflect some sunlight and trap escaping heat; their combined climate effect is warming overall. At night, there is no sunlight to reflect.',
  'images':['AtlanticOcean_tmo_2012147_lrg.png','AtlanticOcean_amo_2012147_lrg.png'],
  'caption':'Off Newfoundland, May 26, 2012: Terra at 14:35 UTC (left); Aqua nearly two hours later (right). Watch the narrow trails broaden and drift. Not an avoidance experiment.',
  'credit':'NASA / Jeff Schmaltz, LANCE MODIS Rapid Response Team, Goddard Space Flight Center.',
  'source':NASA,'alt':['Satellite view of narrow and spreading contrails off Newfoundland, observed by Terra on May 26, 2012.','The same area observed by Aqua nearly two hours later; several contrails have broadened and drifted.']},
 {'heading':'Target the flights that matter most.',
  'text':'The opportunity is concentrated. This does not mean we can identify every problem flight perfectly tomorrow. It means better targeting could make a small number of adjustments count for a lot.',
  'images':['01_target_the_impact.png'],
  'caption':'Teoh et al. (2024): 2.7% of flights accounted for 80% of modeled net contrail energy forcing in 2019. This measures accumulated heating effect, not a measured avoidance benefit.',
  'source':ACP,'alt':['Two bars show the same flight subset: 2.7 percent of flights and 80 percent of modeled global net contrail energy forcing in 2019.']},
 {'heading':'This is a seriously cool use of AI.',
  'text':'Google combines weather data, satellite observations, flight information, machine learning and atmospheric physics to help answer a useful question: where should this aircraft fly? The impressive part is turning all that data into a decision a dispatcher can use.',
  'images':['02_data_to_decision.png'],
  'caption':'Simplified from Google’s forecast documentation: machine learning estimates contrail probability; the CoCiP physics model estimates climate impact. Observations help train and evaluate the system.',
  'source':GOOGLE,'alt':['Machine learning estimates contrail probability and atmospheric physics estimates impact. Their outputs guide flight planning; satellite observations help check the results.']},
 {'heading':'The plane stays the same. The route gets smarter.',
  'text':'Sometimes avoiding the wrong layer of air takes a modest altitude change. The right adjustment depends on weather, aircraft performance and airspace. Crew and air traffic control retain authority; added fuel belongs in the climate calculation.',
  'images':['03_change_the_altitude.png'],
  'caption':'Illustration only, not an operational flight plan. Cambridge’s Aviation Impact Accelerator describes altitude changes of around 2,000 feet as one possible approach.',
  'source':CAMBRIDGE,'alt':['An illustrative route descends from 35,000 to 33,000 feet before a cold humid layer, passes below it, and climbs back afterward.']},
 {'heading':'The trials are promising. Adoption matters.',
  'text':'The larger American Airlines study shows both the opportunity and the work ahead. Getting a useful forecast into routine operations—and getting the plan flown—matters.',
  'images':['04_what_the_trial_found.png'],
  'caption':'Sankar et al. (2026). Metric: satellite-observed contrail distance per flight distance. The 62% result is a selected subgroup, not the whole program. No significant fuel difference was detected; that does not establish zero added fuel.',
  'source':TRIAL,'alt':['Observed contrail rate fell 11.6 percent in 1,232 eligible assigned flights, and 62 percent in the 112-flight subgroup that followed the plan. Confidence intervals are 2.1–20.3 and 47.1–75.3 percent respectively.']},
 {'heading':'Give airlines a reason to make the adjustment.',
  'text':'My proposal: test a targeted tax credit for qualifying avoidance actions. Use standardized records to verify the action, then independently assess whether the program delivers a net climate benefit. Keep the reward understandable, the budget bounded and the results public.',
  'images':['05_make_action_worthwhile.png'],
  'caption':'Flight records show what happened. Estimating the climate benefit also requires a comparison with what would otherwise have happened, accounting for fuel and uncertainty.',
  'source':None,'alt':['Proposed process: recommend a qualifying adjustment, fly the approved plan, record trajectory and fuel, and accumulate qualifying actions toward an annual airline tax credit. Independently evaluate net climate benefit.']}
]
end_heading='You can help build this.'
end_text='Google shares research code, demonstrations and public datasets; its repository accepts reviewed contributions. Contrails.org, a separate collaborator, runs ContrailBench to test forecasts against observations. Better models and honest evaluation can move this forward.'
closing='This will not erase aviation’s CO₂ emissions or every hazy sky. It is a practical way to address avoidable warming. And fewer aircraft trails washing out a beautiful afternoon? I will take that too.'
links=[('Google research code',REPO),('Google public datasets',DATA),('Contribution guidelines',CONTRIBUTE),('ContrailBench',BENCH)]

source_doc=ROOT.parent/'substack_source'/'Substack_Contrails.docx'
doc=Document(source_doc) if source_doc.exists() else Document()
if not source_doc.exists():
    for name,size in [('Normal',12),('Title',19),('Heading 1',15)]:
        doc.styles[name].font.name='Times New Roman';doc.styles[name].font.size=Pt(size)
    for section in doc.sections:
        section.page_width=Inches(8.5);section.page_height=Inches(11)
        section.top_margin=section.bottom_margin=section.left_margin=section.right_margin=Inches(1)
    doc.styles['Normal'].paragraph_format.line_spacing=1.1
for e in list(doc._element.body):
    if e.tag != qn('w:sectPr'):doc._element.body.remove(e)
normal=doc.styles['Normal'];normal.paragraph_format.space_after=Pt(6)
doc.styles['Heading 1'].paragraph_format.space_before=Pt(8)
doc.styles['Heading 1'].paragraph_format.space_after=Pt(5)
doc.styles['Caption'].font.name='Times New Roman';doc.styles['Caption'].font.size=Pt(9)
doc.styles['Caption'].font.bold=False
doc.styles['Caption'].font.color.rgb=RGBColor.from_string('526B7C')
doc.styles['Caption'].paragraph_format.line_spacing=1.0
doc.styles['Caption'].paragraph_format.space_after=Pt(7)

def hyperlink(p,text,url):
    h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True))
    r=OxmlElement('w:r');pr=OxmlElement('w:rPr');c=OxmlElement('w:color');c.set(qn('w:val'),'175E85');pr.append(c);u=OxmlElement('w:u');u.set(qn('w:val'),'single');pr.append(u);r.append(pr);t=OxmlElement('w:t');t.text=text;r.append(t);h.append(r);p._p.append(h)

p=doc.add_paragraph(article_title,'Title');p.paragraph_format.space_after=Pt(5)
p=doc.add_paragraph(subtitle);p.runs[0].italic=True
doc.add_paragraph(intro)
md=['# '+article_title,subtitle,intro]

for i,s in enumerate(sections):
    # Deliberate spreads: phenomenon; targeting + AI; maneuver + evidence; policy + participation.
    h=doc.add_paragraph(s['heading'],'Heading 1')
    if i in [1,3,5]:h.paragraph_format.page_break_before=True
    p=doc.add_paragraph(s['text']);p.paragraph_format.keep_with_next=True
    if len(s['images'])==2:
        table=doc.add_table(rows=1,cols=2)
        table.autofit=False
        for col in table.columns:col.width=Inches(3.25)
        for j,(im,alt) in enumerate(zip(s['images'],s['alt'])):
            p=table.cell(0,j).paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(2)
            shape=p.add_run().add_picture(str(IMG/im),width=Inches(3.0));shape._inline.docPr.set('descr',alt)
    else:
        p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(3)
        shape=p.add_run().add_picture(str(IMG/s['images'][0]),width=Inches(5.6));shape._inline.docPr.set('descr',s['alt'][0])
    cap=doc.add_paragraph(s['caption'],'Caption')
    if s.get('credit'):cap.add_run(' '+s['credit'])
    if s['source']:cap.add_run(' ');hyperlink(cap,'Source',s['source'])
    md+=['## '+s['heading'],s['text']]
    md.extend('!['+alt+'](images/'+im+')' for im,alt in zip(s['images'],s['alt']))
    md.append(s['caption']+(' '+s.get('credit',''))+(' [Source]('+s['source']+')' if s['source'] else ''))

doc.add_paragraph(end_heading,'Heading 1');doc.add_paragraph(end_text)
p=doc.add_paragraph()
for i,(label,url) in enumerate(links):
    if i:p.add_run('  /  ')
    hyperlink(p,label,url)
doc.add_paragraph(closing)
md+=['## '+end_heading,end_text,'\n'.join('- ['+label+']('+url+')' for label,url in links),closing]
doc.save(ROOT/'Substack_Contrails_Visual.docx')
(ROOT/'Substack_Contrails_Visual.md').write_text('\n\n'.join(md)+'\n')

original=1504
prose=' '.join([article_title,subtitle,intro,end_heading,end_text,closing]+[s['heading']+' '+s['text']+' '+s['caption']+' '+s.get('credit','') for s in sections])
count=len(prose.split())
(ROOT/'visual_manifest.json').write_text(json.dumps({'original_docx_words':original,'new_editorial_words_including_captions':count,'reduction_percent':round((1-count/original)*100,1),'visual_sections':sections},indent=2))
(ROOT/'chart_data.csv').write_text('figure,metric,group,value_percent,lower_95_percent,upper_95_percent,n,study_period,source\n'
    '01_target_the_impact,share of all flights,strongest warming subset,2.7,,,,2019,https://doi.org/10.5194/acp-24-6071-2024\n'
    '01_target_the_impact,share of global annual net contrail energy forcing,same subset,80,,,,2019,https://doi.org/10.5194/acp-24-6071-2024\n'
    '04_what_the_trial_found,observed contrail distance per flight distance reduction vs control,intent to treat,11.6,2.1,20.3,1232,2025-01-15 to 2025-05-13,https://doi.org/10.5194/jecats-1-6-2026\n'
    '04_what_the_trial_found,observed contrail distance per flight distance reduction vs control,per protocol,62,47.1,75.3,112,2025-01-15 to 2025-05-13,https://doi.org/10.5194/jecats-1-6-2026\n')
(ROOT/'PUBLISHING_NOTES.md').write_text('''# Publishing the visual edition

Use Substack_Contrails_Visual.docx as the editorial master and the images folder for uploads. The Markdown copy preserves links, captions, visual order and alt text. No post has been published.

## Substack

Follow the six sections in order. Place each visual immediately after its short introduction. Display the two NASA images in sequence or a side-by-side image layout; their orientation and pixels have not been edited. On a narrow screen, stacking them preserves detail. Keep captions and sources with the images. Upload the PNGs; retain SVGs as editable vector masters. Use the in-image labels and short headings to carry the skim-reading experience.

## LinkedIn and X

For a LinkedIn document carousel, adapt the six visual sections into individual slides and use the opening and ending as the accompanying post. For an X thread, give each section one post and attach its visual; link the full article and contribution resources at the end. The supplied files are article assets, not a platform-validated carousel or ready-length X thread.

## Sources and interpretation

The concentration chart uses the 2019 result (2.7% / 80%), rather than mixing it with the paper’s approximately 2% result for 2019–2021. The trial uses observed contrail rate, not measured temperature change. Its adherence subgroup is not a second randomized arm. Error bars preserve the reported 95% confidence intervals. The altitude illustration is conceptual. The tax-credit graphic is a policy proposal. Google’s workflow is a simplified original diagram, not an official Google graphic.

NASA images: https://science.nasa.gov/earth/earth-observatory/the-evolution-of-a-contrail-78154/
Credit: NASA / Jeff Schmaltz, LANCE MODIS Rapid Response Team, Goddard Space Flight Center.
NASA use guidance: https://www.nasa.gov/nasa-brand-center/images-and-media/
The images illustrate cloud evolution, not a successful intervention. NASA attribution does not imply endorsement.

Figure sources, alt text and captions are in visual_manifest.json. Data for the quantitative graphics is in chart_data.csv. build_visual_edition.py recreates the five original graphics and document using Python, matplotlib and python-docx. Keep the two NASA PNGs in images. The original JPEGs are also supplied; the PNG conversion preserves their decoded pixels. If the original Substack source file is present in the parent workspace’s substack_source folder, the builder preserves its styles; otherwise it uses equivalent basic document styles. It is an editorial build script, not a scientific modeling package.
''')
print(json.dumps({'original_words':original,'new_words_including_captions':count,'reduction_percent':round((1-count/original)*100,1),'docx':str(ROOT/'Substack_Contrails_Visual.docx'),'images':len(doc.inline_shapes)}))

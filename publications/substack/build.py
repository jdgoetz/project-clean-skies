from pathlib import Path
import base64,json,re
from html.parser import HTMLParser
from draft_tools import to_markdown,apply_markdown
ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/'assets'
sources={'CAMBRIDGE_ROADMAP':('cambridge_roadmap.png','image/png'),'FIELD':('ground_field.png','image/png'),'NASA_TERRA':('nasa_terra.jpg','image/jpeg'),'NASA_AQUA':('nasa_aqua.jpg','image/jpeg'),'GOOGLE_FORMATION':('google_contrail_formation.png','image/png'),'GOOGLE_IMPACT':('google_climate_impact.png','image/png'),'OP_SKIES':('operation_blue_skies.png','image/png')}
html=(ROOT/'article.template.html').read_text()
draft=ROOT/'Contrails_Article.md'
if not draft.exists():draft.write_text(to_markdown(html))
else:html=apply_markdown(html,draft.read_text())
for token,(name,mime) in sources.items():
    html=html.replace('@@'+token+'@@','data:'+mime+';base64,'+base64.b64encode((ASSETS/name).read_bytes()).decode())
html=html.replace('@@EDITOR_SCRIPT@@','<script>\n'+(ROOT/'editor.js').read_text()+'\n</script>')
assert not re.search(r'@@[A-Z_]+@@',html)
class Audit(HTMLParser):
 def __init__(self):super().__init__();self.images=[];self.ids=[];self.links=[];self.inline=0;self.edits=[];self.scripts=[]
 def handle_starttag(self,t,a):
  d=dict(a)
  if 'id' in d:self.ids.append(d['id'])
  if t=='img':self.images.append(d)
  if t=='a':self.links.append(d.get('href',''))
  if t=='svg':self.inline+=1
  if 'data-copy' in d:self.edits.append(d['data-copy'])
  if t=='script' and 'src' in d:self.scripts.append(d['src'])
a=Audit();a.feed(html)
assert len(a.ids)==len(set(a.ids))
assert len(a.images)==8 and all('alt' in x for x in a.images)
assert all(x['src'].startswith('data:') for x in a.images if 'src' in x)
assert all(x[1:] in a.ids for x in a.links if x.startswith('#'))
assert len(a.edits)==len(set(a.edits))==76
assert not a.scripts
(ROOT/'dist').mkdir(exist_ok=True)
(ROOT/'dist/index.html').write_text(html)
(ROOT/'Contrails_Substack_Preview.html').write_text(html)
info={'unique_image_assets':len(sources),'inline_svg_figures_and_icons':a.inline,'unique_ids':len(a.ids),'editable_text_blocks':len(a.edits),'html_bytes':len(html.encode()),'external_dependencies':0,'scientific_sources':[x for x in a.links if x.startswith('https://')],'photo_edits':'Only second supplied ground photograph retained, with original bytes and proportions.','visual_sources':'Two original Google Research explanatory graphics; supplied Operation Blue Skies illustration. Cropped Cambridge policy roadmap. No generated cloud artwork or route diagrams in this edition.','editing':'Live Markdown editor; browser autosave; import/export text; download edited self-contained HTML.'}
(ROOT/'BUILD_INFO.json').write_text(json.dumps(info,indent=2))
print(json.dumps({'bytes':len(html.encode()),'text_blocks':len(a.edits),'file':str(ROOT/'Contrails_Substack_Preview.html')}))

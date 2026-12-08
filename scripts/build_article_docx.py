from pathlib import Path
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
ROOT=Path(__file__).resolve().parents[1]
doc=Document();sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1)
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2']:
 s=doc.styles[name];s.font.name='Times New Roman';s.font.color.rgb=RGBColor(0,0,0)
 for key in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
  fonts=s.element.xpath('./w:rPr/w:rFonts')
  if fonts:fonts[0].attrib.pop(qn('w:'+key),None)
doc.styles['Normal'].font.size=Pt(12)
doc.styles['Normal'].paragraph_format.line_spacing=1.1
doc.styles['Normal'].paragraph_format.space_after=Pt(6)
doc.styles['Title'].font.size=Pt(19)
doc.styles['Heading 1'].font.size=Pt(15)
doc.styles['Heading 1'].paragraph_format.space_before=Pt(12)
doc.styles['Heading 1'].paragraph_format.space_after=Pt(6)
for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):border.set(qn('w:val'),'nil')
def add_link(p,text,url):
 h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
 r=OxmlElement('w:r');props=OxmlElement('w:rPr');c=OxmlElement('w:color');c.set(qn('w:val'),'175E85');props.append(c)
 u=OxmlElement('w:u');u.set(qn('w:val'),'single');props.append(u);r.append(props)
 t=OxmlElement('w:t');t.text=text;r.append(t);h.append(r);p._p.append(h)
def text_with_links(p,text):
 pos=0
 for m in re.finditer(r'\[([^\]]+)\]\((https?://[^\s)]+)\)',text):
  p.add_run(text[pos:m.start()]);add_link(p,m.group(1),m.group(2));pos=m.end()
 p.add_run(text[pos:])
for block in (ROOT/'article/Substack_Contrails.md').read_text().split('\n\n'):
 block=block.strip()
 if not block:continue
 if block.startswith('# '):doc.add_paragraph(block[2:],'Title')
 elif block.startswith('## '):doc.add_paragraph(block[3:],'Heading 1')
 elif block.startswith('*') and block.endswith('*'):
  p=doc.add_paragraph();p.add_run(block[1:-1]).italic=True
 else:text_with_links(doc.add_paragraph(),block)
f=sec.footer.paragraphs[0];f.alignment=1
r=f.add_run();field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');r._r.addnext(field)
doc.core_properties.title='We Can Do Better Than a Sky Full of Contrails'
doc.core_properties.author='Joshua Goetz'
out=ROOT/'article/Substack_Contrails.docx';doc.save(out)
print(out)

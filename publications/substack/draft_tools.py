from html.parser import HTMLParser
from html import escape
import re

class MarkupToText(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.parts=[];self.links=[]
    def handle_data(self,data):self.parts.append(data)
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='br':self.parts.append('\n')
        elif tag in ('strong','b'):self.parts.append('**')
        elif tag in ('em','i'):self.parts.append('*')
        elif tag=='code':self.parts.append('`')
        elif tag=='a':self.parts.append('[');self.links.append(attrs.get('href',''))
    def handle_endtag(self,tag):
        if tag in ('strong','b'):self.parts.append('**')
        elif tag in ('em','i'):self.parts.append('*')
        elif tag=='code':self.parts.append('`')
        elif tag=='a':self.parts.append(']('+self.links.pop()+')')

def inline_md(text):
    pattern=r'\[([^\]]+)\]\(([^\s)]+)\)|\*\*([^*]+)\*\*|\*([^*\n]+)\*|`([^`]+)`'
    out=[];last=0
    for m in re.finditer(pattern,text):
        out.append(escape(text[last:m.start()]).replace('\n','<br>'))
        if m[1] is not None:
            out.append('<a href="'+escape(m[2],quote=True)+'">'+inline_md(m[1])+'</a>' if re.match(r'^(https?://|#)',m[2],re.I) else escape(m[0]))
        elif m[3] is not None:out.append('<strong>'+escape(m[3])+'</strong>')
        elif m[4] is not None:out.append('<em>'+escape(m[4])+'</em>')
        else:out.append('<code>'+escape(m[5])+'</code>')
        last=m.end()
    out.append(escape(text[last:]).replace('\n','<br>'))
    return ''.join(out)

BLOCK_RE=r'<(p|h1|h2|h3|figcaption|blockquote|a|span) data-copy="(text-\d+)"([^>]*)>(.*?)</\1>'

def to_markdown(html):
    out=['<!-- Editable article. Keep each text marker; it anchors that passage around the images and charts. -->']
    for m in re.finditer(BLOCK_RE,html,re.S):
        parser=MarkupToText();parser.feed(m[4]);text=''.join(parser.parts).strip()
        heading='#'*int(m[1][1])+' ' if m[1].startswith('h') else ''
        out.append('<!-- text: '+m[2]+' -->\n'+heading+text)
    return '\n\n'.join(out)+'\n'

def apply_markdown(html,text):
    expected={m[2]:m[1] for m in re.finditer(BLOCK_RE,html,re.S)}
    entries=re.findall(r'<!--\s*text:\s*([^\s]+)\s*-->\s*([\s\S]*?)(?=<!--\s*text:|$)',text)
    keys=[k for k,v in entries]
    if len(keys)!=len(set(keys)):raise ValueError('Duplicate text marker')
    if set(keys)!=set(expected):raise ValueError('Text markers differ from template: '+str(set(keys)^set(expected)))
    values={k:inline_md(re.sub(r'^#{1,3}\s+','',v.strip()) if expected[k].startswith('h') else v.strip()) for k,v in entries}
    return re.sub(BLOCK_RE,lambda m:'<'+m[1]+' data-copy="'+m[2]+'"'+m[3]+'>'+values[m[2]]+'</'+m[1]+'>',html,flags=re.S)

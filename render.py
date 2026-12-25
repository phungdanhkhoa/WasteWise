from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor as color
from pathlib import Path
from xml.sax.saxutils import escape
import pypdfium2 as pdf
from PIL import Image
for font,suffix in [('A',''),('B',' Bold')]:
 fm.registerFont(TTFont(font,'/System/Library/Fonts/Supplemental/Arial'+suffix+'.ttf'))
ink='#182F43'
teal='#00665F'
def label(x,y,t,n=10,f='A',c=ink,center=False):
 canvas.setFillColor(color(c))
 canvas.setFont(f,n)
 (canvas.drawCentredString if center else canvas.drawString)(x,y,t)
def diagram(y):
 canvas.saveState()
 canvas.translate(46,y-170)
 canvas.setStrokeColor(color(ink))
 for j,(x,w,txt) in enumerate([(0,130,'I    Grouped images'),(161,170,'YOLO26m • out of fold'),(362,141,'Match at IoU ≥ 0.50')]):
  canvas.rect(x,131,w,27)
  label(x+w/2,141,txt,10,'B',ink,True)
  if j<2:
   canvas.line(x+w,144,x+w+31,144)
   canvas.line(x+w+26,147,x+w+31,144)
   canvas.line(x+w+26,141,x+w+31,144)
 canvas.line(433,131,433,126)
 canvas.line(433,126,66,126)
 canvas.line(66,126,66,93)
 label(0,103,'II',11,'B')
 canvas.rect(0,56,132,37)
 label(66,78,'A   GT baseline',10,'B',ink,True)
 label(66,64,'ConvNeXt-Tiny',9,'A',ink,True)
 canvas.line(132,74,159,74)
 canvas.line(159,37,159,107)
 for j,t in enumerate(['B   GT only','C   GT / real DET','D   GT / simulation']):
  h=107-35*j
  canvas.line(159,h,183,h)
  canvas.rect(183,h-13,139,26)
  label(252,h-3,t,10,'B',ink,True)
  canvas.line(322,h,365,h)
 canvas.rect(365,24,138,96)
 for j,t in enumerate(['Paired evaluation','Same object IDs','GT and DET views','C − B and C − D']):
  label(434,100-18*j,t,10,'B' if not j else 'A',ink,True)
 label(0,5,'Figure 1. A is also evaluated without continuation. All three continuations start from the same A.',9)
 canvas.restoreState()
def para(t,n,font='A',c=ink):
 return Paragraph(escape(t),ParagraphStyle('p',fontName=font,fontSize=n,leading=n*1.32,textColor=color(c)))
def page(p,n,draw):
 y=769
 for t in p.replace('\n|','\n|').strip().split('\n'):
  if not t:continue
  if t.startswith('|'):
   if not tab:tab.append([])
   tab[0].append(t.strip('|').split('|'))
   continue
  if tab:
   data=tab.pop()
   cols=len(data[0])
   widths={2:[110,393],3:[98,228,177],4:[110,122,163,108],9:[85]+[52.25]*8,10:[93,37,41,43,49,44,58,39,49,50]}[cols]
   if 'Mục'==data[0][0]:widths=[79,424]
   if 'Evidence' in data[0][0]:widths=[205,298]
   u=min(n-.45,9.2 if cols>5 else 10.2)
   obj=Table([[para(v,u,'B' if not j or not k else 'A','#FFFFFF' if not j else ink) for k,v in enumerate(row)] for j,row in enumerate(data)],colWidths=widths)
   obj.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),color(ink)),('ROWBACKGROUNDS',(0,1),(-1,-1),[color('#EAF2F3'),color('#F5F8F9')]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
   y-=obj.wrap(503,900)[1]+3
   if draw:obj.drawOn(canvas,46,y)
   y-=8
  if t=='@diagram':
   if draw:diagram(y)
   y-=180
   continue
  if t.startswith('# '):obj=para(t[2:],22,'B')
  elif t.startswith('## '):obj=para(t[3:],n+2,'B',teal);y-=6
  else:obj=para(t,9 if t.startswith('[') else n)
  y-=obj.wrap(503,900)[1]
  if draw:obj.drawOn(canvas,46,y)
  y-=7
 return y
for file in ['Proposal']:
 canvas=Canvas(file+'.pdf',pagesize=(595,842))
 canvas.setTitle('WasteWise  |  '+file+'  •  Milestone 1')
 pages=Path(file+'.md').read_text().split('\n---\n')
 for j,p in enumerate(pages):
  tab=[]
  n=11.7
  while page(p,n,False)<50:n-=.15
  print(file,j,round(n,2),round(page(p,n,False)))
  assert n>=8.5
  label(46,800,'WASTEWISE     /     '+('DATA AUDIT' if file=='Report' else 'PROPOSAL  V3'),10,'B',teal)
  label(451,800,'04 JAN 2027    /    M1',9,'B')
  canvas.setStrokeColor(color(teal))
  for h in [787,45]:canvas.line(46,h,549,h)
  label(46,28,'SUPERVISOR REVIEW     /     PRE-TRAINING',8.5,'B',teal)
  label(510,28,f'{j+1:02}   /   {len(pages):02}',9,'B')
  page(p,n,True)
  assert not tab
  canvas.showPage()
 canvas.save()
 d=pdf.PdfDocument(file+'.pdf')
 out=Image.new('RGB',(840,397*((len(d)+2)//3)),'#dddddd')
 for j,t in enumerate(d):out.paste(t.render(scale=.465).to_pil(),(j%3*280,j//3*397))
 out.save('/tmp/ww3'+file+'.png')

"""Vector-only anonymous schematic for the v3 protocol."""
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path

for name, filename in [('R','Arial'),('B','Arial Bold')]:
    pdfmetrics.registerFont(TTFont(name,str(Path('/System/Library/Fonts/Supplemental')/(filename+'.ttf'))))
c=canvas.Canvas('design.pdf',pagesize=(250,220),invariant=1,initialFontName='R')
c.setTitle('Training and evaluation')
c.setAuthor('')
c.setLineWidth(.65)
def label(x,y,text,bold=False):
    c.setFont('B' if bold else 'R',8.6)
    c.drawCentredString(x,y,text)
def box(x,y,w,h,text,second=None):
    c.rect(x,y,w,h)
    label(x+w/2,y+(h-6)/2+(5 if second else 0),text,True)
    if second:
        label(x+w/2,y+(h-6)/2-6,second)
def down(x,y,yy):
    c.line(x,y,x,yy)
    c.line(x-2,yy+3,x,yy)
    c.line(x+2,yy+3,x,yy)
box(1,189,118,29,'Baseline A','All eligible GT')
box(131,189,118,29,'OOF detectors','Matched GT and DET')
down(60,189,176)
down(190,189,176)
box(1,146,248,30,'Identical A weights + shared matched pool','One crop per draw, 600 updates per arm')
c.line(125,146,125,137)
c.line(31,137,218.5,137)
for i,(title,sub) in enumerate([('B: GT','GT only'),('C: Real','GT / DET'),('D: Joint','GT / donor'),('E: Random','GT / jitter')]):
    x=31+62.5*i
    down(x,137,127)
    box(x-30,95,60,32,title,sub)
    c.line(x,95,x,86)
c.line(31,86,218.5,86)
down(125,86,76)
box(1,52,248,24,'Evaluate A and all four continuations')
c.line(125,52,125,44)
c.line(60,44,190,44)
down(60,44,33)
down(190,44,33)
box(1,2,118,31,'Matched objects','Paired GT / DET, F1')
box(131,2,118,31,'Full scenes','AP50, including misses')
c.save()

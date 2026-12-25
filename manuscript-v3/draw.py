"""Vector-only anonymous schematic for the v3 protocol."""
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path

for name, filename in [('R','Arial'),('B','Arial Bold')]:
    pdfmetrics.registerFont(TTFont(name,str(Path('/System/Library/Fonts/Supplemental')/(filename+'.ttf'))))
c=canvas.Canvas('design.pdf',pagesize=(250,205),invariant=1,initialFontName='R')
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
box(1,174,118,29,'Baseline A','All eligible GT')
box(131,174,118,29,'OOF detectors','Matched GT and DET')
down(60,174,162)
down(190,174,162)
box(1,132,248,30,'Identical A weights + shared matched pool','One shared draw and fixed budget')
c.line(125,132,125,123)
c.line(31,123,218.5,123)
for i,(title,sub) in enumerate([('B: GT','GT only'),('C: Real','GT / DET'),('D: Joint','GT / donor'),('E: Random','GT / jitter')]):
    x=31+62.5*i
    down(x,123,113)
    box(x-30,81,60,32,title,sub)
    c.line(x,81,x,69)
c.line(31,69,218.5,69)
down(125,69,57)
box(1,28,248,29,'Compare A, B, C, D and E','Identical paired GT / DET views')
down(125,28,20)
box(1,2,248,18,'Separate full-image AP50, including misses')
c.save()

from pypdf import PdfReader
from pathlib import Path
import re,hashlib,json
from collections import Counter


def inspect(resources,fonts):
    for v in resources.get('/Font',{}).get_object().values() if '/Font' in resources else []:
        font=v.get_object()
        for f in font.get('/DescendantFonts',[font]):
            f=f.get_object()
            desc=f['/FontDescriptor']
            assert any(k in desc and desc[k].get_data() for k in ('/FontFile','/FontFile2','/FontFile3'))
            fonts.add(str(f['/BaseFont']))
    for v in resources['/XObject'].values() if '/XObject' in resources else []:
        obj=v.get_object()
        assert obj['/Subtype']!='/Image'
        if '/Resources' in obj:
            inspect(obj['/Resources'],fonts)


def verify(file):
    p=Path(file)
    doc=PdfReader(file)
    fonts=set()
    text=''
    for page in doc.pages:
        inspect(page['/Resources'],fonts)
        text+=page.extract_text()
        assert not page.get('/Annots')
    assert 1<=len(doc.pages)<=6 and p.stat().st_size<10_000_000
    assert not (doc.metadata.author or '').strip()
    assert not re.search(r'@|/Users/|Khoa|WasteWise|RIVF|\[\?\]|\?\?',text+str(doc.metadata),re.I)
    return dict(pages=len(doc.pages),bytes=p.stat().st_size,fonts=sorted(fonts),
                sha256=hashlib.sha256(p.read_bytes()).hexdigest())


keys=re.findall(r'\\cite\{([^}]+)\}',Path('protocol.tex').read_text())
refs=re.findall(r'\\bibitem\{([^}]+)\}',Path('sources.tex').read_text())
assert list(dict.fromkeys(keys))==refs and len(refs)==12 and 'fang' in refs
source=Path('protocol.tex').read_text()
for phrase in ('all eligible training objects','common matched training subset','C minus B','C minus D and C minus E','validation only','Conditions Before Official Training'):
    assert phrase in source, phrase
for phrase in ('test boxes in bins','practically equivalent','three continuations','B minus A measures'):
    assert phrase not in source, phrase
figure=' '.join(p.extract_text() for p in PdfReader('design.pdf').pages)
for phrase in ('Baseline A','All eligible GT','Matched GT and DET','B: GT','C: Real','D: Joint','E: Random','Matched objects','Full scenes','AP50'):
    assert phrase in figure, phrase
body=' '.join(p.extract_text() for p in PdfReader('protocol.pdf').pages)
for phrase in ('Abstract','Index Terms','1,388','34 decisions','37 pairs','26 pairs','24 images','plastic','glass','metal','paper','cardboard','RMPE','TABLE I','688'):
    assert phrase in body, phrase
results=dict(status='protocol_v3_only',references=refs,files={f:verify(f) for f in ['protocol.pdf','design.pdf']},source_sha256={f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ['protocol.tex','sources.tex','draw.py','Reviewer-map.md','check.py']})
Path('pdf-check.json').write_text(json.dumps(results,indent=2))
print(results)

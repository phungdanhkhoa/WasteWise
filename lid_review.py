"""Build a local-only inspection sheet from existing TACO annotations."""
from check_review_inputs import ROOT, base, read, json
from PIL import Image
from collections import defaultdict, Counter

def build():
    folder = base/'dev_datasets/taco_official'
    data = json.loads((folder/'annotations.json').read_text())
    categories = {r['id']:r['name'] for r in data['categories']}
    rows = {int(r['image_id']):r for r in read(ROOT/'taco-candidate.csv')}
    cases = defaultdict(list)
    for ann in data['annotations']:
        if ann['image_id'] in rows and categories[ann['category_id']]=='Metal lid':
            cases[ann['image_id']].append(ann)
    html = ['''<!doctype html><meta charset=utf-8><title>WasteWise • Metal lid</title>
<style>body{font:18px system-ui;margin:auto;max-width:900px;background:#eff5f5;color:#132f38;padding:24px}
article{background:white;padding:16px;margin:20px 0;break-inside:avoid}svg{max-height:70vh;width:100%}a{color:#057473}</style>
<h1>Metal lid · 10 box trong 6 ảnh TACO</h1>
<p>Khung vàng là nhãn gốc. Mở ảnh để xem chi tiết. Cần xác nhận vật liệu của từng nắp trước khi chốt quy tắc chung. Bảng hiện xếp vào plastic. Nếu chuyển cả 10 sang metal, plastic giảm từ 2.039 xuống 2.029 và metal tăng từ 535 lên 545.</p>''']
    counts = Counter()
    for key, boxes in sorted(cases.items()):
        row = rows[key]
        counts[row['fold']] += len(boxes)
        path = folder/'images'/row['file']
        with Image.open(path) as im:
            w,h = im.size
            im.verify()
        ids = ', '.join(str(b['id']) for b in boxes)
        html.append(f"""<article><a href="{path.as_uri()}">{row['file']}</a> · Fold {row['fold']} · ID box {ids}
<svg viewBox="0 0 {w} {h}"><image href="{path.as_uri()}" width="{w}" height="{h}"/>""")
        for box in boxes:
            x,y,bw,bh = box['bbox']
            html.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" fill="none" stroke="gold" stroke-width="3" vector-effect="non-scaling-stroke"/>')
        html.append('</svg></article>')
    if len(cases)!=6 or sum(counts.values())!=10:
        raise ValueError(counts)
    (ROOT/'local').mkdir(exist_ok=True)
    (ROOT/'local/metal-lid.html').write_text('\n'.join(html))
    print(counts)

if __name__=='__main__':
    build()

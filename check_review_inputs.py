"""Check the actual review files without inferring classes or changing decisions."""
from pilot_audit import ROOT, P, F, read
from PIL import Image, ImageOps
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
import json

project = Path.home() / "Final-Year-Project-PDK"
base = project / "data/conference_v2"

def signature(path):
    with Image.open(path) as im:
        rgb = ImageOps.exif_transpose(im).convert("RGB")
    pixels = sha256(f"RGB:{rgb.width}x{rgb.height}:".encode()+rgb.tobytes()).hexdigest()
    v = rgb.convert("L").resize((9,8), Image.Resampling.LANCZOS).tobytes()
    dh = 0
    for i in range(72):
        if i%9 != 8:
            dh = (dh<<1) | int(v[i+1]>v[i])
    return pixels, dh

def records(key):
    return json.loads((F/(key+"_manifest.json")).read_text())["records"]

def check():
    archive = P/"WW400-calibration30.zip"
    roster = read(ROOT/"calibration-roster.csv")
    with ZipFile(archive) as zipfile:
        if sorted(zipfile.namelist()) != sorted(r["file"] for r in roster) or len({r["sha256"] for r in roster}) != 30:
            raise ValueError("Pilot roster mismatch")
        for row in roster:
            blob = zipfile.read(row["file"])
            with Image.open(BytesIO(blob)) as im:
                im.load()
                if im.size != (int(row["width"]), int(row["height"])) or sha256(blob).hexdigest()!=row["sha256"] or blob!=(P/"images"/row["file"]).read_bytes():
                    raise ValueError(row["file"])
    print("Pilot ZIP verified",len(roster),sha256(archive.read_bytes()).hexdigest(),flush=True)
    raw = {Path(r["path"]).stem:r for r in records("field_holdout")}
    clean = {r["candidate_id"]:project/r["clean_image_relpath"] for r in read(base/"field_review/all_candidates_review.csv")}
    queue = read(ROOT/"screening.csv")
    field = {r["id"]:signature(clean[r["id"]]) for r in queue}
    if len(field)!=len(queue) or len(field)!=688:
        raise ValueError("Field roster mismatch")
    print("Clean files, unique pixels, equal raw pixels, changed hashes",len(field),len({p for p,d in field.values()}),sum(p==raw[k]["exif_pixel_sha256"] for k,(p,d) in field.items()),sum(d!=int(raw[k]["dhash64_hex"],16) for k,(p,d) in field.items()),flush=True)
    def compare(label, source, internal=False):
        hits=[]
        for k,(p,d) in field.items():
            for j,(q,h) in source.items():
                if internal and k>=j:
                    continue
                dist=(d^h).bit_count()
                if p==q or dist<=6:
                    hits.append([k,j,p==q,dist])
        print(label,len(source),"pixel matches",sum(x[2] for x in hits),"flags",len(hits),hits[:15],flush=True)
    compare("field",field,True)
    compare("TACO",{r["sample_id"]:(r["exif_pixel_sha256"],int(r["dhash64_hex"],16)) for r in records("dev_train")+records("dev_val")})
    for label, folder in [("pilot",P/"images"),("RealWaste",base/"dev_datasets/realwaste/images")]:
        compare(label,{str(p.relative_to(folder)):signature(p) for p in folder.rglob("*") if p.suffix.lower() in {".jpg",".jpeg",".png"}})

if __name__=="__main__":
    check()

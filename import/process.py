import json, os, io, subprocess, concurrent.futures as cf
from PIL import Image, ImageOps
import imagehash, rawpy
Image.MAX_IMAGE_PIXELS = None
L = json.load(open('import/list.json'))
OUT = 'photos/import'; TH = 'import-thumbs'
os.makedirs('dl', exist_ok=True)

def fetch(o):
    p = 'dl/' + o['id']
    url = f"https://drive.usercontent.google.com/download?id={o['id']}&export=download&confirm=t"
    for _ in range(4):
        subprocess.run(['curl', '-sSL', '--retry', '3', '-o', p, url])
        if os.path.exists(p) and os.path.getsize(p) == o['size']:
            return p
    raise RuntimeError(f"download size mismatch {os.path.getsize(p) if os.path.exists(p) else 0}")

def save(im, path, long, q, cap):
    im = im.copy(); im.thumbnail((long, long), Image.LANCZOS)
    for qq in (q, q - 6, q - 12, q - 18):
        b = io.BytesIO(); im.save(b, 'JPEG', quality=qq, optimize=True, progressive=True)
        if b.tell() <= cap: break
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(b.getvalue()); return im.size, b.tell()

def work(o):
    try:
        p = fetch(o)
        if o['name'].lower().endswith('.arw'):
            with rawpy.imread(p) as r:
                im = Image.fromarray(r.postprocess(use_camera_wb=True, output_bps=8))
        else:
            im = ImageOps.exif_transpose(Image.open(p))
        im = im.convert('RGB')
        (w, h), n = save(im, f"{OUT}/{o['out']}", 2560, 86, 2_000_000)
        save(im, f"{TH}/{o['out']}", 900, 80, 400_000)
        r = dict(o, w=w, h=h, bytes=n, phash=str(imagehash.phash(im)), dhash=str(imagehash.dhash(im)))
        os.remove(p); return r
    except Exception as e:
        return dict(o, error=str(e))

res = []
with cf.ThreadPoolExecutor(6) as ex:
    for i, r in enumerate(ex.map(work, L)):
        res.append(r); print(i, r['out'], r.get('error') or r['bytes'], flush=True)
json.dump(res, open('import/manifest.json', 'w'), indent=0)
os.makedirs(TH, exist_ok=True); json.dump(res, open(f'{TH}/manifest.json', 'w'), indent=0)
print('errors', sum('error' in r for r in res))

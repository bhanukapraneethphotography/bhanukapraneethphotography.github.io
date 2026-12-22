import json, os, io, subprocess, urllib.parse, concurrent.futures as cf
from PIL import Image, ImageOps
import imagehash
Image.MAX_IMAGE_PIXELS = None
L = json.load(open('import-bit2/list.json'))
OUT = 'photos/import/bit-grad-2'; TH = 'photos/import-thumbs/bit-grad-2'; VS = 'video-src-2'
for d in ('dl', OUT, TH, VS, VS + '/music'): os.makedirs(d, exist_ok=True)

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
    open(path, 'wb').write(b.getvalue()); return im.size, b.tell()

def work(o):
    try:
        p = fetch(o)
        im = ImageOps.exif_transpose(Image.open(p)).convert('RGB')
        W, H = im.size
        (w, h), n = save(im, f"{OUT}/bit-grad-2-{o['name']}", 2560, 93, 1_950_000)
        save(im, f"{TH}/bit-grad-2-{o['name']}", 900, 82, 300_000)
        save(im, f"{VS}/{o['name']}", 3840, 95, 99_000_000)
        r = dict(o, W=W, H=H, w=w, h=h, bytes=n, phash=str(imagehash.phash(im)), dhash=str(imagehash.dhash(im)))
        os.remove(p); return r
    except Exception as e:
        return dict(o, error=str(e))

res = []
with cf.ThreadPoolExecutor(6) as ex:
    for i, r in enumerate(ex.map(work, L)):
        res.append(r); print(i, r['name'], r.get('error') or r['bytes'], flush=True)
json.dump(res, open('import-bit2/manifest.json', 'w'), indent=0)
print('errors', sum('error' in r for r in res))


import json, os, io, subprocess, urllib.parse, concurrent.futures as cf
from PIL import Image, ImageOps
import imagehash
Image.MAX_IMAGE_PIXELS = None
L = json.load(open('import-bit/list.json'))
OUT = 'photos/import/bit-grad'; TH = 'photos/import-thumbs/bit-grad'; VS = 'video-src'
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
        (w, h), n = save(im, f"{OUT}/bit-grad-{o['name']}", 2560, 93, 1_950_000)
        save(im, f"{TH}/bit-grad-{o['name']}", 900, 82, 300_000)
        save(im, f"{VS}/{o['name']}", 3840, 95, 99_000_000)
        r = dict(o, W=W, H=H, w=w, h=h, bytes=n, phash=str(imagehash.phash(im)), dhash=str(imagehash.dhash(im)))
        os.remove(p); return r
    except Exception as e:
        return dict(o, error=str(e))

res = []
with cf.ThreadPoolExecutor(6) as ex:
    for i, r in enumerate(ex.map(work, L)):
        res.append(r); print(i, r['name'], r.get('error') or r['bytes'], flush=True)
json.dump(res, open('import-bit/manifest.json', 'w'), indent=0)
print('errors', sum('error' in r for r in res))

# Music candidates: Kevin MacLeod (incompetech.com, CC BY 4.0) and FreePD (CC0)
names = ["Inspired", "Carefree", "Wallpaper", "Heartwarming", "Life of Riley", "Wholesome", "Feelin Good",
         "Bright Wish", "Dreamer", "Healing", "Hope", "Overcome", "Perspectives", "Cheery Monday", "Easy Lemon",
         "Dreams Become Real", "Touching Moments Two - Higher", "Sovereign", "Rising Game", "Beauty Flow",
         "Pamgaea", "Wish Background", "Brightly Fancy", "Floating Cities", "Fresh Air", "Lasting Hope",
         "On My Way", "Clean Soul", "Midday", "Daily Beetle", "Sincerely", "Garden Music", "Majestic Hills",
         "Long Road Ahead", "Sunshine A", "Amazing Plan", "Hyperfun", "Movement Proposition", "Breaktime"]
got = []
for n in names:
    url = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/" + urllib.parse.quote(n) + ".mp3"
    f = f"{VS}/music/km-{n.replace(' ', '_')}.mp3"
    subprocess.run(['curl', '-sSL', '-m', '60', '-o', f, url])
    ok = os.path.exists(f) and os.path.getsize(f) > 200_000 and open(f, 'rb').read(3) in (b'ID3', b'\xff\xfb', b'\xff\xf3', b'\xff\xfa')
    if ok: got.append(dict(name=n, url=url, file=f, size=os.path.getsize(f)))
    elif os.path.exists(f): os.remove(f)
for page in ("https://freepd.com/", "https://freepd.com/upbeat.php", "https://freepd.com/epic.php", "https://freepd.com/romantic.php", "https://freepd.com/world.php"):
    subprocess.run(['curl', '-sSL', '-m', '60', '-o', f"{VS}/music/freepd-{page.rstrip('/').split('/')[-1]}.html", page])
json.dump(got, open(f'{VS}/music/music.json', 'w'), indent=0)
print('music', len(got))

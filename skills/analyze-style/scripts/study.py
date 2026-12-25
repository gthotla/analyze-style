"""Measures the style of a YouTube channel, a video or thumbnails. Everything goes into one study folder.

  python study.py channel LINK  --out DIR [--thumbs 24]   titles, views, lengths, upload rhythm, thumbnails
  python study.py thumbs  PATHS --out DIR                 pictures, folders or YouTube video links
  python study.py video   FILE  --out DIR [--start S --end S]   cuts, rhythm, colours, sound, contact sheets
  python study.py strip   FILE A B --out DIR [--name N] [--crop x,y,w,h]   every frame of one move, seconds A to B
  python study.py rhythm  --out DIR                       one bar per video from data/*.cuts.json
  python study.py zones   FILE.json --out DIR             thumbnails with your own marked zones
  python study.py letters PICTURE "#E7203C" [--crop x,y,w,h]   height and place of lines of text in one colour, in percent
  python study.py check   --out DIR                       is STYLE_GUIDE.md complete?

DIR/data = numbers (json), DIR/boards = pictures to look at, DIR/originals = the studied pictures (for study only).
Needs Python 3.10+, pillow, numpy, opencv-python, and ffmpeg for video. No account and no API key."""
import argparse, glob, html, json, math, os, re, statistics as st, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
BG, CARD, INK, DIM, LINE = (22, 22, 26), (34, 34, 40), (244, 240, 228), (160, 160, 168), (70, 70, 78)
A_, B_, HOT = (112, 158, 226), (240, 232, 208), (245, 197, 24)
OUT = "."
def say(*a): print(*a, flush=True)
def p(*x): f = os.path.join(OUT, *x); os.makedirs(os.path.dirname(f), exist_ok=True); return f.replace("\\", "/")
def save(name, d): json.dump(d, open(p("data", name), "w", encoding="utf-8"), ensure_ascii=False, indent=1); return p("data", name)
def slug(s, n=40): return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")[:n] or "video"
def font(z, b=True):
    for f in (("arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf") if b else ("arial.ttf", "DejaVuSans.ttf", "Arial.ttf")):
        try: return ImageFont.truetype(f, z)
        except OSError: pass
    return ImageFont.load_default(z)
def cut_text(d, s, f, w):
    if d.textlength(s, f) <= w: return s
    while s and d.textlength(s + "...", f) > w: s = s[:-1]
    return s + "..."
def clock(t): return f"{int(t // 60)}:{t % 60:05.2f}"
def hx(c): return "#%02X%02X%02X" % tuple(int(round(v)) for v in c)

# ---------- pictures
def palette(rgb, k=6):
    """main colours as [hex, share in percent], biggest first; near-equal colours are joined"""
    a = cv2.resize(rgb, (96, max(8, int(96 * rgb.shape[0] / rgb.shape[1]))), interpolation=cv2.INTER_AREA) if rgb.ndim == 3 and rgb.shape[1] > 96 else rgb
    lab = cv2.cvtColor(a.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32); cv2.setRNGSeed(1)
    _, l, c = cv2.kmeans(lab, min(k, len(lab)), None, (3, 30, .5), 3, cv2.KMEANS_PP_CENTERS); n = np.bincount(l.ravel(), minlength=len(c)).astype(float); L = []
    for i in np.argsort(-n):
        for q in L:
            if np.linalg.norm(q[0] - c[i]) < 14: q[1] += n[i]; break
        else: L.append([c[i], n[i]])
    f = lambda v: cv2.cvtColor(np.uint8([[np.clip(v, 0, 255)]]), cv2.COLOR_LAB2RGB)[0, 0]
    return [[hx(f(c)), round(100 * n / len(lab))] for c, n in sorted(L, key=lambda q: -q[1]) if n / len(lab) >= .02]
def accents(rgb):
    """strong colours that cover little: often the highlight colour. [hex, share]"""
    a = cv2.resize(rgb, (160, max(8, int(160 * rgb.shape[0] / rgb.shape[1]))), interpolation=cv2.INTER_AREA); h = cv2.cvtColor(a, cv2.COLOR_RGB2HSV); m = (h[..., 1] > 150) & (h[..., 2] > 140); L = []
    for lo in range(0, 180, 15):
        q = m & (h[..., 0] >= lo) & (h[..., 0] < lo + 15); s = q.mean() * 100
        if s >= .4: L.append([hx(np.median(a[q], 0)), round(float(s), 1)])
    return sorted(L, key=lambda x: -x[1])[:3]
def faces(rgb):
    """[x0,y0,x1,y1] in percent. Finds frontal faces only and is sometimes wrong: check by eye"""
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY); h, w = g.shape; k = 640 / w; g = cv2.equalizeHist(cv2.resize(g, (640, int(h * k))))
    C = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_alt2.xml"); R = C.detectMultiScale(g, 1.08, 6, minSize=(46, 46))
    return [[round(100 * x / 640), round(100 * y / g.shape[0]), round(100 * (x + a) / 640), round(100 * (y + b) / g.shape[0])] for x, y, a, b in R]
def measure(rgb):
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY); s = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)[..., 1]; e = cv2.Canny(cv2.resize(g, (320, max(8, int(320 * g.shape[0] / g.shape[1])))), 80, 180) > 0
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(float); grid = [[round(float(c.mean()) * 100) for c in np.array_split(r, 3, 1)] for r in np.array_split(e, 3, 0)]
    return dict(brightness=round(float(g.mean())), contrast=round(float(g.std())), saturation=round(float(s.mean())), warmth=round(float(lab[..., 2].mean() - 128), 1), detail=round(float(e.mean()) * 100, 1), detail_grid=grid, palette=palette(rgb), accents=accents(rgb), faces=faces(rgb))
def load(f): return np.array(ImageOps.exif_transpose(Image.open(f)).convert("RGB"))
def board(title, notes, body, name, foot="For study only: the pictures belong to their makers."):
    f, g = font(38), font(23, False); W = body.width + 60; D = ImageDraw.Draw(Image.new("RGB", (1, 1))); L = []
    for s in notes:
        q = ""
        for w in s.split():
            if D.textlength(q + " " + w, g) > W - 80 and q: L.append(q); q = w
            else: q = (q + " " + w).strip()
        L.append(q)
    top = 78 + 32 * len(L) + 14; im = Image.new("RGB", (W, top + body.height + 56), BG); d = ImageDraw.Draw(im); d.rectangle((0, 0, 10, top - 14), fill=HOT); d.text((30, 20), cut_text(d, title, f, W - 60), INK, f)
    for i, s in enumerate(L): d.text((30, 74 + 32 * i), s, DIM, g)
    im.paste(body, (30, top)); d.text((30, im.height - 40), foot, DIM, font(19, False)); o = p("boards", name); im.save(o, quality=90); say("board:", o); return o
def grid(ims, labels, w, cols, gap=12, lab_h=58):
    """pictures of equal width in rows, with up to two label lines under each"""
    if not ims: return Image.new("RGB", (w, 10), BG)
    h = max(int(i.shape[0] * w / i.shape[1]) for i in ims); R = math.ceil(len(ims) / cols); im = Image.new("RGB", (cols * (w + gap) - gap, R * (h + lab_h + gap)), BG); d = ImageDraw.Draw(im); a, b = font(19), font(17, False)
    for k, (i, l) in enumerate(zip(ims, labels)):
        x, y = k % cols * (w + gap), k // cols * (h + lab_h + gap); q = Image.fromarray(i).resize((w, int(i.shape[0] * w / i.shape[1])), Image.LANCZOS); im.paste(q, (x, y)); l = l if isinstance(l, (list, tuple)) else [l]
        for j, s in enumerate(l[:2]): d.text((x, y + h + 6 + 24 * j), cut_text(d, str(s), (a, b)[j > 0], w), (INK, DIM)[j > 0], (a, b)[j > 0])
    return im
def swatches(P, w=1200, h=120):
    im = Image.new("RGB", (w, h), BG); d = ImageDraw.Draw(im); t = sum(s for _, s in P) or 1; x = 0
    for c, s in P:
        q = max(8, int(w * s / t)); d.rectangle((x, 0, x + q, h - 34), fill=c)
        if q > 92: d.text((x + 6, h - 28), f"{c} {s}%", INK, font(17))
        x += q
    return im

# ---------- public YouTube pages
def fetch(u):
    r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept-Language": "en-US,en"}); return urllib.request.urlopen(r, timeout=30).read()
def walk(o, key):
    if isinstance(o, dict):
        if key in o: yield o[key]
        for k, v in o.items():
            if k != key: yield from walk(v, key)
    elif isinstance(o, list):
        for x in o: yield from walk(x, key)
def number(s):
    m = re.search(r"([\d.,]+)\s*(K|M|B|thousand|million|billion)?", s or "", re.I)
    if not m or not re.search(r"\d", m[1]): return None
    k = {"k": 1e3, "t": 1e3, "m": 1e6, "b": 1e9}.get((m[2] or " ")[0].lower(), 1); return int(float(m[1].replace(",", "")) * k)
def short(n): return f"{n / 1e6:.3g}M" if n >= 1e6 else f"{n / 1e3:.3g}K" if n >= 1e3 else str(n)
def seconds(s): return sum(int(x) * 60 ** i for i, x in enumerate(reversed(s.split(":")))) if re.fullmatch(r"\d+(:\d\d)+", s or "") else None
def vid(u): m = re.search(r"(?:v=|youtu\.be/|shorts/|live/|embed/|/vi/)([\w-]{11})", u); return m[1] if m else None
def page_data(u):
    t = fetch(u).decode("utf-8", "replace"); m = re.search(r"var ytInitialData = (\{.*?\});</script>", t, re.S)
    return (json.loads(m[1]) if m else {}), t
def tab(base, name):
    try: d, _ = page_data(f"{base}/{name}")
    except Exception as e: say(f"  {name}: could not be read ({e})"); return [], {}
    L = []
    for v in walk(d, "lockupViewModel"):
        if v.get("contentType") != "LOCKUP_CONTENT_TYPE_VIDEO": continue
        T = [x.get("accessibilityLabel") or x.get("text", {}).get("content", "") for r in walk(v, "metadataParts") for x in r]; B = [b.get("text", "") for b in walk(v, "thumbnailBadgeViewModel")]; S = [x for s in walk(v.get("contentImage", {}), "sources") for x in s if "ytimg" in x.get("url", "")]
        L.append(dict(id=v["contentId"], title=next((x.get("content", "") for x in walk(v.get("metadata", {}), "title")), ""), views=next((number(x) for x in T if "view" in x.lower()), None), age=next((x for x in T if "ago" in x), ""), seconds=next((seconds(b) for b in B if seconds(b)), None), image=max(S, key=lambda x: x.get("width", 0))["url"] if S else None))
    for v in walk(d, "shortsLockupViewModel"):
        m = v.get("overlayMetadata", {}); i = next(iter(walk(v, "videoId")), None); S = [x for s in walk(v, "sources") for x in s if "ytimg" in x.get("url", "")] or [x for s in walk(v, "thumbnails") for x in s if "ytimg" in x.get("url", "")]
        if i: L.append(dict(id=i, title=m.get("primaryText", {}).get("content", ""), views=number(json.dumps(m.get("secondaryText") or m.get("secondRow") or {}).split('"content":')[-1]), age="", seconds=None, image=max(S, key=lambda x: x.get("width", 0))["url"] if S else None))
    # the same video can be listed twice
    return list({x["id"]: x for x in L}.values()), d.get("metadata", {}).get("channelMetadataRenderer", {})
def feed(cid):
    """exact upload times of the newest 15 (public RSS feed)"""
    try: t = fetch(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}").decode()
    except Exception: return {}
    return {i: d for i, d in re.findall(r"<yt:videoId>([\w-]{11})</yt:videoId>.*?<published>(\d{4}-\d\d-\d\dT[\d:]+)", t, re.S)}
def picture(x, folder, short=False):
    f = p("originals", folder, f"{x['id']}.jpg")
    if os.path.exists(f): return f
    U = [x.get("image")] if short else [f"https://i.ytimg.com/vi/{x['id']}/maxresdefault.jpg", x.get("image")]
    for u in [*U, f"https://i.ytimg.com/vi/{x['id']}/hqdefault.jpg"]:
        try:
            b = fetch(html.unescape(u)) if u else b""
            if len(b) > 3000: open(f, "wb").write(b); load(f); return f
        except Exception: pass
    return None
def titles(L):
    T = [x["title"] for x in L if x["title"]]; n = len(T) or 1; q = lambda r: round(100 * sum(bool(re.search(r, t)) for t in T) / n)
    from collections import Counter
    stop = set("the a an of to in and is it for on with your you this that my i we how why what are be was at from by as or not its it's".split()); w = Counter(x for t in T for x in set(re.findall(r"[\w'’]{3,}", t.lower())) if x not in stop)
    f = Counter(" ".join(re.findall(r"[\w'’]+", t.lower())[:2]) for t in T)
    return dict(median_letters=st.median(map(len, T)) if T else 0, median_words=st.median(len(t.split()) for t in T) if T else 0, percent_question=q(r"\?"), percent_number=q(r"\d"), percent_dots_at_end=q(r"(\.\.\.|…)\s*$"), percent_with_a_word_in_capitals=q(r"\b[A-Z]{4,}\b"), percent_first_person=q(r"(?i)\b(i|we|my|our)\b"), percent_you=q(r"(?i)\byou(r|'re)?\b"), common_words=[x for x in w.most_common(12) if x[1] > 1], common_openings=[x for x in f.most_common(8) if x[1] > 1])
def channel(a):
    u = a.link.strip().split("?")[0].rstrip("/"); u = u if "://" in u else ("https://www.youtube.com/" + u if u.startswith("@") else "https://" + u); u = re.sub(r"/(videos|shorts|streams|featured|playlists|about|community|posts)$", "", u); i = vid(a.link)
    if i:
        d, t = page_data(f"https://www.youtube.com/watch?v={i}"); m = re.search(r'"channelId":"(UC[\w-]{22})"', t)
        if not m: sys.exit("could not find the channel of this video. Give the channel's own link")
        u = f"https://www.youtube.com/channel/{m[1]}"
    say("reading", u); R = {}; meta = {}
    for kind, name in (("long", "videos"), ("short", "shorts")): R[kind], m = tab(u, name); meta = meta or m; say(f"  {name}: {len(R[kind])} found")
    if not R["long"] and not R["short"]: sys.exit("YouTube showed no videos (a consent page, a changed layout, or a wrong link). Open the channel in a browser and save the thumbnails and titles by hand, or ask for the link again")
    F = feed(meta.get("externalId", "")); res = dict(link=u, name=meta.get("title"), description=meta.get("description"), keywords=meta.get("keywords"), note="Newest videos on the first page only. Views are what YouTube shows, rounded; videos of the last days are still growing.")
    for kind, L in R.items():
        V = [x["views"] for x in L if x["views"]]; S = [x["seconds"] for x in L if x["seconds"]]; m = int(st.median(V)) if V else 0
        for x in L: x["published"] = F.get(x["id"]); x["times_median"] = round(x["views"] / m, 2) if m and x["views"] else None
        D = sorted(x["published"] for x in L if x["published"]); gap = None
        if len(D) > 2: import datetime as dt; q = [dt.datetime.fromisoformat(z) for z in D]; gap = round((q[-1] - q[0]).total_seconds() / 86400 / (len(q) - 1), 1)
        res[kind] = dict(count=len(L), median_views=m, median_seconds=st.median(S) if S else None, shortest=min(S, default=None), longest=max(S, default=None), days_between_uploads=gap, titles=titles(L), videos=L)
    save("channel.json", res)
    for kind, L in R.items():
        if not L: continue
        # best, weakest and middle ones, so that the difference can be studied
        Q = sorted((x for x in L if x["views"]), key=lambda x: -x["views"]) or L; n = min(a.thumbs, len(Q)); pick = Q if n == len(Q) else Q[:n // 2] + Q[len(Q) // 2 - n // 8:len(Q) // 2 + n // 8] + Q[-(n - n // 2 - 2 * (n // 8)):]
        ok = [(x, f) for x in pick if (f := picture(x, kind, kind == "short"))]; say(f"  {len(ok)} {kind} thumbnails saved"); thumb_set([f for _, f in ok], kind, [[f"{(x['times_median'] or 0):g}x median  {short(x['views'] or 0)}", x["title"]] for x, _ in ok], {x["id"]: x for x, _ in ok})
    say(f"\n{res['name']}: long videos {res['long']['count']} (median {res['long']['median_views']:,} views), Shorts {res['short']['count']} (median {res['short']['median_views']:,} views)\nnumbers: {p('data', 'channel.json')}")
def thumb_set(F, kind, labels=None, info=None):
    I = [load(f) for f in F]; M = []
    for n, (f, i) in enumerate(zip(F, I), 1):
        k = os.path.splitext(os.path.basename(f))[0]; x = (info or {}).get(k, {}); M.append(dict(number=n, file=os.path.relpath(f, OUT).replace("\\", "/") if os.path.splitdrive(os.path.abspath(f))[0] == os.path.splitdrive(os.path.abspath(OUT))[0] else f, size=[i.shape[1], i.shape[0]], title=x.get("title"), views=x.get("views"), times_median=x.get("times_median"), **measure(i)))
    if not M: return
    labels = labels or [os.path.basename(f) for f in F]; lab = [[f"{n}.  {(l if isinstance(l, str) else l[0])}", "" if isinstance(l, str) else l[1]] for n, l in enumerate(labels, 1)]; tall = np.median([i.shape[0] / i.shape[1] for i in I]) > 1.2; w, cols = (230, 7) if tall else (420, 4); per = cols * (3 if tall else 4)
    for s in range(0, len(I), per): board(f"Thumbnails, {kind}, {s + 1} to {min(len(I), s + per)}", ["Numbers match data/thumbs_" + kind + ".json."], grid(I[s:s + per], lab[s:s + per], w, cols), f"thumbs_{kind}_{s // per + 1}.jpg")
    # the size on a phone, where people really decide
    z = (94, 168) if tall else (168, 94); sm = Image.new("RGB", (8 * (z[0] + 14), math.ceil(len(I) / 8) * (z[1] + 14)), (15, 15, 15))
    for k, i in enumerate(I): sm.paste(ImageOps.fit(Image.fromarray(i), z, Image.LANCZOS), (k % 8 * (z[0] + 14), k // 8 * (z[1] + 14)))
    board(f"At phone size, {kind}", ["Real pixels of the small feed picture. Which words and faces can you still read?"], sm.resize((sm.width * 1, sm.height * 1)), f"thumbs_{kind}_small.jpg")
    # what is usually where
    h, w0 = (640, 360) if tall else (360, 640); G = np.stack([cv2.resize(i, (w0, h), interpolation=cv2.INTER_AREA) for i in I]).astype(float); e = np.stack([cv2.GaussianBlur(cv2.Canny(cv2.cvtColor(g.astype(np.uint8), cv2.COLOR_RGB2GRAY), 80, 180).astype(np.float32), (0, 0), 14) for g in G]).mean(0); e = cv2.applyColorMap((255 * e / (e.max() + 1e-6)).astype(np.uint8), cv2.COLORMAP_INFERNO)[..., ::-1]
    fm = Image.new("RGB", (w0, h), (30, 30, 36)); d = ImageDraw.Draw(fm, "RGBA")
    for m in M:
        for q in m["faces"]: d.rectangle((q[0] * w0 / 100, q[1] * h / 100, q[2] * w0 / 100, q[3] * h / 100), fill=(112, 158, 226, 46), outline=(160, 200, 255, 200))
    for x in (1, 2): d.line((w0 * x / 3, 0, w0 * x / 3, h), LINE); d.line((0, h * x / 3, w0, h * x / 3), LINE)
    board(f"Common layout of {len(I)} thumbnails, {kind}", ["Average picture; where the detail is (bright = text, faces, edges); where faces were found (automatic, check by eye)."], grid([G.mean(0).astype(np.uint8), e, np.array(fm)], ["average picture", "detail", "faces found"], w0 if not tall else 300, 3), f"thumbs_{kind}_layout.jpg")
    md = lambda k: st.median(m[k] for m in M); S = dict(count=len(M), brightness=md("brightness"), contrast=md("contrast"), saturation=md("saturation"), warmth=md("warmth"), detail=md("detail"), palette=palette(np.concatenate([cv2.resize(i, (96, 54)).reshape(-1, 1, 3) for i in I]), 8), percent_with_a_face_found=round(100 * sum(bool(m["faces"]) for m in M) / len(M)))
    R = sorted((m for m in M if m["times_median"]), key=lambda m: -m["times_median"]); n = len(R) // 3
    if n >= 3: S["best_third_against_weakest_third"] = {k: [round(st.mean(m[k] for m in R[:n]), 1), round(st.mean(m[k] for m in R[-n:]), 1)] for k in ("brightness", "contrast", "saturation", "warmth", "detail")}
    save(f"thumbs_{kind}.json", dict(note="brightness, contrast, saturation: 0 to 255. warmth: above 0 = warm, below 0 = cool. detail: percent of edges; detail_grid = 3 x 3 fields, top left first. faces and zones in percent of the picture.", summary=S, thumbnails=M)); say("numbers:", p("data", f"thumbs_{kind}.json"))
def thumbs(a):
    F = []
    for x in a.paths:
        if vid(x) and ("youtu" in x):
            f = picture(dict(id=vid(x)), "thumbs"); F += [f] if f else []
            if not f: say("no thumbnail for", x)
        elif os.path.isdir(x): F += sorted(q for q in glob.glob(glob.escape(x) + "/*") if q.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))
        elif os.path.isfile(x): F.append(x)
        else: say("not found:", x)
    if not F: sys.exit("no pictures found")
    for tall, kind in ((False, "wide"), (True, "tall")):
        S = [f for f in F if (lambda z: (z[1] / z[0] > 1.2) == tall)(Image.open(f).size)]
        if S: thumb_set(S, kind)

# ---------- video
def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", f], capture_output=True, text=True, encoding="utf-8")
    if r.returncode: sys.exit(f"cannot read {f}: {r.stderr.strip()[:200]}")
    d = json.loads(r.stdout); v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not v: sys.exit(f"{f} has no picture")
    n, q = map(int, v["avg_frame_rate"].split("/")); w, h = v["width"], v["height"]
    if any(abs(int(s.get("rotation", 0))) == 90 for s in v.get("side_data_list", [])): w, h = h, w
    return dict(w=w, h=h, fps=n / (q or 1), seconds=float(d["format"]["duration"]), sound=any(s["codec_type"] == "audio" for s in d["streams"]))
def frames(f, t0, t1, fps, w, h):
    c = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "4", "-ss", f"{t0:.4f}", "-t", f"{t1 - t0:.4f}", "-i", f, "-vf", f"fps={fps:.5f},scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); n = w * h * 3
    while len(b := c.stdout.read(n)) == n: yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    c.wait()
def still(f, t, w):
    r = subprocess.run(["ffmpeg", "-v", "error", "-threads", "2", "-ss", f"{max(0, t):.4f}", "-i", f, "-frames:v", "1", "-vf", f"scale={w}:-2", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
    import io; return np.array(Image.open(io.BytesIO(r)).convert("RGB")) if r else None
def stills(f, T, w):
    """several pictures at once, four at a time"""
    with ThreadPoolExecutor(4) as x: return list(x.map(lambda t: still(f, t, w), T))
def find_cuts(S, fps):
    """S = small Lab pictures. Returns hard cuts [frame, strength], soft changes [first, last frame], and the change per frame"""
    n = len(S); d = np.zeros(n); d[1:] = np.abs(S[1:] - S[:-1]).mean((1, 2, 3)); r = max(4, int(fps * .4)); hard = []
    for i in range(1, n):
        w = np.r_[d[max(1, i - r):i], d[i + 1:i + 1 + r]]; base = np.median(w) if len(w) else 0; a, b = S[max(0, i - 2)], S[min(n - 1, i + 2)]
        # a cut: a jump far above its surroundings that is still there two frames later (a flash is not)
        if d[i] > max(7, 3.2 * base + 4) and d[i] >= d[max(1, i - 2):i + 3].max() and np.abs(a - b).mean() > .55 * d[i]: hard.append([i, round(float(d[i]), 1)])
    k = max(3, int(fps * .4)); soft = []; H = [h[0] for h in hard]; e = np.zeros(n); e[:n - k] = np.abs(S[k:] - S[:-k]).mean((1, 2, 3)); i = 0
    while i < n - k:
        if e[i] > 22 and not any(i - 2 <= h <= i + k + 2 for h in H):
            j = i + int(np.argmax(e[i:i + k])); soft.append([j, j + k]); i = j + 2 * k
        else: i += 1
    return hard, soft, d
def stats(L): L = L or [0]; return dict(shots=len(L), average=round(st.mean(L), 2), median=round(st.median(L), 2), shortest=round(min(L), 2), longest=round(max(L), 2))
def video(a):
    f = a.file; I = probe(f); t0, t1 = a.start, min(a.end or I["seconds"], I["seconds"]); T = t1 - t0
    if T < .5: sys.exit("the part is too short")
    fps = min(I["fps"], 30) if T <= 1200 else 12; name = slug(a.name or os.path.splitext(os.path.basename(f))[0]); w = 64; h = max(8, round(64 * I["h"] / I["w"])); say(f"{I['w']}x{I['h']}, {I['fps']:.2f} pictures per second, {I['seconds']:.1f} s; studying {t0:g} to {t1:.1f} s at {fps:g} per second")
    # float16 keeps an hour of small pictures below a few hundred MB
    S = np.stack([cv2.cvtColor(x, cv2.COLOR_RGB2LAB).astype(np.float16) for x in frames(f, t0, t1, fps, w, h)]); hard, soft, d = find_cuts(S.astype(np.float32) if len(S) * h < 700000 else S, fps); C = [round(t0 + x / fps, 3) for x, _ in hard]; E = [t0, *C, t1]; Lh = [b - q for q, b in zip(E, E[1:])]
    quiet = d < .35; b = 0; run = 99; G = max(2, int(fps * .1))
    for q in quiet[1:]:
        if q: run += 1
        else: b += run >= G; run = 0
    F = stats(Lh); first = [x for x in C if x < t0 + 30]; R = dict(name=name, file=os.path.basename(f), size=[I["w"], I["h"]], fps=round(I["fps"], 2), seconds=round(I["seconds"], 2), **{"from": t0, "to": round(t1, 2)}, cuts=C, doubtful_cuts=[c for c, (_, s) in zip(C, hard) if s < SURE], shot_lengths=F, cuts_in_first_30_s=len(first), first_cut=C[0] if C else None, soft_changes_to_check=[[round(t0 + x / fps, 2), round(t0 + y / fps, 2)] for x, y in soft], percent_of_time_still=round(100 * float(quiet.mean())), new_movement_starts_per_second=round(b / T, 2), precision=f"cuts to about {1 / fps:.3f} s; soft changes are guesses, look at them")
    col = np.concatenate([cv2.cvtColor(x.astype(np.uint8), cv2.COLOR_LAB2RGB).reshape(-1, 1, 3) for x in S[::max(1, len(S) // 200)]]); R["palette"] = palette(col, 8)
    if I["sound"]:
        e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", str(t0), "-t", f"{T:.3f}", "-i", f, "-vn", "-af", "ebur128=peak=true,silencedetect=noise=-38dB:d=0.25", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr; g = lambda r: (re.findall(r, e) or [None])[-1]; q = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", e)]
        R["sound"] = dict(loudness_LUFS=g(r"I:\s+(-?[\d.]+) LUFS"), loudness_range=g(r"LRA:\s+([\d.]+) LU\n"), peak_dB=g(r"Peak:\s+(-?[\d.]+) dBFS"), silent_seconds=round(sum(q), 1), pauses=len(q), longest_pause=max(q, default=0))
    save(f"{name}.cuts.json", R); tall = I["h"] > I["w"]; W, cols = (170, 10) if tall else (300, 6)
    step = max(1.0, T / 60); ts = np.arange(t0 + min(.4, T / 4), t1 - .05, step); board(f"{a.name or os.path.basename(f)}: overview", [f"One picture every {step:.1f} s."], grid(*zip(*[(x, clock(t)) for t, x in zip(ts, stills(f, ts, W)) if x is not None]), W, cols, lab_h=32), f"{name}_overview.jpg")
    M = [(k, q, b) for k, (q, b) in enumerate(zip(E, E[1:]), 1)]; per = cols * (4 if tall else 7)
    for s in range(0, min(len(M), per * 3), per):
        q = [(g, [f"{k}.  {y - x:.2f} s", clock(x)]) for (k, x, y), g in zip(M[s:s + per], stills(f, [x + (y - x) * .6 for _, x, y in M[s:s + per]], W)) if g is not None]; board(f"{a.name or os.path.basename(f)}: every shot, {s + 1} to {min(len(M), s + per)} of {len(M)}", ["Number, length, start."], grid([z[0] for z in q], [z[1] for z in q], W, cols), f"{name}_shots_{s // per + 1}.jpg")
    def pairs(q, title, note, out):
        J = [z for a_, b_, l in q[:24] for z in ((a_, f"before {clock(b_)}"), (b_, l))]
        if J: J = [(g, l) for g, (_, l) in zip(stills(f, [z[0] for z in J], 280), J) if g is not None]; board(f"{name}: {title}", [note], grid([z[0] for z in J], [z[1] for z in J], 280, 6, lab_h=32), f"{name}_{out}.jpg")
    pairs([(t0 + (x - 1.5) / fps, t0 + (x + .5) / fps, f"after, strength {s}") for x, s in sorted(hard, key=lambda x: x[1]) if s < SURE], "doubtful cuts", "Pairs: before, after. Same shot on both sides (something popped in, a page scrolled, a flash)? Then remove that time from cuts in the json and run rhythm.", "check_cuts")
    pairs([(t0 + x / fps, t0 + y / fps, f"after {clock(t0 + y / fps)}") for x, y in soft], "soft changes", "Pairs: before, after. A new shot (fade, wipe, push)? Then add the time to cuts in the json and run rhythm.", "check_soft")
    board(f"{name}: colours", ["Share of the whole picture over time."], swatches(R["palette"]), f"{name}_colours.jpg", ""); rhythm(a)
    say(f"\n{F['shots']} shots, average {F['average']} s, median {F['median']} s, shortest {F['shortest']} s, longest {F['longest']} s\nto check by eye: {len(R['doubtful_cuts'])} doubtful cuts and {len(soft)} soft changes; still {R['percent_of_time_still']} % of the time\nnumbers: {p('data', name + '.cuts.json')}")
def rhythm(a):
    L = [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(glob.escape(p("data", "")) + "*.cuts.json"))]
    if not L: sys.exit("no data/*.cuts.json yet")
    top = max(x["to"] - x["from"] for x in L); W = 1400; im = Image.new("RGB", (W + 330, 150 * len(L)), BG); d = ImageDraw.Draw(im)
    for k, x in enumerate(L):
        y = 150 * k; C = sorted(c for c in x["cuts"] if x["from"] < c < x["to"]); E = [x["from"], *C, x["to"]]; s = stats([b - q for q, b in zip(E, E[1:])]); x["shot_lengths"] = s; d.text((0, y + 10), cut_text(d, x["name"].replace("_", " "), font(24), 310), INK, font(24)); d.text((0, y + 44), f"{s['shots']} shots", DIM, font(20, False)); d.text((0, y + 70), f"average {s['average']} s, median {s['median']} s", DIM, font(18, False)); z = lambda t: 330 + (t - x["from"]) * W / top
        for i, (q, b) in enumerate(zip(E, E[1:])): d.rectangle((z(q), y + 8, max(z(q), z(b) - 1), y + 96), fill=(B_, A_)[i % 2])
        g = next(v for v in (1, 2, 5, 10, 20, 30, 60, 120, 300, 600) if top / v <= 16); t = math.ceil(x["from"] / g) * g
        while t <= x["to"]: d.text((z(t), y + 102), f"{t:g}s", DIM, font(17, False)); t += g
        save(x["name"] + ".cuts.json", x)
    board("How often they cut", ["Every block is one shot, to scale. Hard cuts only."], im, "rhythm.jpg", "")
def strip(a):
    I = probe(a.file); n = max(1, round((a.b - a.a) * min(I["fps"], 60))); k = max(1, math.ceil(n / 48)); fps = min(I["fps"], 60) / k; w0 = 480 if I["w"] >= I["h"] else 300; h0 = round(w0 * I["h"] / I["w"] / 2) * 2; F = list(frames(a.file, a.a, a.b, fps, w0 * 2, h0 * 2))
    if a.crop: x, y, w, h = [float(v) / 100 for v in a.crop.split(",")]; F = [f[int(y * f.shape[0]):int((y + h) * f.shape[0]), int(x * f.shape[1]):int((x + w) * f.shape[1])] for f in F]
    if not F: sys.exit("no pictures in this part")
    name = slug(a.name or f"{os.path.splitext(os.path.basename(a.file))[0]}_{a.a:g}"); tall = F[0].shape[0] > F[0].shape[1]; g = lambda i: f"+{i / fps:.3f} s"
    board(f"{a.name or 'Move'}: {a.a:g} to {a.b:g} s", [f"Every {'' if k == 1 else str(k) + 'th '}picture, {1 / fps:.3f} s apart. Time from the start of the strip."], grid(F, [g(i) for i in range(len(F))], 190 if tall else 280, 8 if tall else 6, 8, 32), f"move_{name}.jpg")
SURE = 14
KIND = dict(text=(245, 197, 24), subject=(64, 180, 240), proof=(50, 200, 100), alert=(238, 68, 68), logo=(190, 120, 240), empty=(150, 150, 150))
def zones(a):
    """[{"file": "originals/long/ID.jpg", "title": "...", "type": "...", "notes": {"text on it": "..."}, "zones": [{"kind": "text", "box": [x0, y0, x1, y1]}]}], boxes in percent"""
    L = json.load(open(a.json, encoding="utf-8")); num = {m["file"]: m for q in glob.glob(glob.escape(p("data", "")) + "thumbs_*.json") for m in json.load(open(q, encoding="utf-8"))["thumbnails"]}
    for s in range(0, len(L), 5):
        R = L[s:s + 5]; im = Image.new("RGB", (1840, 310 * len(R)), BG); d = ImageDraw.Draw(im)
        for r, x in enumerate(R):
            y = 310 * r; d.rectangle((0, y, 1839, y + 296), fill=CARD, outline=LINE); f = x["file"] if os.path.exists(x["file"]) else p(x["file"]); q = Image.open(f).convert("RGB"); k = min(430 / q.width, 262 / q.height); q = q.resize((int(q.width * k), int(q.height * k)), Image.LANCZOS); im.paste(q, (16, y + 17)); im.paste(q, (466, y + 17))
            for z in x.get("zones", []):
                c = KIND.get(z["kind"], HOT); b = [466 + z["box"][0] * q.width / 100, y + 17 + z["box"][1] * q.height / 100, 466 + z["box"][2] * q.width / 100, y + 17 + z["box"][3] * q.height / 100]; d.rectangle(b, outline=c, width=3); d.rectangle((b[0], b[1], b[0] + 10 + d.textlength(z["kind"], font(15)), b[1] + 20), fill=c); d.text((b[0] + 5, b[1] + 1), z["kind"], (10, 10, 12), font(15))
            m = num.get(x["file"], {}); g = f"{m['times_median']}x median, {m['views']:,} views" if m.get("times_median") else ""; d.text((920, y + 14), "   ".join(v for v in (g, x.get("type", "")) if v), HOT, font(21)); d.text((920, y + 46), cut_text(d, x.get("title") or m.get("title") or "", font(26), 900), INK, font(26)); yy = y + 92
            for a_, b_ in list(x.get("notes", {}).items())[:5]: d.text((920, yy), a_ + ":", DIM, font(20, False)); d.text((1130, yy), cut_text(d, str(b_), font(20, False), 695), INK, font(20, False)); yy += 34
            xx = 920
            for c, _ in m.get("palette", [])[:6]: d.rectangle((xx, y + 262, xx + 26, y + 284), fill=c); d.text((xx + 32, y + 263), c, DIM, font(16, False)); xx += 145
        board(f"Thumbnails taken apart, {s // 5 + 1}", ["Zones were marked by eye."], im, f"zones_{s // 5 + 1}.jpg")
def letters(a):
    rgb = load(a.picture); h, w = rgb.shape[:2]; x, y, cw, ch = [float(v) / 100 for v in (a.crop or "0,0,100,100").split(",")]; c = np.array([int(a.color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]); m = np.abs(rgb.astype(int) - c).max(2) < a.tolerance
    m[:int(y * h)] = m[int((y + ch) * h):] = False; m[:, :int(x * w)] = m[:, int((x + cw) * w):] = False; r = m.sum(1) > .012 * w; e = np.flatnonzero(np.diff(np.r_[0, r, 0])); L = []
    for q, b in zip(e[::2], e[1::2]):
        if b - q > .02 * h: X = np.flatnonzero(m[q:b].sum(0) > 1); L.append(f"top {100 * q / h:.1f} %, height {100 * (b - q) / h:.1f} %, left {100 * X[0] / w:.1f} %, right {100 * X[-1] / w:.1f} %")
    say("\n".join(L) or "no line of text in this colour: read the hex from the accents or the palette, or use --crop")
def check(a):
    f = p("STYLE_GUIDE.md"); bad = []
    if not os.path.exists(f): sys.exit("STYLE_GUIDE.md is missing")
    t = open(f, encoding="utf-8").read()
    for h in ("The style in ten rules", "Recipe", "Do and don't", "Not studied", "Sources"):
        if not re.search(r"^#+ .*" + re.escape(h), t, re.M | re.I): bad.append(f"section missing: {h}")
    bad += [f"still to fill in: {x[:70]}" for x in re.findall(r"\{\{.*?\}\}|TODO.*", t)]
    for l in re.findall(r"\]\((?!https?:|#|mailto:)([^)]+)\)", t):
        if not os.path.exists(p(l.split("#")[0].replace("%20", " "))): bad.append(f"link leads nowhere: {l}")
    if len(set(re.findall(r"#[0-9A-Fa-f]{6}\b", t))) < 3: bad.append("fewer than 3 colours with a hex value")
    if len(re.findall(r"\d+(?:\.\d+)?\s?(?:s\b|%|px|x\b)", t)) < 15: bad.append("few measured numbers: another agent cannot rebuild from adjectives")
    if not re.search(r"measured", t, re.I) or not re.search(r"estimated|by eye", t, re.I): bad.append("say what was measured and what was estimated")
    say("\n".join(bad) or "The guide is complete."); return bool(bad)
def main():
    global OUT
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = q.add_subparsers(dest="cmd", required=True)
    def c(n, f, *A): x = s.add_parser(n); x.set_defaults(f=f); x.add_argument("--out", required=n != "letters", default="."); [x.add_argument(*k, **v) for k, v in A]
    c("channel", channel, (["link"], {}), (["--thumbs"], dict(type=int, default=24))); c("thumbs", thumbs, (["paths"], dict(nargs="+"))); c("video", video, (["file"], {}), (["--start"], dict(type=float, default=0)), (["--end"], dict(type=float)), (["--name"], {}))
    c("strip", strip, (["file"], {}), (["a"], dict(type=float)), (["b"], dict(type=float)), (["--name"], {}), (["--crop"], {})); c("rhythm", rhythm); c("letters", letters, (["picture"], {}), (["color"], {}), (["--crop"], {}), (["--tolerance"], dict(type=int, default=30))); c("zones", zones, (["json"], {})); c("check", check); a = q.parse_args(); OUT = a.out; os.makedirs(OUT, exist_ok=True)
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    return int(a.f(a) or 0)
if __name__ == "__main__": sys.exit(main())

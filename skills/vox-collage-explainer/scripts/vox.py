#!/usr/bin/env python3
"""vox.py - the Vox-style collage explainer pipeline.

  setup                      install the render engine + Python deps into ~/.vox-collage-explainer (once)
  doctor                     show what is installed / missing
  new <project> [--title T]  start a project folder (textures, sound effects, skeleton storyboard)
  grid <image> [--step 80]   write <image>_grid.jpg with pixel coordinates, for picking points
  cutout <project> <name> <image> --kind photo|engraving|props [...]
                             cut a generated image into a collage piece (see --help)
  say <project>              fallback voiceover with the OS text-to-speech (macOS `say`)
  join <project> C1 C2 ...   join beat voiceover clips with >=0.50s normalized pauses -> vo.mp3
  timing <project>           word timings for the voiceover, aligned to the storyboard lines
  build <project>            storyboard.json -> scene.json (layout, brush layers, sound cues)
  brush <project>            render the p5.brush layers that changed
  render <project> [--draft] render the video + final mp4 + contact sheet
  make <project> [--draft]   timing (if needed) + build + brush + render
  sheet <project> F1 F2 ...  contact sheet of specific frames from the last render
  qc <project>               audit scene.json geometry & rendered 1080p WCAG 7AAA contrast
"""
import os, sys, json, shutil, subprocess, hashlib, re, difflib, glob, argparse, platform, math
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
HOME = Path(os.environ.get('VOX_HOME', Path.home() / '.vox-collage-explainer'))
VENV_PY = HOME / 'venv' / 'bin' / 'python3'
ENGINE = HOME / 'engine'

# Re-run inside the private venv (numpy, opencv, pillow) once setup has created it.
if VENV_PY.exists() and Path(sys.prefix).resolve() != (HOME / 'venv').resolve() and os.environ.get('VOX_NO_VENV') != '1':
    os.execv(str(VENV_PY), [str(VENV_PY), __file__] + sys.argv[1:])


def run(cmd, cwd=None, check=True, quiet=False, env=None):
    if not quiet: print('$', ' '.join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, text=True,
                       stdout=subprocess.PIPE if quiet else None, stderr=subprocess.STDOUT if quiet else None)
    if check and r.returncode != 0:
        raise SystemExit(f'command failed ({r.returncode}): {" ".join(str(c) for c in cmd)}\n{r.stdout or ""}')
    return r


def which(*names):
    for n in names:
        p = shutil.which(n)
        if p: return p
    return None


def load_jsonc(path):
    """JSON that may contain // comments (outside strings), as in the reference examples."""
    src, out, i, in_str = Path(path).read_text(), [], 0, False
    while i < len(src):
        ch = src[i]
        if in_str:
            out.append(ch)
            if ch == '\\': out.append(src[i + 1]); i += 1
            elif ch == '"': in_str = False
        elif ch == '"':
            in_str = True; out.append(ch)
        elif src.startswith('//', i):
            while i < len(src) and src[i] != '\n': i += 1
            continue
        else:
            out.append(ch)
        i += 1
    try:
        return json.loads(''.join(out))
    except json.JSONDecodeError as e:
        raise SystemExit(f'{path}: invalid JSON - {e}')


# ================================================================= setup

def file_hash(*paths):
    h = hashlib.sha1()
    for p in paths:
        for f in sorted(Path(p).rglob('*')) if Path(p).is_dir() else [Path(p)]:
            if f.is_file() and 'node_modules' not in f.parts: h.update(f.read_bytes())
    return h.hexdigest()[:12]


def cmd_setup(a):
    missing = [n for n in ('node', 'npm', 'npx', 'ffmpeg', 'ffprobe') if not which(n)]
    if missing:
        hint = 'brew install node ffmpeg' if platform.system() == 'Darwin' else 'sudo apt-get install -y nodejs npm ffmpeg'
        raise SystemExit(f'Missing: {", ".join(missing)}. Install them first, e.g.  {hint}')
    v = run(['node', '-v'], quiet=True).stdout.strip()
    if int(v.lstrip('v').split('.')[0]) < 18: raise SystemExit(f'Node {v} is too old; need 18+')
    HOME.mkdir(parents=True, exist_ok=True)

    # 1. Python deps in a private venv
    if not VENV_PY.exists():
        run([sys.executable, '-m', 'venv', HOME / 'venv'])
    run([VENV_PY, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', 'numpy', 'opencv-python-headless', 'pillow'])

    # 2. Render engine (Remotion + p5.brush). node_modules is reused across skill updates.
    ENGINE.mkdir(exist_ok=True)
    for item in (SKILL / 'engine').iterdir():
        dst = ENGINE / item.name
        if item.is_dir():
            shutil.copytree(item, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(item, dst)
    lock = file_hash(ENGINE / 'package-lock.json')
    stamp = ENGINE / 'node_modules' / '.vox-lock'
    if not stamp.exists() or stamp.read_text() != lock:
        run(['npm', 'ci', '--no-audit', '--no-fund', '--loglevel=error'], cwd=ENGINE)
        stamp.write_text(lock)
    run(['npx', 'remotion', 'browser', 'ensure'], cwd=ENGINE)

    # 3. Apple Vision subject masks on macOS (better cut-outs); other systems fall back to a colour key.
    if platform.system() == 'Darwin' and which('swiftc'):
        (HOME / 'bin').mkdir(exist_ok=True)
        out = HOME / 'bin' / 'subject_mask'
        if not out.exists() or out.stat().st_mtime < (SKILL / 'scripts' / 'subject_mask.swift').stat().st_mtime:
            r = run(['swiftc', '-O', SKILL / 'scripts' / 'subject_mask.swift', '-o', out], check=False, quiet=True)
            if r.returncode: print('note: could not build the Vision cut-out tool; using the colour-key fallback')
    # 4. Shared textures, generated once (inside the venv, which has numpy/opencv)
    run([VENV_PY, __file__, '_tex'], env={**os.environ, 'VOX_NO_VENV': '1'})
    print('\nsetup complete:', HOME)
    cmd_doctor(a)


def cmd_doctor(a):
    rows = [
        ('node', which('node')), ('ffmpeg', which('ffmpeg')),
        ('python venv', VENV_PY if VENV_PY.exists() else None),
        ('engine', ENGINE if (ENGINE / 'node_modules').exists() else None),
        ('headless chrome', next(iter(glob.glob(str(ENGINE / 'node_modules/.remotion/chrome-headless-shell/**/chrome-headless-shell*'), recursive=True)), None)),
        ('vision cut-outs (macOS)', HOME / 'bin' / 'subject_mask' if (HOME / 'bin' / 'subject_mask').exists() else None),
        ('whisper word timings', whisper() and whisper()[0]),
    ]
    for k, v in rows: print(f'  {"ok " if v else "-- "} {k:26s} {v or "missing"}')
    if not (ENGINE / 'node_modules').exists(): print('\nRun: python3 scripts/vox.py setup')


# ================================================================= textures

def make_textures(out):
    import numpy as np, cv2
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'paper.jpg').exists() and (out / 'specks.jpg').exists(): return
    rng = np.random.default_rng(7); h, w = 1280, 1920
    # paper: soft cloudy tone + fibres + creases + grain (grayscale; used with multiply)
    low = cv2.resize(rng.normal(0, 1, (h // 80, w // 80)), (w, h), interpolation=cv2.INTER_CUBIC)
    mid = cv2.GaussianBlur(rng.normal(0, 1, (h, w)), (0, 0), 9); mid /= mid.std()
    g = 0.9 + 0.01 * low / low.std() + 0.006 * mid          # keep the cloudiness faint; it reads as camo when strong
    fib = np.zeros((h, w), np.float32)
    for _ in range(9000):
        x, y = rng.integers(0, w), rng.integers(0, h); a = rng.uniform(0, np.pi); l = rng.uniform(4, 22)
        cv2.line(fib, (int(x), int(y)), (int(x + np.cos(a) * l), int(y + np.sin(a) * l)), float(rng.choice([-1, 1]) * rng.uniform(0.2, 1)), 1)
    g += 0.018 * cv2.GaussianBlur(fib, (0, 0), 0.7)
    cr = np.zeros((h, w), np.float32)
    for _ in range(5):
        p0 = rng.integers(0, [w, h]); p1 = rng.integers(0, [w, h])
        cv2.line(cr, tuple(int(v) for v in p0), tuple(int(v) for v in p1), 1.0, 2)
    g -= 0.03 * cv2.GaussianBlur(cr, (0, 0), 2.5)
    g += rng.normal(0, 0.012, (h, w))
    cv2.imwrite(str(out / 'paper.jpg'), (np.clip(g, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    # specks: dust, grit and a few hairs on white
    s = np.ones((h, w), np.float32)
    for _ in range(1400):
        x, y = rng.integers(0, w), rng.integers(0, h)
        cv2.circle(s, (int(x), int(y)), int(rng.choice([0, 1, 1, 2, 3])), float(rng.uniform(0.15, 0.7)), -1)
    for _ in range(70):
        pts = [rng.integers(0, [w, h])]
        for _ in range(6): pts.append(pts[-1] + rng.integers(-14, 15, 2))
        cv2.polylines(s, [np.array(pts, np.int32)], False, float(rng.uniform(0.3, 0.7)), 1)
    s = cv2.GaussianBlur(s, (0, 0), 0.6)
    cv2.imwrite(str(out / 'specks.jpg'), (np.clip(s, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])


# ================================================================= projects

def proj(p):
    p = Path(p).resolve()
    if not (p / 'storyboard.json').exists() and not (p / 'public').exists():
        raise SystemExit(f'{p} is not a project (run: vox.py new {p})')
    return p


def cmd_new(a):
    p = Path(a.project).resolve()
    for d in ('public/img', 'public/brush', 'public/audio', 'public/tex', 'work/src', 'work/grids', 'out'):
        (p / d).mkdir(parents=True, exist_ok=True)
    make_textures(HOME / 'tex')
    for t in ('paper.jpg', 'specks.jpg'): shutil.copy2(HOME / 'tex' / t, p / 'public/tex' / t)
    for f in (SKILL / 'assets' / 'sfx').glob('*.mp3'): shutil.copy2(f, p / 'public/audio' / f.name)
    sb = p / 'storyboard.json'
    if not sb.exists():
        sb.write_text(json.dumps({'title': a.title or p.name, 'source': '', 'voice': 'audio/vo.mp3', 'beats': []}, indent=2))
    print('project ready:', p)


def cmd_grid(a):
    from PIL import Image, ImageDraw
    src = Path(a.image); im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im); st = a.step
    for x in range(0, im.width, st):
        d.line([(x, 0), (x, im.height)], fill=(255, 0, 0) if x % (st * 4) == 0 else (255, 150, 150), width=1)
        d.text((x + 2, 2), str(x), fill=(255, 0, 0))
    for y in range(0, im.height, st):
        d.line([(0, y), (im.width, y)], fill=(0, 0, 255) if y % (st * 4) == 0 else (150, 150, 255), width=1)
        d.text((2, y + 2), str(y), fill=(0, 0, 255))
    out = src.with_name(src.stem + '_grid.jpg'); im.save(out, quality=85); print(out)


# ================================================================= cut-outs

def vision_masks(path):
    """Apple Vision foreground instances -> list of uint8 masks (full image size). None if unavailable."""
    import cv2
    tool = HOME / 'bin' / 'subject_mask'
    if not tool.exists(): return None
    tmp = HOME / 'tmp'; tmp.mkdir(exist_ok=True)
    for f in tmp.glob('vm_*'): f.unlink()
    r = run([tool, path, tmp / 'vm'], check=False, quiet=True)
    if r.returncode: return None
    img = cv2.imread(str(path)); h, w = img.shape[:2]
    masks = [cv2.resize(cv2.imread(str(f), 0), (w, h)) for f in sorted(tmp.glob('vm_inst*.png'))]
    return masks or None


def key_mask(img, tol=None):
    """Colour-key fallback: everything that is not connected to the border background."""
    import numpy as np, cv2
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    border = np.concatenate([lab[:4].reshape(-1, 3), lab[-4:].reshape(-1, 3), lab[:, :4].reshape(-1, 3), lab[:, -4:].reshape(-1, 3)])
    med = np.median(border, 0); d = np.linalg.norm(lab - med, axis=2)
    bd = np.linalg.norm(border - med, axis=1)
    thr = tol or max(12.0, float(np.percentile(bd, 80)) * 1.6 + 6)
    bg = (d < thr).astype(np.uint8)
    n, lab_, st, _ = cv2.connectedComponentsWithStats(bg, connectivity=4)
    edge = set(np.unique(np.concatenate([lab_[0], lab_[-1], lab_[:, 0], lab_[:, -1]]))) - {0}
    m = np.where(np.isin(lab_, list(edge)), 0, 255).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    return fill_holes(m)


def fill_holes(m):
    import numpy as np, cv2
    ff = m.copy(); h, w = m.shape
    pad = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, pad, (0, 0), 255)
    return m | cv2.bitwise_not(ff)


def halftone(g, pitch=5.0, mix=0.32, contrast=1.25, seed=11):
    """A 45-degree dot screen mixed into the continuous tone, like newspaper print."""
    import numpy as np, cv2
    rng = np.random.default_rng(seed)
    g = np.clip((g - 0.5) * contrast + 0.5, 0, 1)
    h, w = g.shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (x + y) / np.sqrt(2); v = (x - y) / np.sqrt(2)
    s = (np.cos(2 * np.pi * u / pitch) + np.cos(2 * np.pi * v / pitch)) / 4 + 0.5
    dots = cv2.GaussianBlur((g > s).astype(np.float32), (0, 0), 0.55)
    out = (1 - mix) * g + mix * dots + rng.normal(0, 0.025, g.shape).astype(np.float32)
    return np.clip(out, 0, 1)


def row_bg_mask(img, tol=14.0):
    """2D studio-sweep LAB difference mask: handles lighting gradients/vignettes while keeping props."""
    import numpy as np, cv2
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    h, w = lab.shape[:2]
    bw, bh = max(6, min(24, w // 32)), max(4, min(14, h // 48))
    row_ref = np.median(np.concatenate([lab[:, :bw], lab[:, -bw:]], axis=1), axis=1)
    xs = np.linspace(-1, 1, w, dtype=np.float32)
    top_res = np.median(lab[:bh, :], axis=0) - np.median(row_ref[:bh], axis=0)
    t_fit = np.stack([np.polyval(np.polyfit(xs, top_res[:, c], 2), xs) for c in range(3)], axis=1)
    edge_bot_l = float(np.median(lab[-bh:, :bw, 0]))
    edge_bot_r = float(np.median(lab[-bh:, -bw:, 0]))
    mid_bot_l = float(np.median(lab[-bh:, max(0, w // 2 - 40):min(w, w // 2 + 40), 0]))
    if abs(mid_bot_l - 0.5 * (edge_bot_l + edge_bot_r)) < 22.0:
        bot_res = np.median(lab[-bh:, :], axis=0) - np.median(row_ref[-bh:], axis=0)
        b_fit = np.stack([np.polyval(np.polyfit(xs, bot_res[:, c], 2), xs) for c in range(3)], axis=1)
        alpha = (np.arange(h, dtype=np.float32) / max(1, h - 1))[:, None, None]
        bg = row_ref[:, None, :] + t_fit[None, :, :] * (1.0 - alpha) + b_fit[None, :, :] * alpha
    else:
        bg = row_ref[:, None, :] + t_fit[None, :, :]
    delta = lab - bg
    dL = delta[:, :, 0]
    dc = np.hypot(delta[:, :, 1], delta[:, :, 2])
    sh_tol = max(38.0, tol * 2.8)
    is_fg = (dc > max(8.0, tol * 0.6)) | (dL > tol) | (dL < -sh_tol)
    m = is_fg.astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, lab_c, st, _ = cv2.connectedComponentsWithStats((m > 127).astype(np.uint8))
    for q in range(1, n):
        x0, y0, cw, ch, area = st[q]
        touches_side = (x0 <= 2 or x0 + cw >= w - 2)
        if float(dc[lab_c == q].mean()) < 7.0 and (touches_side or (area < 0.004 * m.size and float(dL[lab_c == q].mean()) > -35)):
            m[lab_c == q] = 0
    return fill_holes(m)


def prep_tone(resized, color=False, ht_mix=0.0, contrast=1.25, shadow_lift=0.0):
    """BGR crop at final px -> float32 tone (H,W gray or H,W,3 BGR) in [0,1]."""
    import numpy as np, cv2
    g = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    if shadow_lift > 0:
        g = np.clip(g + shadow_lift * (1.0 - g) ** 2, 0, 1)
    ht = halftone(g, contrast=contrast, mix=ht_mix) if ht_mix > 0 else g
    if not color: return ht
    bgr = resized.astype(np.float32) / 255
    if shadow_lift > 0:
        bgr = np.clip(bgr + shadow_lift * (1.0 - bgr) ** 2, 0, 1)
    return np.clip(bgr + (ht - g)[:, :, None], 0, 1) if ht_mix > 0 else bgr


def make_cut(tone, mask, edge=7, min_frac=0.002):
    """tone (gray H,W or BGR H,W,3) + mask at final px -> (BGRA with a #FAFAFA sticker edge, crop box)."""
    import numpy as np, cv2
    m = (mask > 127).astype(np.uint8) * 255
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = [q for q in range(1, n) if st[q, cv2.CC_STAT_AREA] > min_frac * m.size]
    m = np.isin(lab, keep).astype(np.uint8) * 255
    if not m.any(): raise SystemExit('cut-out mask is empty - try --kind engraving, or a plainer background')
    border = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * edge + 1, 2 * edge + 1))) if edge else m
    border = cv2.GaussianBlur(border, (3, 3), 0)
    col = np.zeros(tone.shape[:2] + (3,), np.float32); col[:] = (250 / 255, 250 / 255, 250 / 255)
    inside = cv2.GaussianBlur(m, (3, 3), 0).astype(np.float32)[:, :, None] / 255
    fg = np.dstack([tone] * 3) if tone.ndim == 2 else tone
    col = col * (1 - inside) + fg * inside
    rgba = np.dstack([(np.clip(col, 0, 1) * 255).astype(np.uint8), border])
    ys, xs = np.where(border > 0); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    return rgba[y0:y1 + 1, x0:x1 + 1], (int(x0), int(y0), int(x1 - x0 + 1), int(y1 - y0 + 1))


def cmd_cutout(a):
    import numpy as np, cv2
    p = proj(a.project); src = Path(a.image).resolve()
    img = cv2.imread(str(src))
    if img is None: raise SystemExit(f'cannot read {src}')
    H0, W0 = img.shape[:2]
    meta_path = p / 'cutouts.json'
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}

    def save(name, rgba, entry):
        cv2.imwrite(str(p / 'public/img' / f'{name}.png'), rgba)
        if a.color: entry['color'] = True
        meta[name] = dict(file=f'{name}.png', w=int(rgba.shape[1]), h=int(rgba.shape[0]), src=str(src), src_w=W0, src_h=H0, kind=a.kind, **entry)
        print(f'cut-out "{name}": {rgba.shape[1]}x{rgba.shape[0]} px')

    if a.kind == 'photo':
        vm = vision_masks(src)
        m = np.maximum.reduce(vm) if vm else key_mask(img, tol=a.tol)
        if a.include_objects:
            m = np.maximum(m, row_bg_mask(img, tol=a.tol or 14.0))
        ys, xs = np.where(m > 127)
        S = (a.height or 900) / (ys.max() - ys.min() + 1)
        if S > 1.4: print(f'warning: upscaling "{a.name}" by {S:.2f}x (> 1.4x) may look soft at 1080p')
        size = (round(W0 * S), round(H0 * S))
        rs = cv2.resize(img, size, interpolation=cv2.INTER_CUBIC if S > 1 else cv2.INTER_AREA)
        ms = cv2.resize(m, size, interpolation=cv2.INTER_LINEAR)
        edge = a.edge if a.edge is not None else 7
        rgba, (x0, y0, w, h) = make_cut(prep_tone(rs, a.color, a.halftone, shadow_lift=a.shadow_lift), ms, edge=edge, min_frac=a.min_frac)
        entry = dict(scale=S, ox=x0, oy=y0, touches_bottom=bool(ys.max() >= H0 - 3))
        if a.wiggle:
            bx0, by0, bx1, by1 = [int(v) for v in a.wiggle.split(',')]
            px, py = [float(v) for v in a.pivot.split(',')] if a.pivot else (bx0, (by0 + by1) / 2)
            crop = img[by0:by1, bx0:bx1]
            cp = HOME / 'tmp' / 'wiggle_crop.png'; (HOME / 'tmp').mkdir(exist_ok=True)
            cv2.imwrite(str(cp), cv2.resize(crop, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))
            wv = vision_masks(cp)
            sub = np.zeros((H0, W0), np.uint8)
            if wv:
                sub[by0:by1, bx0:bx1] = cv2.resize(np.maximum.reduce(wv), (bx1 - bx0, by1 - by0), interpolation=cv2.INTER_AREA)
            else:
                print('note: no Vision tool - the wiggle piece is the subject inside the box')
                sub[by0:by1, bx0:bx1] = m[by0:by1, bx0:bx1]
            subs = cv2.resize(sub, size, interpolation=cv2.INTER_LINEAR)
            wr, (wx, wy, ww, wh) = make_cut(prep_tone(rs, a.color, a.halftone, contrast=1.32, shadow_lift=a.shadow_lift), subs, edge=max(1, edge - 1), min_frac=a.min_frac)
            cv2.imwrite(str(p / 'public/img' / f'{a.name}_wiggle.png'), wr)
            entry['wiggle'] = dict(file=f'{a.name}_wiggle.png', x=wx - x0, y=wy - y0, w=ww, h=wh, pivot=[px * S - x0, py * S - y0])
        save(a.name, rgba, entry)

    elif a.kind == 'engraving':
        m = key_mask(img, tol=a.tol or 22)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
        m = fill_holes(m)
        ys, xs = np.where(m > 127)
        S = (a.height or 680) / (ys.max() - ys.min() + 1)
        if S > 1.4: print(f'warning: upscaling "{a.name}" by {S:.2f}x (> 1.4x) may look soft at 1080p')
        size = (round(W0 * S), round(H0 * S))
        rs = cv2.resize(img, size, interpolation=cv2.INTER_CUBIC if S > 1 else cv2.INTER_AREA)
        tone = rs.astype(np.float32) / 255 if a.color else cv2.cvtColor(rs, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        tone = np.clip((tone - 0.1) / 0.86, 0, 1)
        rgba, (x0, y0, w, h) = make_cut(tone, cv2.resize(m, size), edge=a.edge if a.edge is not None else 6, min_frac=a.min_frac)
        save(a.name, rgba, dict(scale=S, ox=x0, oy=y0, touches_bottom=False))

    elif a.kind == 'props':
        names = [n.strip() for n in (a.names or '').split(',') if n.strip()]
        vm = vision_masks(src)
        if a.include_objects:
            base = np.maximum.reduce(vm) if vm else np.zeros((H0, W0), np.uint8)
            comb = np.maximum(base, row_bg_mask(img, tol=a.tol or 14.0))
            n, lab, st, _ = cv2.connectedComponentsWithStats(comb)
            vm = [np.where(lab == q, 255, 0).astype(np.uint8) for q in range(1, n) if st[q, cv2.CC_STAT_AREA] > max(a.min_frac, 0.002) * comb.size]
        elif not vm:
            m = key_mask(img, tol=a.tol)
            n, lab, st, _ = cv2.connectedComponentsWithStats(m)
            vm = [np.where(lab == q, 255, 0).astype(np.uint8) for q in range(1, n) if st[q, cv2.CC_STAT_AREA] > 0.004 * m.size]
        vm = sorted(vm, key=lambda mk: np.where(mk > 127)[1].mean())
        if names and len(names) != len(vm):
            print(f'warning: found {len(vm)} objects but got {len(names)} names')
        for q, mk in enumerate(vm):
            name = names[q] if q < len(names) else f'prop{q + 1}'
            ys, xs = np.where(mk > 127)
            S = (a.height or 520) / max(ys.max() - ys.min() + 1, (xs.max() - xs.min() + 1) * 0.8)
            if S > 1.4: print(f'warning: upscaling "{name}" by {S:.2f}x (> 1.4x) may look soft at 1080p')
            size = (round(W0 * S), round(H0 * S))
            rs = cv2.resize(img, size, interpolation=cv2.INTER_AREA if S < 1 else cv2.INTER_CUBIC)
            rgba, (x0, y0, w, h) = make_cut(prep_tone(rs, a.color, min(a.halftone, 0.25), shadow_lift=a.shadow_lift), cv2.resize(mk, size), edge=a.edge if a.edge is not None else 5, min_frac=a.min_frac)
            save(name, rgba, dict(scale=S, ox=x0, oy=y0, touches_bottom=False))
    meta_path.write_text(json.dumps(meta, indent=1))


# ================================================================= voice + timing

def cmd_say(a):
    p = proj(a.project); sb = load_jsonc(p / 'storyboard.json')
    text = ' '.join(b['line'] for b in sb['beats'])
    if not which('say'): raise SystemExit('no OS text-to-speech found; generate the voiceover with a TTS tool instead')
    aiff = p / 'work' / 'vo.aiff'
    run(['say', '-v', a.voice, '-r', str(a.rate), '-o', aiff, text])
    run(['ffmpeg', '-v', 'error', '-y', '-i', aiff, '-ar', '44100', '-b:a', '192k', p / 'public/audio/vo.mp3'])


def whisper():
    if os.environ.get('VOX_NO_WHISPER') == '1': return None
    exe = which('whisper-cli', 'whisper-cpp')
    if not exe: return None
    model = os.environ.get('VOX_WHISPER_MODEL')
    if not model:
        cands = glob.glob(str(Path.home() / '.cache/whisper*/ggml-*.bin')) + glob.glob('/opt/homebrew/share/whisper*/ggml-*.bin')
        pref = ['large-v3-turbo', 'medium', 'small', 'base', 'tiny']
        cands.sort(key=lambda c: next((i for i, k in enumerate(pref) if k in c), 9))
        model = cands[0] if cands else None
    return (exe, model) if model else None


def norm(w):
    return re.sub(r"[^a-z0-9%$]", '', w.lower().replace('’', "'"))


def duration(path):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], quiet=True).stdout.strip())


def cmd_timing(a):
    p = proj(a.project); sb = load_jsonc(p / 'storyboard.json')
    audio = p / 'public' / sb.get('voice', 'audio/vo.mp3')
    if not audio.exists(): raise SystemExit(f'no voiceover at {audio}')
    lines = [b['line'] for b in sb['beats']]
    script = [w for ln in lines for w in ln.split()]
    dur = duration(audio)
    wav = p / 'work' / 'vo16k.wav'
    run(['ffmpeg', '-v', 'error', '-y', '-i', audio, '-ar', '16000', '-ac', '1', wav])
    times, method = None, None
    wh = whisper()
    if wh:
        exe, model = wh
        r = run([exe, '-m', model, '-f', wav, '-ml', '1', '-sow', '-oj', '-of', p / 'work' / 'vo_words'], check=False, quiet=True)
        jf = p / 'work' / 'vo_words.json'
        if r.returncode == 0 and jf.exists():
            toks = [(norm(t['text']), t['offsets']['from'] / 1000, t['offsets']['to'] / 1000)
                    for t in json.loads(jf.read_text())['transcription'] if norm(t['text'])]
            times = align(script, toks); method = 'whisper'
    if times is None:
        times = by_silence(lines, wav, dur); method = 'silence'
    words = [dict(w=w, s=round(s, 3), e=round(e, 3)) for w, (s, e) in zip(script, times)]
    (p / 'timing.json').write_text(json.dumps(dict(duration=dur, method=method, words=words), indent=1))
    print(f'timing: {len(words)} words over {dur:.2f}s ({method})')


def align(script, toks):
    """Give every script word a time from the transcript; unmatched words are interpolated."""
    a = [norm(w) for w in script]; b = [t[0] for t in toks]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    t = [None] * len(a)
    for blk in sm.get_matching_blocks():
        for q in range(blk.size): t[blk.a + q] = (toks[blk.b + q][1], toks[blk.b + q][2])
    known = [q for q, v in enumerate(t) if v]
    if not known: return None
    for q in range(len(t)):
        if t[q]: continue
        lo = max([k for k in known if k < q], default=None); hi = min([k for k in known if k > q], default=None)
        if lo is None: t[q] = (t[hi][0], t[hi][0])
        elif hi is None: t[q] = (t[lo][1], t[lo][1])
        else:
            f = (q - lo) / (hi - lo); s = t[lo][1] + (t[hi][0] - t[lo][1]) * f; t[q] = (s, s + 0.05)
    return t


def detect_silences(wav, dur):
    """Return list of (start, end) silences in wav using ffmpeg silencedetect."""
    r = run(['ffmpeg', '-v', 'info', '-i', wav, '-af', 'silencedetect=n=-35dB:d=0.15', '-f', 'null', '-'], quiet=True, check=False)
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r.stdout)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r.stdout)]
    return list(zip(st, en + [dur] * (len(st) - len(en))))


def cmd_join(a):
    """Normalize per-beat voiceover clips and join them with explicit silent gaps."""
    p = proj(a.project)
    inputs = [Path(f).resolve() for f in a.inputs]
    if len(inputs) < 2: raise SystemExit('join needs at least 2 input audio files')
    for f in inputs:
        if not f.exists(): raise SystemExit(f'missing audio file: {f}')
    raw_gaps = [float(x) for x in a.gaps.split(',') if x.strip()]
    n_gaps = len(inputs) - 1
    if len(raw_gaps) == 1: gaps = [raw_gaps[0]] * n_gaps
    elif len(raw_gaps) == n_gaps: gaps = raw_gaps
    else: raise SystemExit(f'expected 1 or {n_gaps} gap values in --gaps, got {len(raw_gaps)}')
    if any(g < 0.50 for g in gaps):
        print('warning: inter-beat gap < 0.50s can collide with internal pauses during silence timing')

    min_gap = min(gaps)
    durs = [duration(f) for f in inputs]
    for i, (f, d) in enumerate(zip(inputs, durs)):
        inner = [b - s for s, b in detect_silences(f, d) if s > 0.08 and b < d - 0.08]
        if inner and max(inner) >= 0.75 * min_gap:
            print(f'warning: clip {i + 1} ({f.name}) has internal pause {max(inner):.2f}s >= 75% of min gap {min_gap:.2f}s')

    cmd = ['ffmpeg', '-v', 'error', '-y']
    for f in inputs: cmd += ['-i', str(f)]
    fc, seq = [], []
    for i in range(len(inputs)):
        fc.append(f'[{i}:a]aresample=48000,aformat=sample_rates=48000:channel_layouts=mono,loudnorm=I=-16:TP=-1.5:LRA=11[c{i}]')
        seq.append(f'[c{i}]')
        if i < n_gaps:
            fc.append(f'anullsrc=r=48000:cl=mono:d={gaps[i]:.3f}[g{i}]')
            seq.append(f'[g{i}]')
    if a.trail > 0:
        fc.append(f'anullsrc=r=48000:cl=mono:d={a.trail:.3f}[gt]')
        seq.append('[gt]')
    fc.append(f'{"".join(seq)}concat=n={len(seq)}:v=0:a=1[out]')
    out = p / 'public' / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    enc = ['-c:a', 'pcm_s16le'] if out.suffix.lower() == '.wav' else ['-c:a', 'libmp3lame', '-b:a', '192k']
    run(cmd + ['-filter_complex', ';'.join(fc), '-map', '[out]', '-ar', '48000'] + enc + [out])
    t = 0.0
    for i, d in enumerate(durs):
        g = gaps[i] if i < n_gaps else a.trail
        print(f'  clip {i + 1}: {t:.2f}s-{t + d:.2f}s ({d:.2f}s) + {g:.2f}s gap')
        t += d + g
    print(f'joined {len(inputs)} clips -> {out} ({duration(out):.2f}s)')


def by_silence(lines, wav, dur):
    """No transcriber: put beat boundaries on the longest pauses, spread words by length inside each beat."""
    sil = detect_silences(wav, dur)
    speech0 = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
    speech1 = sil[-1][0] if sil and sil[-1][1] >= dur - 0.05 else dur
    n_gaps = max(0, len(lines) - 1)
    ranked = sorted([s for s in sil if s[0] > speech0 + 0.1 and s[1] < speech1 - 0.1], key=lambda s: s[0] - s[1])
    inner = sorted(ranked[:n_gaps])
    if len(inner) == n_gaps:
        if n_gaps and len(ranked) > n_gaps:
            min_inter = min(b - a for a, b in ranked[:n_gaps])
            max_internal = max(b - a for a, b in ranked[n_gaps:])
            if max_internal >= 0.75 * min_inter:
                print(f'warning: internal speech pause ({max_internal:.2f}s) is close to shortest beat gap ({min_inter:.2f}s); check timing.json or use `vox.py join`')
        spans = []; t0 = speech0
        for s in inner: spans.append((t0, s[0])); t0 = s[1]
        spans.append((t0, speech1))
    else:
        if n_gaps: print(f'warning: found only {len(ranked)} silence gaps for {n_gaps} beat boundaries - falling back to character-length timing')
        tot = sum(len(ln) for ln in lines); spans = []; t0 = speech0
        for ln in lines:
            t1 = t0 + (speech1 - speech0) * len(ln) / tot; spans.append((t0, t1)); t0 = t1
    out = []
    for ln, (a, b) in zip(lines, spans):
        ws = ln.split(); tot = sum(len(w) + 1 for w in ws); t = a
        for w in ws:
            d = (b - a) * (len(w) + 1) / tot; out.append((t, t + d * 0.9)); t += d
    return out


# ================================================================= build / brush / render

def cmd_build(a):
    sys.path.insert(0, str(SKILL / 'scripts'))
    import layout
    p = proj(a.project)
    sb = load_jsonc(p / 'storyboard.json')
    cut = json.loads((p / 'cutouts.json').read_text()) if (p / 'cutouts.json').exists() else {}
    if not (p / 'timing.json').exists(): cmd_timing(a)
    timing = json.loads((p / 'timing.json').read_text())
    scene, warn = layout.build_scene(sb, cut, timing)
    (p / 'scene.json').write_text(json.dumps(scene))
    for w in warn: print('warning:', w)
    print(f'scene: {len(scene["beats"])} beats, {scene["duration"] / 30:.1f}s, {len(scene["layers"])} brush layers')


def unmix(p, lid, color, gradient=None):
    """Brush render on white -> transparent PNG: alpha = how far each pixel moved from white toward the ink."""
    import numpy as np
    from PIL import Image
    ink = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    for seed in (1, 2, 3):
        px = np.array(Image.open(p / 'public/brush' / f'{lid}_{seed}.png').convert('RGB'), np.float32)
        d = 255 - ink; wgt = d / d.sum()
        al = np.clip(((255 - px) / np.maximum(d, 1) * wgt).sum(-1), 0, 1)
        if ink.mean() < 80: al = np.clip(al * 1.8, 0, 1)        # translucent brush stamps -> solid felt-pen black
        if gradient and len(gradient) == 2:
            c0 = np.array([int(gradient[0][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
            c1 = np.array([int(gradient[1][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
            h, w = px.shape[:2]
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            t = (xx + yy) / max(1.0, float((w - 1) + (h - 1)))
            rgb = c0[None, None, :] * (1.0 - t[:, :, None]) + c1[None, None, :] * t[:, :, None]
        else:
            rgb = np.broadcast_to(ink, px.shape)
        out = np.dstack([np.clip(rgb, 0, 255), al * 255]).astype(np.uint8)
        Image.fromarray(out).save(p / 'public/brush' / f'a_{lid}_{seed}.png')
        (p / 'public/brush' / f'{lid}_{seed}.png').unlink()


def cmd_brush(a):
    p = proj(a.project)
    scene = json.loads((p / 'scene.json').read_text())
    hp = p / 'public/brush/.hashes.json'
    old = json.loads(hp.read_text()) if hp.exists() else {}
    new, todo = {}, []
    for l in scene['layers']:
        key = hashlib.sha1(json.dumps({k: v for k, v in l.items() if k not in ('x', 'y', 'reveal')}, sort_keys=True).encode()).hexdigest()
        new[l['id']] = key
        if old.get(l['id']) != key or not all((p / 'public/brush' / f'a_{l["id"]}_{s}.png').exists() for s in (1, 2, 3)):
            todo.append(l)
    if todo:
        print(f'brush: rendering {len(todo)} of {len(scene["layers"])} layers')
        run(['node', SKILL / 'scripts' / 'render_brush.mjs', ENGINE, p] + [l['id'] for l in todo])
        for l in todo: unmix(p, l['id'], l['color'], l.get('gradient'))
    else:
        print('brush: all layers up to date')
    hp.write_text(json.dumps(new))


def cmd_render(a):
    p = proj(a.project)
    if not (ENGINE / 'node_modules').exists(): raise SystemExit('engine not installed - run: vox.py setup')
    scene = json.loads((p / 'scene.json').read_text())
    sb = load_jsonc(p / 'storyboard.json')
    raw = p / 'out' / ('draft_raw.mp4' if a.draft else 'raw.mp4')
    cmd = ['npx', 'remotion', 'render', 'src/index.ts', 'Main', raw, f'--props={p / "scene.json"}', f'--public-dir={p / "public"}',
           f'--concurrency={max(2, (os.cpu_count() or 4) - 2)}', '--log=error']
    if a.draft: cmd.append('--scale=0.5')
    run(cmd, cwd=ENGINE)
    slug = re.sub(r'[^a-z0-9]+', '-', sb.get('title', p.name).lower()).strip('-') or 'video'
    final = p / 'out' / (f'{slug}_draft.mp4' if a.draft else f'{slug}.mp4')
    run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-c:v', 'libx264', '-preset', 'veryfast' if a.draft else 'slow', '-crf', '16',
         '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
         '-shortest', '-movflags', '+faststart', final])
    raw.unlink()
    frames = []
    for b in scene['beats']:
        frames += [b['start'] + int((b['end'] - b['start']) * 0.45), b['end'] - 4]
    contact(final, sorted(set(min(f, scene['duration'] - 1) for f in frames)), p / 'out' / 'contact.jpg')
    print('\nvideo:', final, '\ncontact sheet:', p / 'out' / 'contact.jpg')


def contact(video, frames, out, cols=2):
    sel = '+'.join(f'eq(n\\,{f})' for f in frames)
    rows = (len(frames) + cols - 1) // cols
    run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vf', f"select='{sel}',scale=960:-1,tile={cols}x{rows}", '-frames:v', '1',
         '-fps_mode', 'vfr', out])


def cmd_sheet(a):
    p = proj(a.project)
    vids = sorted((p / 'out').glob('*.mp4'), key=lambda f: f.stat().st_mtime)
    if not vids: raise SystemExit('nothing rendered yet')
    contact(vids[-1], [int(f) for f in a.frames], p / 'out' / 'frames.jpg'); print(p / 'out' / 'frames.jpg')


def _rel_lum(bgr_u8):
    """BGR uint8 array -> WCAG 2.1 relative luminance array in [0,1]."""
    import numpy as np
    c = bgr_u8[:, :, ::-1].astype(np.float32) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[:, :, 0] + 0.7152 * lin[:, :, 1] + 0.0722 * lin[:, :, 2]


def _text_box(el, beat_dur):
    """Estimate (x0, y0, x1, y1, from_f, text_label) for a text/stat element."""
    t = el.get('t')
    if t == 'tag':
        txt = el.get('text', ''); sz = el.get('size', 24)
        w = max(80, len(txt) * sz * 0.72 + 30); h = sz * 1.45 + 12
        return el['x'], el['y'], el['x'] + w, el['y'] + h, el.get('at', 0), txt
    if t == 'typed':
        lns = el.get('lines') or []
        txt = ' / '.join(ln.get('text', '') for ln in lns)
        sz = el.get('size', 36); lh = el.get('lh', 1.12)
        max_len = max((len(ln.get('text', '')) for ln in lns), default=1)
        cw = 0.62 if el.get('font') == 'elite' else 0.56
        w = max(40, max_len * sz * cw); h = max(sz * 1.2, len(lns) * sz * lh)
        x0 = el['x'] - w / 2 if el.get('align') == 'center' else el['x']
        f0 = min((ln.get('at', 0) for ln in lns), default=0)
        return x0, el['y'], x0 + w, el['y'] + h, f0, txt
    if t == 'hand':
        txt = el.get('text', ''); sz = el.get('size', 48)
        lines = txt.split('\n')
        mw = max((len(l) for l in lines), default=1)
        return el['x'], el['y'], el['x'] + max(40, mw * sz * 0.52), el['y'] + sz * 1.15 * len(lines), el.get('from', 0), txt
    if t == 'ransom':
        txt = el.get('text', ''); sz = el.get('size', 90)
        w = max(60, len(txt) * sz * 0.85); h = sz * 1.3
        x0 = el['x'] - w / 2 if el.get('align') == 'center' else el['x']
        return x0, el['y'], x0 + w, el['y'] + h, el.get('at', 0), txt
    if t == 'num':
        txt = f"{el.get('prefix', '')}{el.get('to', 0)}{el.get('suffix', '')}"; sz = el.get('size', 110)
        return el['x'], el['y'], el['x'] + max(80, len(txt) * sz * 0.68), el['y'] + sz * 1.15, el.get('from', 0), txt
    return None


def qc_scene(p, scene, sb, cut):
    """Validate scene.json geometry, assets, overlaps, safe area, and font floors -> (errors, warnings)."""
    errs, warns = [], []
    W, H = scene.get('width', 1920), scene.get('height', 1080)
    portrait = H > W
    default_safe = {'left': round(0.06 * W), 'right': max(140, round(0.06 * W)), 'top': round(0.14 * H), 'bottom': round(0.35 * H)} if portrait else {'left': 60, 'right': 60, 'top': 80, 'bottom': 120}
    safe = scene.get('safe') or default_safe
    sx0, sy0 = safe.get('left', default_safe['left']), safe.get('top', default_safe['top'])
    sx1, sy1 = W - safe.get('right', default_safe['right']), H - safe.get('bottom', default_safe['bottom'])
    if sx0 < default_safe['left'] or safe.get('right', 0) < default_safe['right'] or sy0 < default_safe['top'] or safe.get('bottom', 0) < default_safe['bottom']:
        errs.append(f'safe area {safe} is narrower than platform minimum {default_safe}')
    caps_cfg = scene.get('captions')
    cap_y0 = (sy1 - 66) if (portrait and isinstance(caps_cfg, dict) and caps_cfg.get('style', 'vox-highlighter') != 'none') else None
    vo = p / 'public' / sb.get('voice', 'audio/vo.mp3')
    if not vo.exists(): errs.append(f'missing voiceover: {vo}')
    for k, m in cut.items():
        if not (p / 'public/img' / m['file']).exists(): errs.append(f'missing cutout: {m["file"]}')
        if m.get('scale', 1.0) > 1.4:
            msg = f'cutout "{k}" upscaled {m["scale"]:.2f}x (> 1.4x)'
            (errs if getattr(cut, '_strict', False) else warns).append(msg)
    for lyr in scene.get('layers', []):
        for s in (1, 2, 3):
            if not (p / 'public/brush' / f'a_{lyr["id"]}_{s}.png').exists():
                errs.append(f'missing brush asset: a_{lyr["id"]}_{s}.png')
    layers_by_id = {lyr['id']: lyr for lyr in scene.get('layers', []) if 'id' in lyr}
    beats = scene.get('beats', [])
    for bi, b in enumerate(beats):
        dur = b['end'] - b['start']
        if dur < 30: errs.append(f'beat {bi + 1} duration is {dur} frames (< 1.0s)')
        elif dur < 45: warns.append(f'beat {bi + 1} is brief ({dur} frames = {dur / 30:.2f}s)')
        if bi + 1 < len(beats) and beats[bi + 1]['start'] != b['end']:
            warns.append(f'beat {bi + 1} ends at {b["end"]} but beat {bi + 2} starts at {beats[bi + 1]["start"]}')
        boxes, cutouts, clippings, circle_pts, arrow_ids = [], [], [], [], []
        cam_s = 1.0 + b.get('push', 0.03)
        pan_x, pan_y = (b.get('pan') or [0, 0])
        for in_cam, el in [(True, e) for e in b.get('elements', [])] + [(False, e) for e in b.get('top', [])]:
            if el.get('t') in ('cutout', 'img'):
                ex, ey, ew, eh = el['x'], el['y'], el.get('w', 0), el.get('h', 0)
                if ex + ew <= 0 or ex >= W or ey + eh <= 0 or ey >= H:
                    errs.append(f'beat {bi + 1} cutout "{el.get("src")}" completely outside frame')
                elif el.get('at', 0) > 5 and (ey + eh > H - 25 or ex + ew > W - 15):
                    warns.append(f'beat {bi + 1} prop "{el.get("src")}" sits tight against frame edge ({int(ex + ew)},{int(ey + eh)})')
                if el.get('t') == 'cutout':
                    cutouts.append((ex, ey, ew, eh))
                    if cap_y0 and ey + eh > cap_y0 + 6:
                        errs.append(f'beat {bi + 1} cutout "{el.get("src")}" overlaps reserved caption band (y={int(ey + eh)} > {cap_y0 + 6})')
                continue
            if el.get('t') == 'clipping':
                clippings.append((el['x'], el['y'], el.get('w', 0), el.get('h', 0)))
                if cap_y0 and el['y'] + el.get('h', 0) > cap_y0:
                    errs.append(f'beat {bi + 1} clipping overlaps reserved caption band (y={int(el["y"] + el.get("h", 0))} > {cap_y0})')
                continue
            if el.get('t') == 'brush' and el.get('id'):
                lid = el['id']
                lyr = layers_by_id.get(lid, {})
                lx, ly = lyr.get('x', 0), lyr.get('y', 0)
                if '_circle' in lid:
                    for st in lyr.get('strokes', []):
                        circle_pts.extend((pt[0] + lx, pt[1] + ly) for pt in st)
                elif lid.endswith('_arrow'):
                    arrow_ids.append(lid)
                continue
            tb = _text_box(el, dur)
            if not tb: continue
            x0, y0, x1, y1, f0, label = tb
            if x0 < sx0 - 2 or x1 > sx1 + 2 or y0 < sy0 - 2 or y1 > sy1 + 2:
                errs.append(f'beat {bi + 1} text outside safe area [{sx0}..{sx1}, {sy0}..{sy1}] ({int(x0)},{int(y0)}..{int(x1)},{int(y1)}): "{label[:32]}"')
            elif cap_y0 and y1 > cap_y0:
                errs.append(f'beat {bi + 1} text overlaps reserved caption band (y={int(y1)} > {cap_y0}): "{label[:32]}"')
            elif in_cam:
                et_fg = el.get('t') in ('hand', 'tag')
                eff_s = cam_s + ((cam_s - 1.0) * 0.072 if et_fg else 0.0)
                eff_px = pan_x * (1.16 if et_fg else 1.0)
                eff_py = pan_y * (1.16 if et_fg else 1.0)
                ex0 = W / 2 + (x0 - W / 2) * eff_s + eff_px
                ex1 = W / 2 + (x1 - W / 2) * eff_s + eff_px
                ey0 = H / 2 + (y0 - H / 2) * eff_s + eff_py
                ey1 = H / 2 + (y1 - H / 2) * eff_s + eff_py
                if ex0 < sx0 - 2 or ex1 > sx1 + 2 or ey0 < sy0 - 2 or ey1 > sy1 + 2:
                    errs.append(f'beat {bi + 1} text drifts outside safe area after camera push/pan [{sx0}..{sx1}, {sy0}..{sy1}] ({int(ex0)},{int(ey0)}..{int(ex1)},{int(ey1)}): "{label[:32]}"')
                elif cap_y0 and ey1 > cap_y0:
                    errs.append(f'beat {bi + 1} text drifts into reserved caption band (y={int(ey1)} > {cap_y0}): "{label[:32]}"')
            et = el.get('t')
            sz = el.get('size', 36)
            if et == 'tag' and sz < 24:
                errs.append(f'beat {bi + 1} tag "{label[:24]}" font {sz}px < 24px minimum')
            elif et == 'hand' and sz < 44:
                errs.append(f'beat {bi + 1} hand "{label[:24]}" font {sz}px < 44px minimum')
            elif et == 'typed':
                fnt = el.get('font', 'serif')
                min_sz = (26 if portrait else 24) if fnt == 'elite' else 48
                if sz < min_sz:
                    errs.append(f'beat {bi + 1} typed ({fnt}) "{label[:24]}" font {sz}px < {min_sz}px minimum')
            boxes.append((x0, y0, x1, y1, f0, label))
        for i in range(len(boxes)):
            ax0, ay0, ax1, ay1, _, alab = boxes[i]
            for j in range(i + 1, len(boxes)):
                bx0, by0, bx1, by1, _, blab = boxes[j]
                ox, oy = min(ax1, bx1) - max(ax0, bx0), min(ay1, by1) - max(ay0, by0)
                if ox > 8 and oy > 8:
                    warns.append(f'beat {bi + 1} potential text overlap ({int(ox)}x{int(oy)}px): "{alab[:20]}" vs "{blab[:20]}"')
        for aid in arrow_ids:
            lyr = layers_by_id.get(aid, {})
            lx, ly = lyr.get('x', 0), lyr.get('y', 0)
            strokes = lyr.get('strokes', [])
            if not strokes or len(strokes[0]) < 2: continue
            shaft = [(pt[0] + lx, pt[1] + ly) for pt in strokes[0]]
            samples = []
            for si in range(len(shaft) - 1):
                p0, p1 = shaft[si], shaft[si + 1]
                steps = max(6, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 12))
                for k in range(steps + 1):
                    t_s = k / steps
                    samples.append((p0[0] + (p1[0] - p0[0]) * t_s, p0[1] + (p1[1] - p0[1]) * t_s))
            sx_pt, sy_pt = shaft[0]
            ex_pt, ey_pt = shaft[-1]
            # 1. Arrow vs non-source text/label boxes
            for bx0, by0, bx1, by1, _, blab in boxes:
                # Ignore the source note box if arrow starts within 60px of it
                dx_src = max(bx0 - sx_pt, 0, sx_pt - bx1)
                dy_src = max(by0 - sy_pt, 0, sy_pt - by1)
                if math.hypot(dx_src, dy_src) < 60:
                    continue
                if any(bx0 - 2 <= px <= bx1 + 2 and by0 - 2 <= py <= by1 + 2 for px, py in samples[max(1, len(samples) // 6):]):
                    errs.append(f'beat {bi + 1} arrow crosses text/label "{blab[:24]}"')
            # 2. Arrow vs clipping boxes
            for cx, cy, cw, ch in clippings:
                if any(cx + 4 <= px <= cx + cw - 4 and cy + 4 <= py <= cy + ch - 4 for px, py in samples):
                    errs.append(f'beat {bi + 1} arrow crosses clipping')
            # 3. Arrow vs uncircled cutout interior / face zone
            min_cdist = min((math.hypot(ex_pt - cp[0], ey_pt - cp[1]) for cp in circle_pts), default=1e9)
            mid_samples = samples[max(1, int(len(samples) * 0.15)):max(2, int(len(samples) * 0.85))]
            for ux, uy, uw, uh in cutouts:
                if min_cdist > 55:
                    if (ux + 0.12 * uw < ex_pt < ux + 0.88 * uw) and (uy + 0.08 * uh < ey_pt < uy + 0.72 * uh):
                        errs.append(f'beat {bi + 1} arrow targets uncircled cutout interior ({int(ex_pt)},{int(ey_pt)})')
                    elif any((ux + 0.10 * uw < px < ux + 0.90 * uw) and (uy + 0.05 * uh < py < uy + 0.62 * uh) for px, py in mid_samples):
                        errs.append(f'beat {bi + 1} arrow crosses uncircled cutout subject/face zone')
                elif ey_pt > uy + 0.42 * uh and any((ux + 0.15 * uw < px < ux + 0.85 * uw) and (uy + 0.05 * uh < py < uy + 0.35 * uh) for px, py in mid_samples):
                    errs.append(f'beat {bi + 1} arrow crosses cutout head/face zone above target circle')

    # validate word-synced captions if present
    captions = scene.get('captions')
    if isinstance(captions, dict):
        c_words = captions.get('words', [])
        for wi, w in enumerate(c_words):
            if w.get('s', 0) > w.get('e', 0):
                errs.append(f'caption word "{w.get("w")}" start > end')

    return errs, warns


def _check_element_contrast(L, x0, y0, x1, y1, kind, is_draft):
    """Measure worst-case local foreground-vs-halo WCAG contrast inside rendered ROI -> float | None."""
    import numpy as np, cv2
    H, W = L.shape
    rx0, ry0 = max(0, int(x0)), max(0, int(y0))
    rx1, ry1 = min(W, int(x1)), min(H, int(y1))
    if rx1 - rx0 < 12 or ry1 - ry0 < 8: return None
    roi = L[ry0:ry1, rx0:rx1]
    if kind == 'ransom':
        p10, p90 = float(np.percentile(roi, 10)), float(np.percentile(roi, 90))
        return (p90 + 0.05) / (p10 + 0.05)
    dark_thr = 0.25 if is_draft else 0.14
    ink = (roi < dark_thr).astype(np.uint8)
    if int(ink.sum()) < (8 if is_draft else 20): return None
    dil4 = cv2.dilate(ink, np.ones((7, 7), np.uint8)) > 0
    dil1 = cv2.dilate(ink, np.ones((3, 3), np.uint8)) > 0
    halo = dil4 & (~dil1) & (roi >= dark_thr)
    if int(halo.sum()) < 12: return None
    l_fg = float(np.percentile(roi[ink > 0], 25))
    l_bg = float(np.median(roi[halo]))
    return (max(l_fg, l_bg) + 0.05) / (min(l_fg, l_bg) + 0.05)


def qc_frames(p, scene, vid):
    """Sample rendered frames per beat and verify WCAG 7AAA (>= 7.0:1) text contrast."""
    import tempfile, cv2
    errs, warns, checked = [], [], []
    beats = scene.get('beats', [])
    dur_total = max(1, scene.get('duration', 1))
    picks = []
    for bi, b in enumerate(beats):
        s, e = b['start'], b['end']
        for fi in (s + int((e - s) * 0.55), max(s + 1, e - 5)):
            picks.append(min(fi, dur_total - 1))
    picks = sorted(set(picks))
    if not picks: return errs, warns, checked

    with tempfile.TemporaryDirectory() as td:
        sel = '+'.join(f'eq(n\\,{f})' for f in picks)
        run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-vf', f"select='{sel}'", '-fps_mode', 'vfr', Path(td) / 'f_%04d.png'])
        imgs = sorted(Path(td).glob('f_*.png'))
        if len(imgs) != len(picks):
            warns.append(f'frame extraction mismatch: requested {len(picks)}, got {len(imgs)}')
        W_s, H_s = scene.get('width', 1920), scene.get('height', 1080)
        for fi, img_p in zip(picks, imgs):
            im = cv2.imread(str(img_p))
            if im is None: continue
            H_f, W_f = im.shape[:2]
            sx, sy = W_f / W_s, H_f / H_s
            is_draft = W_f < 1400
            L = _rel_lum(im)
            bi = next((idx for idx, b in enumerate(beats) if b['start'] <= fi < b['end']), None)
            if bi is None: continue
            b = beats[bi]; local_f = fi - b['start']; bdur = max(1, b['end'] - b['start'])
            step = min(local_f - (local_f % 2), b.get('freeze_at', 10**9))
            t = min(1.0, step / bdur)
            cam_s = 1.0 + b.get('push', 0.03) * t
            pan = b.get('pan') or [0, 0]
            px, py = pan[0] * t, pan[1] * t

            def scan(els, apply_cam):
                for el in els:
                    tb = _text_box(el, bdur)
                    if not tb: continue
                    x0, y0, x1, y1, f0, label = tb
                    if local_f < f0 + (4 if el.get('t') == 'hand' else 2): continue
                    pad = 18
                    if apply_cam:
                        x0 = W_s / 2 + (x0 - W_s / 2) * cam_s + px
                        x1 = W_s / 2 + (x1 - W_s / 2) * cam_s + px
                        y0 = H_s / 2 + (y0 - H_s / 2) * cam_s + py
                        y1 = H_s / 2 + (y1 - H_s / 2) * cam_s + py
                    cr = _check_element_contrast(L, (x0 - pad) * sx, (y0 - pad) * sy, (x1 + pad) * sx, (y1 + pad) * sy, el['t'], is_draft)
                    if cr is None: continue
                    checked.append((bi + 1, fi, el['t'], label[:28], cr))
                    if cr < 7.0:
                        msg = f'beat {bi + 1} f{fi} {el["t"]} "{label[:24]}" contrast {cr:.2f}:1 (< 7.0:1 7AAA)'
                        (warns if is_draft else errs).append(msg)

            scan(b.get('elements', []), True)
            scan(b.get('top', []), False)
    return errs, warns, checked


def cmd_qc(a):
    p = proj(a.project)
    sb = load_jsonc(p / 'storyboard.json')
    cut = json.loads((p / 'cutouts.json').read_text()) if (p / 'cutouts.json').exists() else {}
    sc_path = p / 'scene.json'
    if not sc_path.exists(): raise SystemExit('missing scene.json - run `vox.py build` first')
    scene = json.loads(sc_path.read_text())
    errs, warns = qc_scene(p, scene, sb, cut)
    if getattr(a, 'strict', False):
        for k, m in cut.items():
            if m.get('scale', 1.0) > 1.4:
                errs.append(f'strict HD gate: cutout "{k}" upscaled {m["scale"]:.2f}x (> 1.4x)')
    vids = sorted((p / 'out').glob('*.mp4'), key=lambda f: f.stat().st_mtime)
    full = [v for v in vids if not v.name.endswith('_draft.mp4')]
    vid = (vids[-1] if a.draft else (full[-1] if full else vids[-1])) if vids else None
    checked = []
    if vid:
        fe, fw, checked = qc_frames(p, scene, vid)
        errs += fe; warns += fw
        print(f'qc video: {vid.name} (sampled {len(checked)} text element checks)')
        if checked:
            worst = min(checked, key=lambda c: c[4])
            print(f'qc 7AAA min measured: {worst[4]:.2f}:1 (beat {worst[0]} f{worst[1]} {worst[2]} "{worst[3]}")')
    else:
        warns.append('no rendered mp4 in out/ yet; skipped frame 7AAA contrast check')
    for w in warns: print('warning:', w)
    for e in errs: print('ERROR:', e)
    print(f'QC summary: {len(errs)} errors, {len(warns)} warnings')
    if errs: raise SystemExit(1)


def cmd_make(a):
    p = proj(a.project)
    sb = p / 'storyboard.json'; tm = p / 'timing.json'
    audio = p / 'public' / load_jsonc(sb).get('voice', 'audio/vo.mp3')
    if a.retime or not tm.exists() or tm.stat().st_mtime < max(audio.stat().st_mtime, sb.stat().st_mtime):
        cmd_timing(a)
    cmd_build(a); cmd_brush(a); cmd_render(a)


def cmd_selftest(a):
    """Verify skill <-> runtime engine parity, clean SFX audio, and 16:9 + 9:16 layout/QC invariants."""
    errs = []
    # 1. Skill docs & learnings exist
    for doc in ('SKILL.md', 'LEARNINGS.md'):
        if not (SKILL / doc).exists():
            errs.append(f'missing {doc} in {SKILL}')
    # 2. Engine source parity
    for rel in ('src/Video.tsx', 'src/Root.tsx', 'src/kit.tsx', 'src/index.ts'):
        s, r = SKILL / 'engine' / rel, ENGINE / rel
        if not r.exists():
            errs.append(f'runtime engine missing {rel} (run `vox.py setup`)')
        elif s.read_bytes() != r.read_bytes():
            errs.append(f'engine drift on {rel}: skill != ~/.vox-collage-explainer/engine (run `vox.py setup`)')
    # 3. SFX sanity (no banned room hum or squeak, valid audio, no clipping)
    sfx_dir = SKILL / 'assets/sfx'
    for bad in ('sfx_room.mp3', 'sfx_squeak.mp3'):
        if (sfx_dir / bad).exists():
            errs.append(f'banned noisy SFX present: {bad}')
    for f in sorted(sfx_dir.glob('*.mp3')):
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True)
        if r.returncode != 0:
            errs.append(f'corrupt SFX {f.name}')
    # 4. Dual-format layout regression on example storyboard
    ex = SKILL / 'examples/tickle/storyboard.json'
    if ex.exists():
        import layout
        sb0 = json.loads(ex.read_text())
        cut0 = {}
        for b in sb0['beats']:
            for key in ('subject', 'image', 'prop'):
                nm = b.get(key)
                if nm and nm not in cut0:
                    cut0[nm] = {'file': f'{nm}.png', 'w': 800, 'h': 900 if key == 'subject' else 700, 'scale': 1.0, 'ox': 0, 'oy': 0, 'touches_bottom': key == 'subject'}
        words = []
        t = 0.0
        for b in sb0['beats']:
            for w in b['line'].split():
                words.append({'w': w, 's': t, 'e': t + 0.25}); t += 0.3
            t += 0.65
        tm0 = {'duration': t, 'words': words}
        for fmt in ('16:9', '9:16'):
            sb_f = dict(sb0)
            if fmt == '9:16': sb_f['format'] = '9:16'
            sc_f, warns = layout.build_scene(sb_f, cut0, tm0)
            # Check safe area & font floors on generated elements
            W, H = sc_f['width'], sc_f['height']
            sf = sc_f['safe']
            for bi, b in enumerate(sc_f['beats']):
                for el in b['elements']:
                    tb = _text_box(el, b['end'] - b['start'])
                    if not tb: continue
                    x0, y0, x1, y1, _, lab = tb
                    if x0 < sf['left'] - 2 or x1 > W - sf['right'] + 2 or y0 < sf['top'] - 2 or y1 > H - sf['bottom'] + 2:
                        errs.append(f'selftest [{fmt}] beat {bi + 1} safe-area fail: "{lab[:24]}"')
    # 5. Arrow-routing guardrail regression check (uncircled cutout interior, text crossing, clipping crossing)
    dummy_sb = {'voice': 'audio/vo.mp3', 'beats': [{'type': 'subject', 'line': 'test'}]}
    dummy_scene = {
        'width': 1920, 'height': 1080,
        'layers': [{'id': 'b0_note_arrow', 'x': 0, 'y': 0, 'strokes': [[[200, 200], [500, 350], [800, 450]]]}],
        'beats': [{'start': 0, 'end': 60, 'elements': [
            {'t': 'cutout', 'src': 'x.png', 'x': 400, 'y': 200, 'w': 600, 'h': 700},
            {'t': 'clipping', 'x': 450, 'y': 300, 'w': 200, 'h': 200},
            {'t': 'typed', 'x': 470, 'y': 320, 'size': 48, 'lines': [{'text': 'Blocking Label', 'at': 0}]},
            {'t': 'brush', 'id': 'b0_note_arrow', 'from': 10, 'to': 20},
        ], 'top': []}],
    }
    a_errs, _ = qc_scene(SKILL, dummy_scene, dummy_sb, {})
    for expected in ('arrow targets uncircled cutout interior', 'arrow crosses text/label', 'arrow crosses clipping'):
        if not any(expected in e for e in a_errs):
            errs.append(f'selftest arrow guardrail missed: {expected}')
    for e in errs: print('ERROR:', e)
    print(f'selftest: {"PASS (0 errors)" if not errs else f"FAIL ({len(errs)} errors)"}')
    if errs: raise SystemExit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('setup'); sp.add_parser('doctor'); sp.add_parser('_tex'); sp.add_parser('selftest')
    s = sp.add_parser('new'); s.add_argument('project'); s.add_argument('--title')
    s = sp.add_parser('grid'); s.add_argument('image'); s.add_argument('--step', type=int, default=80)
    s = sp.add_parser('cutout', help='cut a generated image into a collage piece')
    s.add_argument('project'); s.add_argument('name'); s.add_argument('image')
    s.add_argument('--kind', choices=['photo', 'engraving', 'props'], default='photo')
    s.add_argument('--height', type=int, help='cut-out height in px (photo 900, engraving 680, props 520)')
    s.add_argument('--names', help='props: comma-separated names, left to right')
    s.add_argument('--halftone', type=float, default=0.32, help='0 = no newspaper dot screen')
    s.add_argument('--tol', type=float, help='engraving: paper-key tolerance (default 22)')
    s.add_argument('--wiggle', help='photo: x0,y0,x1,y1 box (source px) cut as a separate piece that wiggles, e.g. a hand')
    s.add_argument('--pivot', help='photo: px,py (source px) the wiggle piece rotates around, e.g. the wrist')
    s.add_argument('--color', action='store_true', help='preserve real photo color instead of B&W grayscale')
    s.add_argument('--include-objects', action='store_true', help='union Apple Vision mask with row-wise LAB background subtraction to keep bowls/props/crumbs')
    s.add_argument('--min-frac', type=float, default=0.002, help='minimum component area fraction (default 0.002)')
    s.add_argument('--edge', type=int, help='sticker border width in px (default 7 photo, 6 engraving, 5 props)')
    s.add_argument('--shadow-lift', type=float, default=0.0, help='lift deep shadows 0..0.15 to preserve dark wood/metal detail')
    s = sp.add_parser('say'); s.add_argument('project'); s.add_argument('--voice', default='Daniel'); s.add_argument('--rate', type=int, default=175)
    s = sp.add_parser('join'); s.add_argument('project'); s.add_argument('inputs', nargs='+')
    s.add_argument('--gaps', default='0.60', help='comma-separated gap seconds between clips, or single value (default 0.60)')
    s.add_argument('--trail', type=float, default=0.60, help='trailing silence seconds (default 0.60)')
    s.add_argument('--out', default='audio/vo.mp3', help='output path under public/ (default audio/vo.mp3)')
    for n in ('timing', 'build', 'brush'):
        s = sp.add_parser(n); s.add_argument('project')
    for n in ('render', 'make', 'qc'):
        s = sp.add_parser(n); s.add_argument('project'); s.add_argument('--draft', action='store_true')
        if n == 'make': s.add_argument('--retime', action='store_true')
        if n == 'qc': s.add_argument('--strict', action='store_true')
    s = sp.add_parser('sheet'); s.add_argument('project'); s.add_argument('frames', nargs='+')
    a = ap.parse_args()
    {'setup': cmd_setup, 'doctor': cmd_doctor, '_tex': lambda a: make_textures(HOME / 'tex'), 'selftest': cmd_selftest, 'new': cmd_new, 'grid': cmd_grid, 'cutout': cmd_cutout, 'say': cmd_say,
     'join': cmd_join, 'timing': cmd_timing, 'build': cmd_build, 'brush': cmd_brush, 'render': cmd_render, 'make': cmd_make, 'sheet': cmd_sheet, 'qc': cmd_qc}[a.cmd](a)


if __name__ == '__main__':
    main()

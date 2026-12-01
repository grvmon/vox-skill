#!/usr/bin/env python3
"""vox.py - the vox-ank collage explainer pipeline.

  setup                      install the render engine + Python deps into ~/.vox-ank (once)
  doctor                     show what is installed / missing
  new <project> [--title T]  start a project folder (textures, sound effects, skeleton storyboard)
  grid <image> [--step 80]   write <image>_grid.jpg with pixel coordinates, for picking points
  cutout <project> <name> <image> --kind photo|engraving|props [...]
                             cut a generated image into a collage piece (supports B&W, color, halftone-color, duotone)
  say <project>              fallback voiceover with the OS text-to-speech (macOS `say`)
  timing <project>           word timings for the voiceover, aligned to the storyboard lines
  build <project>            storyboard.json -> scene.json (layout, brush layers, sound cues)
  debug <project>            render fast Pillow wireframe (<project>/out/layout_debug.jpg) without Chrome
  check <project> [--strict] run automated QA checks on timing, bounds, safe-zones, and cutouts
  brush <project>            render the p5.brush layers that changed
  render <project> [--draft] render the video + final mp4 + contact sheet (supports --beat N)
  make <project> [--draft]   timing (if needed) + build + check + brush + render
  studio <project>           open interactive Remotion Studio for <project>/scene.json
  sheet <project> F1 F2 ...  contact sheet of specific frames from the last render
"""
import os, sys, json, shutil, subprocess, hashlib, re, difflib, glob, argparse, platform
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
HOME = Path(os.environ.get('VOX_ANK_HOME') or os.environ.get('VOX_HOME') or Path.home() / '.vox-ank')
VENV_PY = HOME / 'venv' / 'bin' / 'python3'
ENGINE = HOME / 'engine'

# Re-run inside the private venv (numpy, opencv, pillow) once setup has created it.
if VENV_PY.exists() and Path(sys.prefix).resolve() != (HOME / 'venv').resolve() and os.environ.get('VOX_NO_VENV') != '1':
    os.execv(str(VENV_PY), [str(VENV_PY), __file__] + sys.argv[1:])


def run(cmd, cwd=None, check=True, quiet=False, env=None):
    if not quiet:
        print('$', ' '.join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, text=True,
                       stdout=subprocess.PIPE if quiet else None, stderr=subprocess.STDOUT if quiet else None)
    if check and r.returncode != 0:
        raise SystemExit(f'command failed ({r.returncode}): {" ".join(str(c) for c in cmd)}\n{r.stdout or ""}')
    return r


def which(*names):
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    return None


def load_jsonc(path):
    """JSON that may contain // comments (outside strings), as in the reference examples."""
    src, out, i, in_str = Path(path).read_text(), [], 0, False
    while i < len(src):
        ch = src[i]
        if in_str:
            out.append(ch)
            if ch == '\\':
                out.append(src[i + 1]); i += 1
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True; out.append(ch)
        elif src.startswith('//', i):
            while i < len(src) and src[i] != '\n':
                i += 1
            continue
        else:
            out.append(ch)
        i += 1
    try:
        return json.loads(''.join(out))
    except json.JSONDecodeError as e:
        raise SystemExit(f'{path}: invalid JSON - {e}')


# ================================================================= setup & sync

def file_hash(*paths):
    h = hashlib.sha1()
    for p in paths:
        for f in sorted(Path(p).rglob('*')) if Path(p).is_dir() else [Path(p)]:
            if f.is_file() and 'node_modules' not in f.parts:
                h.update(f.read_bytes())
    return h.hexdigest()[:12]


def sync_engine(force=False):
    """Auto-sync skill engine sources into ~/.vox-ank/engine whenever files change."""
    if not (ENGINE / 'node_modules').exists() and not force:
        return False
    ENGINE.mkdir(parents=True, exist_ok=True)
    src_hash = file_hash(SKILL / 'engine')
    stamp = HOME / '.engine-hash'
    if not force and stamp.exists() and stamp.read_text().strip() == src_hash:
        return False
    for item in (SKILL / 'engine').iterdir():
        if item.name == 'node_modules':
            continue
        dst = ENGINE / item.name
        if item.is_dir():
            shutil.copytree(item, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(item, dst)
    lock = file_hash(ENGINE / 'package-lock.json')
    lock_stamp = ENGINE / 'node_modules' / '.vox-lock'
    if (ENGINE / 'node_modules').exists() and lock_stamp.exists() and lock_stamp.read_text().strip() == lock:
        stamp.write_text(src_hash)
        return True
    return False


def cmd_setup(a):
    missing = [n for n in ('node', 'npm', 'npx', 'ffmpeg', 'ffprobe') if not which(n)]
    if missing:
        hint = 'brew install node ffmpeg' if platform.system() == 'Darwin' else 'sudo apt-get install -y nodejs npm ffmpeg'
        raise SystemExit(f'Missing: {", ".join(missing)}. Install them first, e.g.  {hint}')
    v = run(['node', '-v'], quiet=True).stdout.strip()
    if int(v.lstrip('v').split('.')[0]) < 18:
        raise SystemExit(f'Node {v} is too old; need 18+')
    HOME.mkdir(parents=True, exist_ok=True)

    # 1. Python deps in a private venv (require Python >= 3.10 for google-genai >= 3.5.0)
    if not VENV_PY.exists():
        py_bin = which('python3.12', 'python3.11', 'python3.10') or sys.executable
        run([py_bin, '-m', 'venv', HOME / 'venv'])
    run([VENV_PY, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', 'google-genai>=3.5.0', 'numpy', 'opencv-python-headless', 'pillow'])

    # 2. Render engine (Remotion + p5.brush)
    sync_engine(force=True)
    lock = file_hash(ENGINE / 'package-lock.json')
    stamp = ENGINE / 'node_modules' / '.vox-lock'
    if not stamp.exists() or stamp.read_text().strip() != lock:
        # Fast APFS CoW reuse from sibling ~/.vox-collage-explainer if identical dependency versions
        sib_nm = Path.home() / '.vox-collage-explainer' / 'engine' / 'node_modules'
        sib_lock = Path.home() / '.vox-collage-explainer' / 'engine' / 'package-lock.json'
        if (not (ENGINE / 'node_modules').exists() and sib_nm.exists() and sib_lock.exists()
                and os.environ.get('VOX_FRESH_INSTALL') != '1'
                and platform.system() == 'Darwin'):
            sib_pkgs = json.loads(sib_lock.read_text()).get('packages', {}).get('', {})
            cur_pkgs = json.loads((ENGINE / 'package-lock.json').read_text()).get('packages', {}).get('', {})
            if sib_pkgs.get('dependencies') == cur_pkgs.get('dependencies') and sib_pkgs.get('devDependencies') == cur_pkgs.get('devDependencies'):
                print('cloning node_modules + browser from ~/.vox-collage-explainer (CoW)...')
                run(['cp', '-Rc', str(sib_nm), str(ENGINE / 'node_modules')], quiet=True)
        if not (ENGINE / 'node_modules').exists() or not stamp.exists():
            if not (ENGINE / 'node_modules').exists():
                run(['npm', 'ci', '--no-audit', '--no-fund', '--loglevel=error'], cwd=ENGINE)
        stamp.write_text(lock)
    (HOME / '.engine-hash').write_text(file_hash(SKILL / 'engine'))
    run(['npx', 'remotion', 'browser', 'ensure'], cwd=ENGINE)

    # 3. Apple Vision subject masks on macOS
    if platform.system() == 'Darwin' and which('swiftc'):
        (HOME / 'bin').mkdir(exist_ok=True)
        out = HOME / 'bin' / 'subject_mask'
        if not out.exists() or out.stat().st_mtime < (SKILL / 'scripts' / 'subject_mask.swift').stat().st_mtime:
            r = run(['swiftc', '-O', SKILL / 'scripts' / 'subject_mask.swift', '-o', out], check=False, quiet=True)
            if r.returncode:
                print('note: could not build the Vision cut-out tool; using the colour-key fallback')

    # 4. Shared 1920x1920 textures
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
    for k, v in rows:
        print(f'  {"ok " if v else "-- "} {k:26s} {v or "missing"}')
    if not (ENGINE / 'node_modules').exists():
        print('\nRun: python3 scripts/vox.py setup')


# ================================================================= textures

def make_textures(out):
    import numpy as np, cv2
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    paper_p, specks_p = out / 'paper.jpg', out / 'specks.jpg'
    if paper_p.exists() and specks_p.exists():
        im = cv2.imread(str(paper_p))
        if im is not None and im.shape[:2] == (1920, 1920):
            return
    rng = np.random.default_rng(7); h = w = 1920
    low = cv2.resize(rng.normal(0, 1, (h // 80, w // 80)), (w, h), interpolation=cv2.INTER_CUBIC)
    mid = cv2.GaussianBlur(rng.normal(0, 1, (h, w)), (0, 0), 9); mid /= mid.std()
    g = 0.9 + 0.01 * low / low.std() + 0.006 * mid
    fib = np.zeros((h, w), np.float32)
    for _ in range(13500):
        x, y = rng.integers(0, w), rng.integers(0, h); a = rng.uniform(0, np.pi); l = rng.uniform(4, 22)
        cv2.line(fib, (int(x), int(y)), (int(x + np.cos(a) * l), int(y + np.sin(a) * l)), float(rng.choice([-1, 1]) * rng.uniform(0.2, 1)), 1)
    g += 0.018 * cv2.GaussianBlur(fib, (0, 0), 0.7)
    cr = np.zeros((h, w), np.float32)
    for _ in range(7):
        p0 = rng.integers(0, [w, h]); p1 = rng.integers(0, [w, h])
        cv2.line(cr, tuple(int(v) for v in p0), tuple(int(v) for v in p1), 1.0, 2)
    g -= 0.03 * cv2.GaussianBlur(cr, (0, 0), 2.5)
    g += rng.normal(0, 0.012, (h, w))
    cv2.imwrite(str(paper_p), (np.clip(g, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])

    s = np.ones((h, w), np.float32)
    for _ in range(2100):
        x, y = rng.integers(0, w), rng.integers(0, h)
        cv2.circle(s, (int(x), int(y)), int(rng.choice([0, 1, 1, 2, 3])), float(rng.uniform(0.15, 0.7)), -1)
    for _ in range(105):
        pts = [rng.integers(0, [w, h])]
        for _ in range(6):
            pts.append(pts[-1] + rng.integers(-14, 15, 2))
        cv2.polylines(s, [np.array(pts, np.int32)], False, float(rng.uniform(0.3, 0.7)), 1)
    s = cv2.GaussianBlur(s, (0, 0), 0.6)
    cv2.imwrite(str(specks_p), (np.clip(s, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])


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
    for t in ('paper.jpg', 'specks.jpg'):
        shutil.copy2(HOME / 'tex' / t, p / 'public/tex' / t)
    for f in (SKILL / 'assets' / 'sfx').glob('*.mp3'):
        shutil.copy2(f, p / 'public/audio' / f.name)
    sb = p / 'storyboard.json'
    if not sb.exists():
        sz = a.safe_zone or ('reels_crop' if a.format == '16:9' else ('reels' if a.format == '9:16' else 'none'))
        doc = {'title': a.title or p.name, 'format': a.format, 'safe_zone': sz, 'mode': getattr(a, 'mode', 'hybrid'),
               'source': '', 'voice': 'audio/vo.mp3', 'beats': []}
        if a.theme:
            doc['theme'] = {'preset': a.theme}
        sb.write_text(json.dumps(doc, indent=2))
    print('project ready:', p)


def cmd_grid(a):
    from PIL import Image, ImageDraw
    src = Path(a.image).resolve(); im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im); st = a.step
    for x in range(0, im.width, st):
        d.line([(x, 0), (x, im.height)], fill=(255, 0, 0) if x % (st * 4) == 0 else (255, 150, 150), width=1)
        d.text((x + 2, 2), str(x), fill=(255, 0, 0))
    for y in range(0, im.height, st):
        d.line([(0, y), (im.width, y)], fill=(0, 0, 255) if y % (st * 4) == 0 else (150, 150, 255), width=1)
        d.text((2, y + 2), str(y), fill=(0, 0, 255))
    out = src.with_name(src.stem + '_grid.jpg')
    im.save(out, quality=85)
    # Mirror to work/grids/ if inside a project structure
    for par in src.parents:
        if (par / 'work/grids').is_dir():
            im.save(par / 'work/grids' / out.name, quality=85)
            break
    print(out)


# ================================================================= cut-outs

def parse_hex_bgr(hx):
    hx = hx.strip().lstrip('#')
    if len(hx) != 6:
        raise SystemExit(f'invalid hex color: #{hx}')
    r, g, b = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
    return (b / 255.0, g / 255.0, r / 255.0)


def vision_masks(path):
    """Apple Vision foreground instances -> list of uint8 masks (full image size). None if unavailable."""
    import cv2
    tool = HOME / 'bin' / 'subject_mask'
    if not tool.exists():
        return None
    tmp = HOME / 'tmp'; tmp.mkdir(exist_ok=True)
    for f in tmp.glob('vm_*'):
        f.unlink()
    r = run([tool, path, tmp / 'vm'], check=False, quiet=True)
    if r.returncode:
        return None
    img = cv2.imread(str(path)); h, w = img.shape[:2]
    inst_files = sorted(tmp.glob('vm_inst*.png'), key=lambda f: int(re.search(r'(\d+)', f.stem).group(1)))
    masks = [cv2.resize(cv2.imread(str(f), 0), (w, h)) for f in inst_files]
    return masks or None


def save_instance_preview(src_path, masks, out_path):
    from PIL import Image, ImageDraw
    import numpy as np
    im = Image.open(src_path).convert('RGB')
    d = ImageDraw.Draw(im)
    cols = [(230, 50, 50), (30, 160, 80), (40, 110, 235), (220, 140, 10), (170, 40, 210)]
    for idx, mk in enumerate(masks):
        ys, xs = np.where(mk > 127)
        if not len(ys):
            continue
        col = cols[idx % len(cols)]
        d.rectangle([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], outline=col, width=4)
        d.rectangle([int(xs.min()), int(ys.min()), int(xs.min()) + 46, int(ys.min()) + 24], fill=col)
        d.text((int(xs.min()) + 6, int(ys.min()) + 5), f'#{idx}', fill=(255, 255, 255))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, quality=85)


def key_mask(img, tol=None):
    """Gradient-aware, edge-blocked colour-key: handles cyclorama studio lighting gradients."""
    import numpy as np, cv2
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    h, w = lab.shape[:2]
    # Per-row background estimate from left+right edges (smoothed vertically)
    lr = np.concatenate([lab[:, :6, :], lab[:, -6:, :]], axis=1)
    row_med = np.median(lr, axis=1)
    row_bg = cv2.GaussianBlur(row_med[:, None, :], (1, 61), 0)
    d = np.linalg.norm(lab - row_bg, axis=2)

    # Measure background noise on top/left/right margins
    top_med = np.median(lab[:6, :, :].reshape(-1, 3), axis=0)
    top_noise = float(np.percentile(np.linalg.norm(lab[:6, :, :] - top_med, axis=2), 85))
    thr = tol or max(11.0, top_noise * 2.0 + 6.0)

    # Strong Sobel edges seal subtle foreground objects (e.g. white ceramic plates) against floodfill leaks
    gx = cv2.Sobel(lab, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(lab, cv2.CV_32F, 0, 1, ksize=3)
    grad = np.sqrt((gx ** 2 + gy ** 2).sum(axis=2))
    edges = cv2.dilate((grad > 28.0).astype(np.uint8), np.ones((3, 3), np.uint8))

    bg = ((d < thr) & (edges == 0)).astype(np.uint8)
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


def deshadow_mask(img, m):
    """Trim exterior-connected, flat neutral studio floor shadows along the lower silhouette."""
    import numpy as np, cv2
    ys, xs = np.where(m > 127)
    if not len(ys):
        return m
    y0, y1 = int(ys.min()), int(ys.max())
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    border = np.concatenate([lab[:4].reshape(-1, 3), lab[-4:].reshape(-1, 3), lab[:, :4].reshape(-1, 3), lab[:, -4:].reshape(-1, 3)])
    med = np.median(border, 0)
    chroma_d = np.hypot(lab[:, :, 1] - med[1], lab[:, :, 2] - med[2])
    luma_r = lab[:, :, 0] / max(float(med[0]), 1.0)
    lower = np.zeros_like(m, dtype=bool)
    lower[int(y0 + 0.65 * (y1 - y0)):, :] = True
    # Only peel pixels that are shadow-like AND directly reachable from outside the silhouette
    shadow_cand = (lower & (m > 127) & (chroma_d < 8.0) & (luma_r > 0.55) & (luma_r < 0.94)).astype(np.uint8) * 255
    outside = (m <= 127).astype(np.uint8)
    outside_dil = cv2.dilate(outside, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    # Restrict peeling to exterior-adjacent shadow components (never punch interior fur/shirts)
    n, lab_, st, _ = cv2.connectedComponentsWithStats(shadow_cand, connectivity=8)
    peel = np.zeros_like(m, dtype=bool)
    for q in range(1, n):
        comp = (lab_ == q)
        if np.any(comp & (outside_dil > 0)):
            peel |= comp
    out = m.copy()
    out[peel] = 0
    out = cv2.morphologyEx(out, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    return fill_holes(out)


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


def halftone_rgb(bgr_uint8, pitch=5.0, mix=0.28, contrast=1.15, sat=0.88, seed=11):
    """Apply 45-degree halftone screening to luminance while retaining toned color."""
    import numpy as np, cv2
    ycc = cv2.cvtColor(bgr_uint8, cv2.COLOR_BGR2YCrCb).astype(np.float32)
    y = halftone(ycc[:, :, 0] / 255.0, pitch=pitch, mix=mix, contrast=contrast, seed=seed) * 255.0
    ycc[:, :, 0] = np.clip(y, 0, 255)
    ycc[:, :, 1] = np.clip(128.0 + (ycc[:, :, 1] - 128.0) * sat, 0, 255)
    ycc[:, :, 2] = np.clip(128.0 + (ycc[:, :, 2] - 128.0) * sat, 0, 255)
    return cv2.cvtColor(ycc.astype(np.uint8), cv2.COLOR_YCrCb2BGR).astype(np.float32) / 255.0


def duotone_img(g, dark_hex, light_hex):
    import numpy as np
    d = np.array(parse_hex_bgr(dark_hex), np.float32)
    l = np.array(parse_hex_bgr(light_hex), np.float32)
    return d[None, None, :] * (1.0 - g[:, :, None]) + l[None, None, :] * g[:, :, None]


def make_cut(img, mask, edge=7, border_hex='#F3F0E8', min_frac=0.002, inner_erode=1):
    """gray/BGR float + mask -> (RGBA with optional sticker rim, crop_box, alpha_meta)."""
    import numpy as np, cv2
    img3 = np.dstack([img] * 3) if img.ndim == 2 else img
    m = (mask > 127).astype(np.uint8) * 255
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = [q for q in range(1, n) if st[q, cv2.CC_STAT_AREA] > min_frac * m.size]
    m = np.isin(lab, keep).astype(np.uint8) * 255
    if not m.any():
        raise SystemExit('cut-out mask is empty - try --kind engraving, or a plainer background')

    soft = np.where(m > 0, np.clip(mask.astype(np.float32) / 255.0, 0.0, 1.0), 0.0)
    if edge > 0:
        border = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * edge + 1, 2 * edge + 1)))
        border = cv2.GaussianBlur(border, (3, 3), 0)
        # Erode 1px from binary edge to trim dark studio rim trapped inside the white sticker border
        core = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * inner_erode + 1, 2 * inner_erode + 1))) if inner_erode > 0 else m
        if not core.any():
            core = m
        inside = cv2.GaussianBlur(core, (3, 3), 0).astype(np.float32)[:, :, None] / 255.0
        col = np.zeros_like(img3, np.float32); col[:] = parse_hex_bgr(border_hex)
        col = col * (1.0 - inside) + img3 * inside
        alpha = border
    else:
        col = img3
        alpha = (np.clip(soft, 0, 1) * 255).astype(np.uint8)

    rgba = np.dstack([(np.clip(col, 0, 1) * 255).astype(np.uint8), alpha])
    ys, xs = np.where(alpha > 0); y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    cropped_rgba = rgba[y0:y1 + 1, x0:x1 + 1]
    cw, ch = cropped_rgba.shape[1], cropped_rgba.shape[0]
    m_crop = m[y0:y1 + 1, x0:x1 + 1]
    ays, axs = np.where(m_crop > 127)
    alpha_bbox = [round(float(axs.min()) / cw, 3), round(float(ays.min()) / ch, 3),
                  round(float(axs.max() + 1) / cw, 3), round(float(ays.max() + 1) / ch, 3)]
    alpha_center = [round(float(axs.mean()) / cw, 3), round(float(ays.mean()) / ch, 3)]
    return cropped_rgba, (x0, y0, cw, ch), {'alpha_bbox': alpha_bbox, 'alpha_center': alpha_center}


def cluster_props(masks, w0):
    """Merge multi-part prop components whose x-intervals overlap or lie within 4% width."""
    import numpy as np
    items = []
    for mk in masks:
        ys, xs = np.where(mk > 127)
        if len(xs):
            items.append((int(xs.min()), int(xs.max()), mk))
    items.sort(key=lambda t: t[0])
    merged = []
    gap_tol = int(0.04 * w0)
    for x0, x1, mk in items:
        if merged and x0 <= merged[-1][1] + gap_tol:
            px0, px1, pmk = merged[-1]
            merged[-1] = (min(px0, x0), max(px1, x1), np.maximum(pmk, mk))
        else:
            merged.append((x0, x1, mk))
    return [mk for _, _, mk in merged]


def _render_tone(resized_bgr, kind, color_mode, ht_mix, sat, duotone_pair):
    import cv2, numpy as np
    gray_of = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    if color_mode == 'color':
        return resized_bgr.astype(np.float32) / 255.0
    if color_mode == 'halftone-color':
        mix = ht_mix if ht_mix is not None else (0.25 if kind == 'props' else 0.28)
        return halftone_rgb(resized_bgr, mix=mix, sat=sat) if mix > 0 else (resized_bgr.astype(np.float32) / 255.0)
    g = gray_of(resized_bgr)
    if kind == 'engraving':
        g = np.clip((g - 0.1) / 0.86, 0, 1)
    else:
        mix = ht_mix if ht_mix is not None else (0.25 if kind == 'props' else 0.32)
        if mix > 0:
            g = halftone(g, mix=mix)
    if color_mode == 'duotone':
        return duotone_img(g, duotone_pair[0], duotone_pair[1])
    return g


def cmd_cutout(a):
    import numpy as np, cv2
    p = proj(a.project); src = Path(a.image).resolve()
    img = cv2.imread(str(src))
    if img is None:
        raise SystemExit(f'cannot read {src}')
    H0, W0 = img.shape[:2]
    meta_path = p / 'cutouts.json'
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    duotone_pair = [s.strip() for s in a.duotone.split(',')] if a.duotone else ['#1D1C20', '#EDBD2E']
    ht_mix = a.halftone

    def save(name, rgba, entry):
        cv2.imwrite(str(p / 'public/img' / f'{name}.png'), rgba)
        meta[name] = dict(file=f'{name}.png', w=int(rgba.shape[1]), h=int(rgba.shape[0]),
                          src=str(src), src_w=W0, src_h=H0, kind=a.kind, color_mode=a.color_mode, **entry)
        print(f'cut-out "{name}": {rgba.shape[1]}x{rgba.shape[0]} px (scale {entry["scale"]:.2f}x)')
        if entry['scale'] > 1.8:
            print(f'  warning: "{name}" upscaled {entry["scale"]:.2f}x from {W0}x{H0}; consider larger source or smaller --height')

    if a.kind == 'photo':
        mode = 'key' if a.fallback_key else a.mask_mode
        vm = None if mode == 'key' else vision_masks(src)
        if vm:
            if len(vm) > 1:
                inst_img = p / 'work/grids' / f'{src.stem}_instances.jpg'
                save_instance_preview(src, vm, inst_img)
                print(f'  detected {len(vm)} Vision instances (preview: {inst_img})')
            if a.instances is not None:
                idxs = [int(i) for i in a.instances.split(',') if i.strip()]
                vm = [vm[i] for i in idxs if 0 <= i < len(vm)]
                if not vm:
                    raise SystemExit('no valid instance indices in --instances')
            m_vis = np.maximum.reduce(vm)
        else:
            m_vis = None

        if mode == 'vision' and m_vis is not None:
            m = m_vis
        elif mode == 'combine' and m_vis is not None:
            m = np.maximum(m_vis, key_mask(img, tol=a.tol))
        elif mode == 'auto' and m_vis is not None:
            # Auto-combine with key_mask only when image borders indicate a clean studio backdrop
            lab_b = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
            row_std = float(np.mean(np.std(np.concatenate([lab_b[:, :6, :], lab_b[:, -6:, :]], axis=1), axis=1)))
            m = np.maximum(m_vis, key_mask(img, tol=a.tol)) if row_std < 8.0 and a.instances is None else m_vis
        else:
            m = key_mask(img, tol=a.tol)
        if a.deshadow:
            m = deshadow_mask(img, m)
        ys, xs = np.where(m > 127)
        if not len(ys):
            raise SystemExit('cut-out mask is empty')
        S = (a.height or 900) / (ys.max() - ys.min() + 1)
        size = (round(W0 * S), round(H0 * S))
        resized = cv2.resize(img, size, interpolation=cv2.INTER_CUBIC if S > 1 else cv2.INTER_AREA)
        ms = cv2.resize(m, size, interpolation=cv2.INTER_LINEAR)
        tone = _render_tone(resized, 'photo', a.color_mode, ht_mix, a.saturation, duotone_pair)
        edge = 7 if a.edge is None else a.edge
        rgba, (x0, y0, w, h), ameta = make_cut(tone, ms, edge=edge, border_hex=a.border_color, inner_erode=1)
        entry = dict(scale=S, ox=x0, oy=y0, touches_bottom=bool(ys.max() >= H0 - 3), **ameta)

        if a.wiggle:
            bx0, by0, bx1, by1 = [int(v) for v in a.wiggle.split(',')]
            px, py = [float(v) for v in a.pivot.split(',')] if a.pivot else (bx0, (by0 + by1) / 2)
            pad = int(0.25 * max(bx1 - bx0, by1 - by0))
            cx0, cy0 = max(0, bx0 - pad), max(0, by0 - pad)
            cx1, cy1 = min(W0, bx1 + pad), min(H0, by1 + pad)
            crop = img[cy0:cy1, cx0:cx1]
            cp = HOME / 'tmp' / 'wiggle_crop.png'; (HOME / 'tmp').mkdir(exist_ok=True)
            cv2.imwrite(str(cp), cv2.resize(crop, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))
            wv = None if a.fallback_key else vision_masks(cp)
            sub = np.zeros((H0, W0), np.uint8)
            if wv:
                full_w = cv2.resize(np.maximum.reduce(wv), (cx1 - cx0, cy1 - cy0), interpolation=cv2.INTER_AREA)
                sub[by0:by1, bx0:bx1] = full_w[by0 - cy0:by1 - cy0, bx0 - cx0:bx1 - cx0]
            else:
                print('note: no Vision tool - the wiggle piece is the subject inside the box')
                sub[by0:by1, bx0:bx1] = m[by0:by1, bx0:bx1]
            # Feather around pivot boundary to avoid rectangular joint cut
            yy, xx = np.mgrid[0:H0, 0:W0].astype(np.float32)
            rad = max(16.0, max(bx1 - bx0, by1 - by0) * 0.65)
            dist = np.hypot(xx - px, yy - py)
            feather = np.clip(1.3 - dist / (rad * 1.4), 0.0, 1.0)
            subs = cv2.resize((sub.astype(np.float32) * feather).astype(np.uint8), size, interpolation=cv2.INTER_LINEAR)
            wtone = _render_tone(resized, 'photo', a.color_mode, ht_mix, a.saturation, duotone_pair)
            wr, (wx, wy, ww, wh), _ = make_cut(wtone, subs, edge=max(0, edge - 1), border_hex=a.border_color, inner_erode=1)
            cv2.imwrite(str(p / 'public/img' / f'{a.name}_wiggle.png'), wr)
            entry['wiggle'] = dict(file=f'{a.name}_wiggle.png', x=wx - x0, y=wy - y0, w=ww, h=wh, pivot=[px * S - x0, py * S - y0])
        save(a.name, rgba, entry)

    elif a.kind == 'engraving':
        m = key_mask(img, tol=a.tol or 22)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
        m = fill_holes(m)
        ys, xs = np.where(m > 127)
        S = (a.height or 680) / (ys.max() - ys.min() + 1)
        size = (round(W0 * S), round(H0 * S))
        resized = cv2.resize(img, size, interpolation=cv2.INTER_CUBIC if S > 1 else cv2.INTER_AREA)
        tone = _render_tone(resized, 'engraving', a.color_mode, ht_mix, a.saturation, duotone_pair)
        edge = 6 if a.edge is None else a.edge
        rgba, (x0, y0, w, h), ameta = make_cut(tone, cv2.resize(m, size), edge=edge, border_hex=a.border_color, inner_erode=0)
        save(a.name, rgba, dict(scale=S, ox=x0, oy=y0, touches_bottom=False, **ameta))

    elif a.kind == 'props':
        names = [n.strip() for n in (a.names or '').split(',') if n.strip()]
        vm = None if a.fallback_key else vision_masks(src)
        if not vm:
            m = key_mask(img, tol=a.tol)
            n, lab, st, _ = cv2.connectedComponentsWithStats(m)
            vm = [np.where(lab == q, 255, 0).astype(np.uint8) for q in range(1, n) if st[q, cv2.CC_STAT_AREA] > 0.004 * m.size]
        if not a.no_merge_props:
            vm = cluster_props(vm, W0)
        else:
            vm = sorted(vm, key=lambda mk: np.where(mk > 127)[1].mean())
        if names and len(names) != len(vm):
            print(f'warning: found {len(vm)} objects but got {len(names)} names')
        edge = 5 if a.edge is None else a.edge
        for q, mk in enumerate(vm):
            name = names[q] if q < len(names) else f'prop{q + 1}'
            ys, xs = np.where(mk > 127)
            S = (a.height or 520) / max(ys.max() - ys.min() + 1, (xs.max() - xs.min() + 1) * 0.8)
            size = (round(W0 * S), round(H0 * S))
            resized = cv2.resize(img, size, interpolation=cv2.INTER_AREA if S < 1 else cv2.INTER_CUBIC)
            tone = _render_tone(resized, 'props', a.color_mode, ht_mix, a.saturation, duotone_pair)
            rgba, (x0, y0, w, h), ameta = make_cut(tone, cv2.resize(mk, size), edge=edge, border_hex=a.border_color, inner_erode=1)
            save(name, rgba, dict(scale=S, ox=x0, oy=y0, touches_bottom=False, **ameta))
    meta_path.write_text(json.dumps(meta, indent=1))


# ================================================================= voice + timing

def cmd_say(a):
    p = proj(a.project); sb = load_jsonc(p / 'storyboard.json')
    text = ' '.join(b['line'] for b in sb['beats'])
    if not which('say'):
        raise SystemExit('no OS text-to-speech found; generate the voiceover with a TTS tool instead')
    aiff = p / 'work' / 'vo.aiff'
    run(['say', '-v', a.voice, '-r', str(a.rate), '-o', aiff, text])
    run(['ffmpeg', '-v', 'error', '-y', '-i', aiff, '-ar', '44100', '-b:a', '192k', p / 'public/audio/vo.mp3'])


def cmd_audio(a):
    sys.path.insert(0, str(SKILL / 'scripts' / 'providers'))
    import google_api
    p = proj(a.project); sb = load_jsonc(p / 'storyboard.json')
    text = ' '.join(b['line'] for b in sb['beats'])
    tts_model = 'gemini-3.8-flash-lite-tts' if getattr(a, 'fast_tts', False) else 'gemini-3.8-flash-tts'
    wav = p / 'work' / 'vo.wav'
    google_api.generate_tts(text, wav, model=tts_model, voice=getattr(a, 'voice', 'Charon'))
    run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-ar', '44100', '-b:a', '192k', p / 'public/audio/vo.mp3'])
    if not getattr(a, 'no_music', False):
        bgm_wav = p / 'work' / 'bgm.wav'
        google_api.generate_music(getattr(a, 'music_prompt', 'editorial documentary minimal pulse, instrumental, no vocals'), bgm_wav)
        run(['ffmpeg', '-v', 'error', '-y', '-i', bgm_wav, '-ar', '44100', '-b:a', '192k', p / 'public/audio/bgm.mp3'])
    print('audio ready:', p / 'public/audio')


def cmd_bakeoff(a):
    sys.path.insert(0, str(SKILL / 'scripts' / 'providers'))
    import google_api
    p = proj(a.project)
    themes = [t.strip() for t in a.themes.split(',') if t.strip()]
    for t in themes:
        out = p / 'work' / f'bakeoff_{t}.png'
        prompt = f"Editorial paper-collage style swatch for '{a.topic}' in '{t}' theme: layered torn paper cutouts, halftone dots, bold flat background, no 3D, 16:9."
        google_api.generate_image(prompt, out, aspect_ratio='16:9')
        print('bakeoff:', out)


def cmd_ai_plates(a):
    sys.path.insert(0, str(SKILL / 'scripts' / 'providers'))
    import google_api
    p = proj(a.project); sb = load_jsonc(p / 'storyboard.json')
    fmt = sb.get('format', '16:9')
    for idx, b in enumerate(sb['beats']):
        if b.get('ai_prompt') and not b.get('bg_video'):
            kf = p / 'work' / f'plate_{idx + 1}.png'
            vid = p / 'public' / 'video' / f'plate_{idx + 1}.mp4'
            google_api.generate_image(b['ai_prompt'], kf, aspect_ratio=fmt)
            google_api.generate_video(f"Animate this paper collage with subtle 2D parallax and rigid paper motion: {b['ai_prompt']}", vid, aspect_ratio=fmt, duration=5, first_frame=kf)
            b['bg_video'] = f'video/plate_{idx + 1}.mp4'
            print('ai-plate ready:', vid)
    (p / 'storyboard.json').write_text(json.dumps(sb, indent=2))


def cmd_review(a):
    sys.path.insert(0, str(SKILL / 'scripts' / 'providers'))
    import google_api
    p = proj(a.project)
    contact_img = p / 'out' / 'contact.jpg'
    if not contact_img.exists():
        raise SystemExit(f'no contact sheet at {contact_img}; run render first')
    res = google_api.qc_decide(contact_img, {
        'crisp_text': {'type': 'noul', 'instructions': 'Is all on-screen text sharp, legible, and free of garbled letters?'},
        'clean_margins': {'type': 'noul', 'instructions': 'Are all headlines, numbers, and subjects clear of edge clipping?'},
        'craft_score': {'type': 'score', 'instructions': 'Rate overall Vox editorial collage craft and visual hierarchy from 1 to 10.', 'criteria': ['1-4', '5-7', '8-10']},
    })
    print('review:', res.answers)


def whisper():
    if os.environ.get('VOX_NO_WHISPER') == '1':
        return None
    exe = which('whisper-cli', 'whisper-cpp')
    if exe:
        model = os.environ.get('VOX_WHISPER_MODEL')
        if not model:
            cands = glob.glob(str(Path.home() / '.cache/whisper*/ggml-*.bin')) + glob.glob('/opt/homebrew/share/whisper*/ggml-*.bin')
            pref = ['large-v3-turbo', 'medium', 'small', 'base', 'tiny']
            cands.sort(key=lambda c: next((i for i, k in enumerate(pref) if k in c), 9))
            model = cands[0] if cands else None
        if model:
            return ('cli', exe, model)
    return None


def norm(w):
    return re.sub(r"[^a-z0-9%$]", '', w.lower().replace('’', "'"))


def duration(path):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], quiet=True).stdout.strip())


def parse_external_timings(path):
    """Parse Whisper JSON or ElevenLabs character/word alignment JSON into [(norm_w, s, e)]."""
    data = json.loads(Path(path).read_text())
    if 'transcription' in data:
        return [(norm(t['text']), t['offsets']['from'] / 1000.0, t['offsets']['to'] / 1000.0)
                for t in data['transcription'] if norm(t['text'])]
    if 'words' in data and isinstance(data['words'], list):
        out = []
        for it in data['words']:
            w = norm(it.get('w') or it.get('word') or it.get('text') or '')
            if w:
                out.append((w, float(it.get('s', it.get('start', 0))), float(it.get('e', it.get('end', 0)))))
        return out
    al = data.get('alignment') or data
    if 'characters' in al and 'character_start_times_seconds' in al:
        chars = al['characters']
        starts = al['character_start_times_seconds']
        ends = al['character_end_times_seconds']
        out, cur, ws, we = [], [], None, None
        for ch, s, e in zip(chars, starts, ends):
            if ch.isspace():
                if cur:
                    nw = norm(''.join(cur))
                    if nw:
                        out.append((nw, float(ws), float(we)))
                    cur, ws, we = [], None, None
            else:
                if ws is None:
                    ws = s
                we = e
                cur.append(ch)
        if cur:
            nw = norm(''.join(cur))
            if nw:
                out.append((nw, float(ws), float(we)))
        return out
    raise SystemExit(f'unrecognized timing format in {path}')


def merge_beat_voices(p, sb):
    """If beats carry individual 'voice' paths, stitch them with beat_gap_frames silence into public/audio/vo_merged.mp3."""
    gap_s = sb.get('beat_gap_frames', 6) / 30.0
    clips = [p / 'public' / b['voice'] for b in sb['beats']]
    if not all(c.exists() for c in clips):
        missing = [str(c) for c in clips if not c.exists()]
        raise SystemExit(f'missing per-beat audio: {", ".join(missing)}')
    inputs, fparts, spans, cur = [], [], [], 0.0
    for i, c in enumerate(clips):
        d = duration(c)
        inputs += ['-i', str(c)]
        pad = gap_s if i < len(clips) - 1 else 0.0
        fparts.append(f'[{i}:a]aformat=sample_rates=44100:channel_layouts=mono,apad=pad_dur={pad:.3f}[a{i}]')
        spans.append((cur, cur + d))
        cur += d + pad
    fg = ';'.join(fparts) + ';' + ''.join(f'[a{i}]' for i in range(len(clips))) + f'concat=n={len(clips)}:v=0:a=1[out]'
    merged = p / 'public/audio/vo_merged.mp3'
    run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', fg, '-map', '[out]', '-b:a', '192k', merged])
    return merged, spans


def align(script, toks):
    """Give every script word a time from the transcript; unmatched words are interpolated."""
    a = [norm(w) for w in script]; b = [t[0] for t in toks]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    t = [None] * len(a)
    for blk in sm.get_matching_blocks():
        for q in range(blk.size):
            t[blk.a + q] = (toks[blk.b + q][1], toks[blk.b + q][2])
    known = [q for q, v in enumerate(t) if v]
    if not known:
        return None
    for q in range(len(t)):
        if t[q]:
            continue
        lo = max([k for k in known if k < q], default=None)
        hi = min([k for k in known if k > q], default=None)
        if lo is None:
            t[q] = (t[hi][0], t[hi][0])
        elif hi is None:
            t[q] = (t[lo][1], t[lo][1])
        else:
            f = (q - lo) / (hi - lo)
            s = t[lo][1] + (t[hi][0] - t[lo][1]) * f
            t[q] = (s, s + 0.05)
    return t


def by_silence(lines, wav, dur):
    """DP pause matching: align beat lengths proportionally against detected silence gaps."""
    r = run(['ffmpeg', '-v', 'info', '-i', wav, '-af', 'silencedetect=n=-35dB:d=0.14', '-f', 'null', '-'], quiet=True, check=False)
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r.stdout)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r.stdout)]
    sil = list(zip(st, en + [dur] * (len(st) - len(en))))
    speech0 = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
    speech1 = sil[-1][0] if sil and sil[-1][1] >= dur - 0.05 else dur
    cands = [s for s in sil if s[0] > speech0 + 0.1 and s[1] < speech1 - 0.1]
    nb = len(lines)
    if nb == 1:
        spans = [(speech0, speech1)]
    elif len(cands) >= nb - 1:
        tot_c = sum(max(1, len(ln)) for ln in lines)
        cum, cur_c = [], 0
        for ln in lines[:-1]:
            cur_c += max(1, len(ln))
            cum.append(speech0 + (speech1 - speech0) * (cur_c / tot_c))
        # DP choosing nb-1 strictly increasing silence midpoints closest to expected proportional times
        m = len(cands)
        dp = [[(1e9, -1)] * m for _ in range(nb - 1)]
        for j in range(m):
            mid = (cands[j][0] + cands[j][1]) / 2.0
            dp[0][j] = (abs(mid - cum[0]) - (cands[j][1] - cands[j][0]) * 0.4, -1)
        for bi in range(1, nb - 1):
            for j in range(bi, m):
                mid = (cands[j][0] + cands[j][1]) / 2.0
                cost = abs(mid - cum[bi]) - (cands[j][1] - cands[j][0]) * 0.4
                best = min(((dp[bi - 1][k][0] + cost, k) for k in range(bi - 1, j)), key=lambda x: x[0])
                dp[bi][j] = best
        end_j = min(range(nb - 2, m), key=lambda j: dp[nb - 2][j][0])
        chosen = []
        cur_j = end_j
        for bi in range(nb - 2, -1, -1):
            chosen.append(cands[cur_j])
            cur_j = dp[bi][cur_j][1]
        chosen.reverse()
        spans = []; t0 = speech0
        for s in chosen:
            spans.append((t0, s[0])); t0 = s[1]
        spans.append((t0, speech1))
    else:
        tot = sum(max(1, len(ln)) for ln in lines); spans = []; t0 = speech0
        for ln in lines:
            t1 = t0 + (speech1 - speech0) * max(1, len(ln)) / tot
            spans.append((t0, t1)); t0 = t1
    out = []
    for ln, (a, b) in zip(lines, spans):
        ws = ln.split(); tot = sum(len(w) + 1 for w in ws); t = a
        for w in ws:
            d = (b - a) * (len(w) + 1) / max(1, tot)
            out.append((t, t + d * 0.9)); t += d
    return out


def cmd_timing(a):
    p = proj(a.project); sb = load_jsonc(p / 'storyboard.json')
    lines = [b['line'] for b in sb['beats']]
    script = [w for ln in lines for w in ln.split()]
    beat_ranges = []; idx = 0
    for ln in lines:
        n = len(ln.split())
        beat_ranges.append([idx, idx + n])
        idx += n

    if sb['beats'] and all('voice' in b for b in sb['beats']):
        audio, spans = merge_beat_voices(p, sb)
        dur = duration(audio)
        times, method = [], 'per-beat'
        for ln, (sa, sb_) in zip(lines, spans):
            ws = ln.split(); tot = sum(len(w) + 1 for w in ws); t = sa
            for w in ws:
                d = (sb_ - sa) * (len(w) + 1) / max(1, tot)
                times.append((t, t + d * 0.9)); t += d
        voice_rel = 'audio/vo_merged.mp3'
    else:
        voice_rel = sb.get('voice', 'audio/vo.mp3')
        audio = p / 'public' / voice_rel
        if not audio.exists():
            raise SystemExit(f'no voiceover at {audio}')
        dur = duration(audio)
        times, method = None, None
        ext = getattr(a, 'timings_from', None)
        if ext:
            toks = parse_external_timings(ext)
            times = align(script, toks); method = 'external'
        if times is None:
            wav = p / 'work' / 'vo16k.wav'
            run(['ffmpeg', '-v', 'error', '-y', '-i', audio, '-ar', '16000', '-ac', '1', wav])
            wh = whisper()
            if wh:
                _, exe, model = wh
                r = run([exe, '-m', model, '-f', wav, '-ml', '1', '-sow', '-oj', '-of', p / 'work' / 'vo_words'], check=False, quiet=True)
                jf = p / 'work' / 'vo_words.json'
                if r.returncode == 0 and jf.exists():
                    toks = parse_external_timings(jf)
                    times = align(script, toks); method = 'whisper'
            if times is None:
                times = by_silence(lines, wav, dur); method = 'silence'

    words = [dict(w=w, s=round(s, 3), e=round(e, 3)) for w, (s, e) in zip(script, times)]
    shash = hashlib.sha1('\n'.join(lines).encode()).hexdigest()[:12]
    (p / 'timing.json').write_text(json.dumps(dict(duration=dur, method=method, voice=voice_rel, script_hash=shash, beat_ranges=beat_ranges, words=words), indent=1))
    print(f'timing: {len(words)} words over {dur:.2f}s ({method})')


# ================================================================= build / debug / check / brush / render

def cmd_build(a):
    sync_engine()
    sys.path.insert(0, str(SKILL / 'scripts'))
    import layout
    p = proj(a.project)
    sb = load_jsonc(p / 'storyboard.json')
    cut = json.loads((p / 'cutouts.json').read_text()) if (p / 'cutouts.json').exists() else {}
    if not (p / 'timing.json').exists():
        cmd_timing(a)
    timing = json.loads((p / 'timing.json').read_text())
    scene, warn = layout.build_scene(sb, cut, timing)
    (p / 'scene.json').write_text(json.dumps(scene))
    for w in warn:
        print('warning:', w)
    print(f'scene: {len(scene["beats"])} beats ({scene["width"]}x{scene["height"]}), {scene["duration"] / scene["fps"]:.1f}s, {len(scene["layers"])} brush layers')


def cmd_debug(a):
    sys.path.insert(0, str(SKILL / 'scripts'))
    import qa
    p = proj(a.project)
    if not (p / 'scene.json').exists():
        cmd_build(a)
    scene = json.loads((p / 'scene.json').read_text())
    out = qa.render_debug_sheet(p, scene, p / 'out/layout_debug.jpg')
    print('debug wireframe:', out)


def cmd_check(a):
    sys.path.insert(0, str(SKILL / 'scripts'))
    import qa
    p = proj(a.project)
    if not (p / 'scene.json').exists():
        cmd_build(a)
    scene = json.loads((p / 'scene.json').read_text())
    cut = json.loads((p / 'cutouts.json').read_text()) if (p / 'cutouts.json').exists() else {}
    errors, warnings = qa.run_qc_checks(p, scene, cut)
    for w in warnings:
        print('check warning:', w)
    for e in errors:
        print('check ERROR:', e)
    print(f'check summary: {len(errors)} error(s), {len(warnings)} warning(s)')
    if errors or (getattr(a, 'strict', False) and warnings):
        raise SystemExit(1)
    return len(errors), len(warnings)


def unmix(p, lid, color):
    """Brush render on white -> transparent PNG: alpha = how far each pixel moved from white toward the ink."""
    import numpy as np
    from PIL import Image
    ink = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    boost = 1.8 if float(ink.mean()) < 90.0 else 1.0 + 0.6 * max(0.0, (140.0 - float(ink.mean())) / 140.0)
    for seed in (1, 2, 3):
        px = np.array(Image.open(p / 'public/brush' / f'{lid}_{seed}.png').convert('RGB'), np.float32)
        d = 255.0 - ink
        wgt = d / max(float(d.sum()), 1.0)
        al = np.clip(((255.0 - px) / np.maximum(d, 1.0) * wgt).sum(-1), 0.0, 1.0)
        if boost > 1.01:
            al = np.clip(al * boost, 0.0, 1.0)
        out = np.dstack([np.broadcast_to(ink, px.shape), al * 255.0]).astype(np.uint8)
        Image.fromarray(out).save(p / 'public/brush' / f'a_{lid}_{seed}.png')
        (p / 'public/brush' / f'{lid}_{seed}.png').unlink()


def unmix_dual(p, lid, color):
    """Dual-background difference matting for light/cream ink colors."""
    import numpy as np
    from PIL import Image
    ink = np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    for seed in (1, 2, 3):
        pw = np.array(Image.open(p / 'public/brush' / f'{lid}_{seed}.png').convert('RGB'), np.float32)
        pb = np.array(Image.open(p / 'public/brush' / f'{lid}_{seed}_bg0.png').convert('RGB'), np.float32)
        al = np.clip(1.0 - (pw - pb).mean(axis=-1) / 255.0, 0.0, 1.0)
        fg = np.where(al[..., None] > 1e-3, np.clip(pb / np.maximum(al[..., None], 1e-3), 0.0, 255.0), ink)
        rgb = np.clip(0.85 * ink + 0.15 * fg, 0.0, 255.0)
        out = np.dstack([rgb, al * 255.0]).astype(np.uint8)
        Image.fromarray(out).save(p / 'public/brush' / f'a_{lid}_{seed}.png')
        (p / 'public/brush' / f'{lid}_{seed}.png').unlink()
        (p / 'public/brush' / f'{lid}_{seed}_bg0.png').unlink()


def cmd_brush(a):
    sync_engine()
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
        for l in todo:
            if l.get('dual'):
                unmix_dual(p, l['id'], l['color'])
            else:
                unmix(p, l['id'], l['color'])
    else:
        print('brush: all layers up to date')
    hp.write_text(json.dumps(new))


def _frame_range(a, scene):
    if getattr(a, 'beat', None) is not None:
        idx = a.beat - 1
        if idx < 0 or idx >= len(scene['beats']):
            raise SystemExit(f'--beat {a.beat} out of range (1..{len(scene["beats"])})')
        b = scene['beats'][idx]
        return b['start'], max(b['start'], b['end'] - 1), f'_beat{a.beat}'
    if getattr(a, 'frames', None):
        s, e = [int(v) for v in a.frames.split(':')]
        return max(0, s), min(scene['duration'] - 1, e), f'_f{s}-{e}'
    return 0, scene['duration'] - 1, ''


def cmd_render(a):
    sync_engine()
    p = proj(a.project)
    if not (ENGINE / 'node_modules').exists():
        raise SystemExit('engine not installed - run: vox.py setup')
    scene = json.loads((p / 'scene.json').read_text())
    sb = load_jsonc(p / 'storyboard.json')
    f0, f1, tag = _frame_range(a, scene)
    is_partial = bool(tag)
    raw = p / 'out' / f'raw{tag}{"_draft" if a.draft else ""}.mp4'
    cmd = ['npx', 'remotion', 'render', 'src/index.ts', 'Main', raw, f'--props={p / "scene.json"}', f'--public-dir={p / "public"}',
           f'--concurrency={max(2, (os.cpu_count() or 4) - 2)}', '--log=error']
    if is_partial:
        cmd.append(f'--frames={f0}-{f1}')
    if a.draft:
        cmd.append('--scale=0.5')
    run(cmd, cwd=ENGINE)

    slug = re.sub(r'[^a-z0-9]+', '-', sb.get('title', p.name).lower()).strip('-') or 'video'
    ext = 'mov' if getattr(a, 'codec', 'h264') == 'prores' else 'mp4'
    final = p / 'out' / f'{slug}{tag}{"_draft" if a.draft else ""}.{ext}'
    if getattr(a, 'codec', 'h264') == 'prores':
        vcodec = ['-c:v', 'prores_ks', '-profile:v', '3', '-pix_fmt', 'yuv422p10le']
    else:
        crf = str(getattr(a, 'crf', 16))
        vcodec = ['-c:v', 'libx264', '-preset', 'veryfast' if a.draft else 'slow', '-crf', crf, '-pix_fmt', 'yuv420p']
    run(['ffmpeg', '-v', 'error', '-y', '-i', raw, *vcodec,
         '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
         '-shortest', '-movflags', '+faststart', final])
    raw.unlink()

    if not is_partial:
        frames = []
        for b in scene['beats']:
            frames += [b['start'] + int((b['end'] - b['start']) * 0.45), b['end'] - 4]
        contact(final, sorted(set(min(f, scene['duration'] - 1) for f in frames)), p / 'out' / 'contact.jpg',
                portrait=scene['height'] > scene['width'])
        print('\nvideo:', final, '\ncontact sheet:', p / 'out' / 'contact.jpg')
    else:
        print('\npartial video:', final)


def contact(video, frames, out, cols=None, portrait=False):
    sel = '+'.join(f'eq(n\\,{f})' for f in frames)
    if cols is None:
        cols = 4 if portrait else 2
    scale_w = 480 if portrait else 960
    rows = (len(frames) + cols - 1) // cols
    run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vf', f"select='{sel}',scale={scale_w}:-1,tile={cols}x{rows}", '-frames:v', '1',
         '-fps_mode', 'vfr', out])


def cmd_sheet(a):
    p = proj(a.project)
    vids = sorted((p / 'out').glob('*.mp4'), key=lambda f: f.stat().st_mtime)
    if not vids:
        raise SystemExit('nothing rendered yet')
    scene = json.loads((p / 'scene.json').read_text()) if (p / 'scene.json').exists() else {}
    portrait = scene.get('height', 1080) > scene.get('width', 1920)
    contact(vids[-1], [int(f) for f in a.frames], p / 'out' / 'frames.jpg', portrait=portrait)
    print(p / 'out' / 'frames.jpg')


def cmd_studio(a):
    sync_engine()
    p = proj(a.project)
    if not (p / 'scene.json').exists():
        cmd_build(a)
    run(['npx', 'remotion', 'studio', 'src/index.ts', f'--props={p / "scene.json"}', f'--public-dir={p / "public"}'], cwd=ENGINE)


def cmd_make(a):
    p = proj(a.project)
    sb = p / 'storyboard.json'; tm = p / 'timing.json'
    sb_doc = load_jsonc(sb)
    audio = p / 'public' / sb_doc.get('voice', 'audio/vo.mp3')
    has_per_beat = sb_doc.get('beats') and all('voice' in b for b in sb_doc['beats'])
    need_retime = a.retime or not tm.exists()
    if not need_retime and tm.exists():
        tm_doc = json.loads(tm.read_text())
        cur_hash = hashlib.sha1('\n'.join(b['line'] for b in sb_doc.get('beats', [])).encode()).hexdigest()[:12]
        if tm_doc.get('script_hash') and tm_doc['script_hash'] != cur_hash:
            need_retime = True
        elif has_per_beat:
            deps = [(p / 'public' / b['voice']).stat().st_mtime for b in sb_doc['beats'] if (p / 'public' / b['voice']).exists()]
            if deps and tm.stat().st_mtime < max(deps):
                need_retime = True
        elif audio.exists() and tm.stat().st_mtime < audio.stat().st_mtime:
            need_retime = True
    if need_retime:
        cmd_timing(a)
    cmd_build(a)
    cmd_debug(a)
    cmd_check(a)
    cmd_brush(a)
    cmd_render(a)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('setup'); sp.add_parser('doctor'); sp.add_parser('_tex')
    s = sp.add_parser('new'); s.add_argument('project'); s.add_argument('--title')
    s.add_argument('--format', choices=['16:9', '9:16', '1:1', '4:5'], default='16:9')
    s.add_argument('--mode', choices=['hybrid', 'ai', 'code'], default='hybrid')
    s.add_argument('--theme', help='preset theme name (e.g. vox-classic, ank-editorial, ank-warm)')
    s.add_argument('--safe-zone', choices=['reels_crop', 'reels', 'shorts', 'none'])
    s = sp.add_parser('grid'); s.add_argument('image'); s.add_argument('--step', type=int, default=80)
    s = sp.add_parser('cutout', help='cut a generated image into a collage piece')
    s.add_argument('project'); s.add_argument('name'); s.add_argument('image')
    s.add_argument('--kind', choices=['photo', 'engraving', 'props'], default='photo')
    s.add_argument('--height', type=int, help='cut-out height in px (photo 900, engraving 680, props 520)')
    s.add_argument('--names', help='props: comma-separated names, left to right')
    s.add_argument('--color-mode', choices=['bw', 'color', 'halftone-color', 'duotone'], default='color')
    s.add_argument('--duotone', help='duotone: two hex colors dark,light (e.g. #1D1C20,#EDBD2E)')
    s.add_argument('--saturation', type=float, default=0.88, help='halftone-color chroma multiplier')
    s.add_argument('--border-color', default='#F3F0E8', help='sticker edge hex color')
    s.add_argument('--edge', type=int, help='sticker rim thickness in px (0 = borderless)')
    s.add_argument('--halftone', type=float, default=None, help='0 = no newspaper dot screen')
    s.add_argument('--tol', type=float, help='paper-key tolerance (default 22 for engraving)')
    s.add_argument('--deshadow', action='store_true', help='suppress flat studio floor shadows')
    s.add_argument('--instances', help='photo: comma-separated Apple Vision instance indices (e.g. 0,1)')
    s.add_argument('--mask-mode', choices=['auto', 'vision', 'key', 'combine'], default='auto', help='photo masking mode')
    s.add_argument('--fallback-key', action='store_true', help='alias for --mask-mode key')
    s.add_argument('--no-merge-props', action='store_true', help='props: keep disconnected sub-parts separate')
    s.add_argument('--wiggle', help='photo: x0,y0,x1,y1 box (source px) cut as a separate piece that wiggles')
    s.add_argument('--pivot', help='photo: px,py (source px) the wiggle piece rotates around')
    s = sp.add_parser('say'); s.add_argument('project'); s.add_argument('--voice', default='Daniel'); s.add_argument('--rate', type=int, default=175)
    s = sp.add_parser('audio'); s.add_argument('project'); s.add_argument('--voice', default='Charon'); s.add_argument('--fast-tts', action='store_true'); s.add_argument('--no-music', action='store_true'); s.add_argument('--music-prompt')
    s = sp.add_parser('bakeoff'); s.add_argument('project'); s.add_argument('--topic', required=True); s.add_argument('--themes', default='vox-classic,ank-editorial,doc-titles,diorama')
    s = sp.add_parser('ai-plates'); s.add_argument('project')
    s = sp.add_parser('review'); s.add_argument('project')
    s = sp.add_parser('timing'); s.add_argument('project'); s.add_argument('--timings-from', help='external JSON (ElevenLabs alignment or Whisper)')
    for n in ('build', 'brush', 'debug', 'studio'):
        s = sp.add_parser(n); s.add_argument('project')
    s = sp.add_parser('check'); s.add_argument('project'); s.add_argument('--strict', action='store_true')
    for n in ('render', 'make'):
        s = sp.add_parser(n); s.add_argument('project'); s.add_argument('--draft', action='store_true')
        s.add_argument('--beat', type=int, help='render only beat N (1-indexed)')
        s.add_argument('--frames', help='render frame range start:end')
        s.add_argument('--crf', type=int, default=16)
        s.add_argument('--codec', choices=['h264', 'prores'], default='h264')
        if n == 'make':
            s.add_argument('--retime', action='store_true')
            s.add_argument('--timings-from')
    s = sp.add_parser('sheet'); s.add_argument('project'); s.add_argument('frames', nargs='+')
    a = ap.parse_args()
    {'setup': cmd_setup, 'doctor': cmd_doctor, '_tex': lambda a: make_textures(HOME / 'tex'), 'new': cmd_new, 'grid': cmd_grid,
     'cutout': cmd_cutout, 'say': cmd_say, 'audio': cmd_audio, 'bakeoff': cmd_bakeoff, 'ai-plates': cmd_ai_plates, 'review': cmd_review, 'timing': cmd_timing, 'build': cmd_build, 'debug': cmd_debug, 'check': cmd_check,
     'brush': cmd_brush, 'render': cmd_render, 'make': cmd_make, 'studio': cmd_studio, 'sheet': cmd_sheet}[a.cmd](a)


if __name__ == '__main__':
    main()

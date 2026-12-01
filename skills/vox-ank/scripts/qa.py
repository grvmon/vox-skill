"""Visual debugging & automated QC gate for vox-ank."""
import json, math
from pathlib import Path


def _box_intersection(a, b):
    x0 = max(a[0], b[0]); y0 = max(a[1], b[1])
    x1 = min(a[2], b[2]); y1 = min(a[3], b[3])
    if x1 <= x0 or y1 <= y0:
        return 0.0
    return (x1 - x0) * (y1 - y0)


def _load_font(size):
    from PIL import ImageFont
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def render_debug_sheet(project_dir, scene, out_path):
    """Render a fast wireframe preview of every beat in scene.json using Pillow (no Chrome)."""
    from PIL import Image, ImageDraw
    W, H = scene['width'], scene['height']
    safe = scene.get('safe') or {'left': 60, 'right': 60, 'top': 60, 'bottom': 60}
    layers = {l['id']: l for l in scene.get('layers', [])}
    font = _load_font(22)
    sfont = _load_font(16)
    panels = []

    for bi, beat in enumerate(scene['beats']):
        im = Image.new('RGB', (W, H), (242, 238, 229))
        d = ImageDraw.Draw(im, 'RGBA')
        # Safe zone rectangle (green dashed approximation)
        sx0, sy0 = safe['left'], safe['top']
        sx1, sy1 = W - safe['right'], H - safe['bottom']
        d.rectangle([sx0, sy0, sx1, sy1], outline=(0, 160, 90, 200), width=3)
        d.text((sx0 + 8, sy0 + 6), f"BEAT {bi + 1} ({beat['end'] - beat['start']}f) SAFE {sx1 - sx0}x{sy1 - sy0}", fill=(0, 120, 70), font=font)

        for el in beat.get('elements', []):
            t = el.get('t')
            if t == 'grid':
                d.rectangle([el['x'], el['y'], el['x'] + el['w'], el['y'] + el['h']], outline=(160, 160, 160, 180), width=2)
            elif t == 'sheet':
                d.rectangle([el['x'], el['y'], el['x'] + el['w'], el['y'] + el['h']], fill=(216, 203, 176, 120), outline=(140, 110, 70, 220), width=3)
            elif t == 'slide':
                d.rectangle([70, 0, W, H], fill=(236, 232, 222, 120), outline=(120, 120, 120, 200), width=3)
            elif t == 'cutout':
                x0, y0, x1, y1 = el['x'], el['y'], el['x'] + el['w'], el['y'] + el['h']
                d.rectangle([x0, y0, x1, y1], fill=(50, 120, 240, 45), outline=(30, 90, 220, 220), width=3)
                d.text((x0 + 6, max(4, y0 + 6)), Path(el['src']).stem, fill=(20, 70, 190), font=sfont)
                ab = el.get('alpha_bbox')
                if ab:
                    ax0, ay0 = x0 + ab[0] * el['w'], y0 + ab[1] * el['h']
                    ax1, ay1 = x0 + ab[2] * el['w'], y0 + ab[3] * el['h']
                    d.rectangle([ax0, ay0, ax1, ay1], outline=(0, 190, 220, 230), width=2)
            elif t == 'brush':
                l = layers.get(el['id'])
                if not l:
                    continue
                if l.get('poly'):
                    pts = [(l['x'] + p[0], l['y'] + p[1]) for p in l['poly']]
                    d.polygon(pts, fill=(237, 189, 46, 85), outline=(210, 140, 0, 230))
                for s in l.get('strokes', []):
                    if len(s) >= 2:
                        pts = [(l['x'] + p[0], l['y'] + p[1]) for p in s]
                        col = (237, 170, 0, 220) if l['kind'] == 'highlight' else (220, 30, 140, 230)
                        d.line(pts, fill=col, width=4 if l['kind'] == 'highlight' else 3)
            elif t in ('typed', 'hand', 'tag', 'ransom'):
                bx = el.get('_bbox')
                if bx:
                    d.rectangle(bx, fill=(255, 60, 60, 45), outline=(210, 30, 30, 230), width=2)
                    d.text((bx[0] + 4, max(4, bx[1] - 18)), t.upper(), fill=(190, 20, 20), font=sfont)
            elif t == 'cards':
                for c in el.get('items', []):
                    d.rectangle([c['x'], c['y'], c['x'] + c['w'], c['y'] + c['h']], fill=(249, 239, 230, 160), outline=(200, 90, 30, 220), width=3)

        # Thumbnail sizing
        if beat.get('top'):
            d.rectangle([sx1 - 150, sy1 - 44, sx1 - 8, sy1 - 8], fill=(237, 189, 46, 220), outline=(29, 28, 32, 220), width=2)
            d.text((sx1 - 138, sy1 - 35), "WIPE OUT ->", fill=(29, 28, 32), font=sfont)
        tw = 540 if H > W else 960
        th = round(tw * H / W)
        panels.append(im.resize((tw, th), Image.Resampling.LANCZOS))

    cols = min(len(panels), 4 if H > W else 2) or 1
    rows = math.ceil(len(panels) / cols)
    tw, th = panels[0].size if panels else (960, 540)
    sheet = Image.new('RGB', (tw * cols, th * rows), (255, 255, 255))
    for i, p in enumerate(panels):
        sheet.paste(p, ((i % cols) * tw, (i // cols) * th))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=88)
    return out_path


def _hex_to_rgb(hx):
    hx = str(hx).strip().lstrip('#')
    if len(hx) != 6:
        return None
    return tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))


def _contrast_ratio(c1, c2):
    """WCAG 2.1 contrast ratio between two #RRGGBB hex colors."""
    rgb1, rgb2 = _hex_to_rgb(c1), _hex_to_rgb(c2)
    if not rgb1 or not rgb2:
        return None
    def rel_lum(rgb):
        vals = []
        for v in rgb:
            s = v / 255.0
            vals.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
        return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]
    l1, l2 = rel_lum(rgb1), rel_lum(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def run_qc_checks(project_dir, scene, cutouts):
    """Run automated layout, timing, safe-zone, WCAG AAA (7.0:1) contrast, and cutout quality checks."""
    errors, warnings = [], []
    W, H = scene['width'], scene['height']
    safe = scene.get('safe') or {'left': 0, 'right': 0, 'top': 0, 'bottom': 0}
    layers = {l['id']: l for l in scene.get('layers', [])}

    # 0. WCAG Level AAA (7.0:1) contrast gate on theme palette
    pal = (scene.get('theme') or {}).get('palette') or {}
    ink = pal.get('ink')
    for bg_key in ('board', 'paper', 'tileLight'):
        bg = pal.get(bg_key)
        if ink and bg:
            cr = _contrast_ratio(ink, bg)
            if cr is not None and cr < 7.0:
                warnings.append(f'WCAG AAA contrast: ink ({ink}) on {bg_key} ({bg}) is {cr:.2f}:1 (< 7.0:1)')

    # 1. Cutout health & upscaling checks
    for name, c in cutouts.items():
        if c.get('scale', 1.0) > 1.8:
            warnings.append(f'cutout "{name}" upscaled {c["scale"]:.2f}x from {c["src_w"]}x{c["src_h"]} (may look soft)')
        img_path = Path(project_dir) / 'public' / 'img' / c['file']
        if not img_path.exists():
            errors.append(f'missing cutout file: {img_path}')

    # 2. Beat durations & spatial bounds
    for bi, b in enumerate(scene['beats']):
        dur = b['end'] - b['start']
        if dur < 24:
            warnings.append(f'beat {bi + 1}: short duration ({dur}f = {dur / scene["fps"]:.2f}s < 0.8s)')

        fg_boxes = []
        accent_polys = []
        circle_boxes = []
        for el in b.get('elements', []):
            if el.get('t') == 'brush':
                l = layers.get(el['id'])
                if l and l['kind'] == 'block' and l.get('poly'):
                    xs = [l['x'] + p[0] for p in l['poly']]
                    ys = [l['y'] + p[1] for p in l['poly']]
                    accent_polys.append([min(xs), min(ys), max(xs), max(ys)])
                elif l and '_circle' in l['id'] and l.get('strokes'):
                    pts = [p for s in l['strokes'] for p in s]
                    xs = [l['x'] + p[0] for p in pts]; ys = [l['y'] + p[1] for p in pts]
                    circle_boxes.append([min(xs), min(ys), max(xs), max(ys)])
            bx = el.get('_bbox')
            if bx and el.get('t') in ('typed', 'hand', 'tag', 'ransom'):
                # Out-of-frame check
                if bx[0] < 0 or bx[1] < 0 or bx[2] > W or bx[3] > H:
                    errors.append(f'beat {bi + 1}: {el["t"]} box {bx} extends outside {W}x{H}')
                elif bx[0] < safe['left'] - 4 or bx[1] < safe['top'] - 4 or bx[2] > W - safe['right'] + 4 or bx[3] > H - safe['bottom'] + 4:
                    warnings.append(f'beat {bi + 1}: {el["t"]} box {bx} enters social UI safe margin')
                fg_boxes.append((el.get('t'), bx, el))

        # Overlap checks between foreground text/tag elements
        for i in range(len(fg_boxes)):
            t1, b1, e1 = fg_boxes[i]
            for j in range(i + 1, len(fg_boxes)):
                t2, b2, e2 = fg_boxes[j]
                inter = _box_intersection(b1, b2)
                min_area = min((b1[2] - b1[0]) * (b1[3] - b1[1]), (b2[2] - b2[0]) * (b2[3] - b2[1]))
                if min_area > 0 and inter / min_area > 0.12:
                    warnings.append(f'beat {bi + 1}: {t1} overlaps {t2} ({inter / min_area:.0%})')

            # Yellow-on-yellow check for non-inverted tags
            if t1 == 'tag' and not e1.get('bg'):
                area_t = max(1.0, (b1[2] - b1[0]) * (b1[3] - b1[1]))
                for ab in accent_polys:
                    if _box_intersection(b1, ab) / area_t > 0.20:
                        warnings.append(f'beat {bi + 1}: tag "{e1.get("text")}" sits on accent block without contrast inversion')
            # Tag overlapping annotated circle (e.g. covering a face)
            if t1 == 'tag' and not e1.get('_leader'):
                area = max(1.0, (b1[2] - b1[0]) * (b1[3] - b1[1]))
                for cb in circle_boxes:
                    if _box_intersection(b1, cb) / area > 0.25:
                        warnings.append(f'beat {bi + 1}: tag "{e1.get("text")}" overlaps annotated circle')

    return errors, warnings

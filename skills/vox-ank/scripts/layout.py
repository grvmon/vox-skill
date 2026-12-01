"""Storyboard -> scene. Turns storyboard.json into positioned, timed collage elements and p5.brush
layers for the Remotion engine across 16:9, 9:16 (Reels/Shorts), 1:1, and 4:5 formats.
"""
import difflib, json, math, random, re

FPS = 30
VO_START = 4
LEAD = 6
TAIL = 15

FORMATS = {
    '16:9': (1920, 1080),
    '9:16': (1080, 1920),
    '1:1': (1080, 1080),
    '4:5': (1080, 1350),
}

SAFE_PRESETS = {
    '16:9': {'left': 60, 'right': 60, 'top': 56, 'bottom': 56},
    '9:16': {'left': 60, 'right': 120, 'top': 250, 'bottom': 400},  # Instagram Reels safe zone (900x1270)
    '1:1': {'left': 64, 'right': 64, 'top': 64, 'bottom': 64},
    '4:5': {'left': 64, 'right': 64, 'top': 80, 'bottom': 100},
}

THEMES = {
    'vox-classic': {
        'preset': 'vox-classic',
        'palette': {
            'board': '#FAFAFA',
            'ink': '#2B2D31',
            'decor': '#55555A',
            'accent': '#E88D67',
            'accentDark': '#9E3F23',
            'sand': '#DCC8AF',
            'clay': '#C98A67',
            'terracotta': '#B8654A',
            'olive': '#8C8F6E',
            'warmTaupe': '#A48C72',
            'darkUmber': '#9E3F23',
            'beige': '#DCC8AF',
            'paper': '#FAFAFA',
            'tileLight': '#FAFAFA',
            'slidePaper': '#F4F4F6',
            'clippingInk': '#2B2D31',
            'mutedInk': '#55555A',
            'sourceInk': '#55555A',
            'shadow': 'rgba(43,45,49,0.22)',
        },
        'fonts': {
            'serif': 'LibreCaslonText',
            'marker': 'PermanentMarker',
            'elite': 'SpecialElite',
            'anton': 'Anton',
        },
        'frame': {
            'matColor': None,
            'matPadding': [0, 0],
            'paperGrainOpacity': 0.34,
            'specksOpacity': 0.28,
            'gridOverlay': True,
            'vignette': False,
        },
    },
    'ank-editorial': {
        'preset': 'ank-editorial',
        'palette': {
            'board': '#F4DFCF',
            'ink': '#2B2D31',
            'accent': '#F26B21',
            'beige': '#F9EFE6',
            'paper': '#FAF4EC',
            'tileLight': '#FAFAFA',
            'slidePaper': '#F3E2D2',
            'clippingInk': '#1E1916',
            'mutedInk': '#55555A',
            'sourceInk': '#2B2D31',
            'shadow': 'rgba(43,45,49,0.22)',
        },
        'fonts': {
            'serif': 'CormorantGaramond',
            'marker': 'Manrope',
            'elite': 'JetBrainsMono',
            'anton': 'Manrope',
        },
        'frame': {
            'matColor': '#F7F3EC',
            'matPadding': [32, 44],
            'paperGrainOpacity': 0.16,
            'specksOpacity': 0.12,
            'gridOverlay': False,
            'vignette': False,
        },
    },
    'ank-warm': {
        'preset': 'ank-warm',
        'palette': {
            'board': '#EAE3D5',
            'ink': '#1E1916',
            'accent': '#F26B21',
            'beige': '#D8CBB0',
            'paper': '#FAF4EC',
            'tileLight': '#FAFAFA',
            'slidePaper': '#ECE8DE',
            'clippingInk': '#1E1916',
            'mutedInk': '#55555A',
            'sourceInk': '#1E1916',
            'shadow': 'rgba(40,30,10,0.22)',
        },
        'fonts': {
            'serif': 'SourceSerif4',
            'marker': 'PermanentMarker',
            'elite': 'JetBrainsMono',
            'anton': 'Anton',
        },
        'frame': {
            'matColor': None,
            'matPadding': [0, 0],
            'paperGrainOpacity': 0.20,
            'specksOpacity': 0.15,
            'gridOverlay': False,
            'vignette': False,
        },
    },
    'bengaluru-re': {
        'preset': 'bengaluru-re',
        'palette': {
            'board': '#FAFAFA',
            'ink': '#2B2D31',
            'decor': '#55555A',
            'accent': '#E88D67',
            'accentDark': '#9E3F23',
            'sand': '#DCC8AF',
            'clay': '#C98A67',
            'terracotta': '#B8654A',
            'olive': '#8C8F6E',
            'warmTaupe': '#A48C72',
            'darkUmber': '#9E3F23',
            'beige': '#DCC8AF',
            'paper': '#FAFAFA',
            'tileLight': '#FAFAFA',
            'slidePaper': '#F4F4F6',
            'clippingInk': '#2B2D31',
            'mutedInk': '#55555A',
            'sourceInk': '#55555A',
            'shadow': 'rgba(43,45,49,0.22)',
        },
        'fonts': {
            'serif': 'CormorantGaramond',
            'marker': 'Manrope',
            'elite': 'JetBrainsMono',
            'anton': 'Manrope',
        },
        'frame': {
            'matColor': None,
            'matPadding': [0, 0],
            'paperGrainOpacity': 0.24,
            'specksOpacity': 0.18,
            'gridOverlay': True,
            'vignette': False,
            'bengaluruRe': True,
        },
    },
}

FONT_SCALE = {
    'serif': 0.54,
    'serifBold': 0.57,
    'marker': 0.62,
    'elite': 0.64,
    'anton': 0.58,
}


def resolve_theme(sb):
    raw = sb.get('theme') or {}
    if isinstance(raw, str):
        raw = {'preset': raw}
    preset = raw.get('preset', 'vox-classic')
    if preset not in THEMES:
        raise SystemExit(f'unknown theme preset "{preset}" (choose: {", ".join(THEMES)})')
    base = json.loads(json.dumps(THEMES[preset]))
    for sec in ('palette', 'fonts', 'frame'):
        if isinstance(raw.get(sec), dict):
            base[sec].update(raw[sec])
    return base


def resolve_format(sb):
    fmt = sb.get('format', '16:9')
    if fmt not in FORMATS:
        raise SystemExit(f'unknown format "{fmt}" (choose: {", ".join(FORMATS)})')
    W, H = FORMATS[fmt]
    sz = sb.get('safe_zone')
    if fmt == '9:16':
        if sz == 'none':
            safe = {'left': 56, 'right': 56, 'top': 64, 'bottom': 64}
        elif sz == 'shorts':
            safe = {'left': 70, 'right': 130, 'top': 180, 'bottom': 380}
        else:
            safe = dict(SAFE_PRESETS['9:16'])
    elif fmt == '16:9' and sz == 'reels_crop':
        # Center 608x1080 strip of 1920x1080 + scaled Instagram Reels top/bottom margins
        safe = {'left': 700, 'right': 700, 'top': 124, 'bottom': 191}
    else:
        safe = dict(SAFE_PRESETS[fmt])
    return fmt, W, H, safe


def is_light_hex(hx):
    hx = hx.strip().lstrip('#')
    if len(hx) != 6:
        return False
    r, g, b = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
    return (r + g + b) / 3.0 >= 200.0


def norm(w):
    return re.sub(r"[^a-z0-9%$]", '', w.lower().replace('’', "'"))


# ---------------------------------------------------------------- geometry & font metrics

def ellipse_pts(cx, cy, rx, ry, start_deg=-100, turns=1.1, rot_deg=-6, n=60, wobble=0.04, seed=1):
    pts = []; rot = math.radians(rot_deg)
    for i in range(n + 1):
        t = i / n; a = math.radians(start_deg) + t * turns * 2 * math.pi
        k = 1 + wobble * math.sin(3 * a + seed) + t * 0.08
        x = rx * k * math.cos(a); y = ry * k * math.sin(a)
        pts.append([cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)])
    return pts


def bez(ps, n=30):
    out = []
    for i in range(n + 1):
        t = i / n; q = [list(p) for p in ps]
        while len(q) > 1:
            q = [[(1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]] for a, b in zip(q, q[1:])]
        out.append(q[0])
    return out


def head(body, size=30, spread=0.5):
    p1 = body[-1]; p0 = body[max(0, len(body) - 4)]
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    return [[p1, [p1[0] - size * math.cos(a - spread), p1[1] - size * math.sin(a - spread)]],
            [p1, [p1[0] - size * math.cos(a + spread), p1[1] - size * math.sin(a + spread)]]]


def arc(cx, cy, r, a0, a1, n=12):
    return [[cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))]
            for i in range(n + 1)]


def zigzag(x0, y0, x1, y1, teeth, h, seed):
    r = random.Random(seed); pts = []
    for k in range(teeth * 2 + 1):
        t = k / (teeth * 2)
        pts.append([x0 + (x1 - x0) * t + r.uniform(-6, 6), y0 + (y1 - y0) * t + (h if k % 2 else -h) * r.uniform(0.7, 1.1)])
    return pts


def subdivide(poly, n=10, amp=5, seed=1):
    r = random.Random(seed); out = []
    for i in range(len(poly)):
        a = poly[i]; b = poly[(i + 1) % len(poly)]
        for k in range(n):
            t = k / n
            out.append([a[0] + (b[0] - a[0]) * t + r.uniform(-amp, amp), a[1] + (b[1] - a[1]) * t + r.uniform(-amp, amp)])
    return out


def bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _char_weight(ch):
    if ch in 'ilI1.,:;\'|!':
        return 0.55
    if ch in 'mwMW@#%':
        return 1.32
    if ch.isupper():
        return 1.12
    return 1.0


def text_w(text, size, font='serif', k=None):
    base = k if k is not None else FONT_SCALE.get(font, 0.56)
    lines = text.split('\n') or ['']
    return max(sum(_char_weight(c) for c in ln) for ln in lines) * size * base


def _box_overlap(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    return max(0.0, x1 - x0) * max(0.0, y1 - y0)


# ---------------------------------------------------------------- schema validation

TOP_KEYS = {'title', 'source', 'voice', 'format', 'safe_zone', 'mode', 'theme', 'music', 'captions', 'beat_gap_frames', 'beats'}
BEAT_TYPES = {'subject', 'diagram', 'chart', 'stat', 'closer', 'versus', 'document', 'timeline', 'cards', 'doc_title'}
BEAT_KEYS = {
    'type', 'line', 'voice', 'enter', 'layout', 'fig', 'title', 'title_cues', 'note', 'points', 'prop',
    'subject', 'image', 'annotate', 'wiggle', 'clipping', 'arrows', 'circles', 'tags',
    'series', 'xlabels', 'zero', 'number', 'number_cue', 'caption', 'caption_cues',
    'headline', 'headline_cues', 'ransom', 'ransom_cue', 'block_color',
    'left', 'right', 'vs_text', 'quote', 'body', 'highlight_words', 'source_label',
    'events', 'cards', 'bg_video', 'ai_prompt', 'archetype', 'top_tag', 'hero_word', 'highlight_word', 'badge_text',
}


def validate_storyboard(sb, cutouts):
    warn = []
    for k in sb:
        if k not in TOP_KEYS:
            close = difflib.get_close_matches(k, TOP_KEYS, n=1)
            hint = f' (did you mean "{close[0]}"?)' if close else ''
            warn.append(f'unknown top-level key "{k}"{hint}')
    beats = sb.get('beats')
    if not isinstance(beats, list) or not beats:
        raise SystemExit('storyboard.json has no beats')

    for i, b in enumerate(beats):
        bt = b.get('type', 'subject')
        if bt not in BEAT_TYPES:
            raise SystemExit(f'beat {i + 1}: unknown beat type "{bt}" (valid: {", ".join(sorted(BEAT_TYPES))})')
        if not b.get('line'):
            raise SystemExit(f'beat {i + 1}: missing "line" text')
        for k in b:
            if k not in BEAT_KEYS:
                close = difflib.get_close_matches(k, BEAT_KEYS, n=1)
                hint = f' (did you mean "{close[0]}"?)' if close else ''
                warn.append(f'beat {i + 1}: unknown key "{k}"{hint}')

        req = {'subject': 'subject', 'diagram': 'image', 'chart': 'series', 'stat': 'number', 'closer': 'subject',
               'timeline': 'events', 'cards': 'cards'}.get(bt)
        if req and req not in b:
            raise SystemExit(f'beat {i + 1} ({bt}): missing required field "{req}"')
        if bt == 'versus':
            if 'left' not in b or 'right' not in b:
                raise SystemExit(f'beat {i + 1} (versus): requires "left" and "right"')
            for side in ('left', 'right'):
                if 'label' not in b[side] or not (b[side].get('subject') or b[side].get('image')):
                    raise SystemExit(f'beat {i + 1} ({side}): requires "label" and "subject" or "image"')
        if bt == 'document' and not isinstance(b.get('quote') or b.get('body'), str):
            raise SystemExit(f'beat {i + 1} (document): requires string "quote" or "body"')
        if bt == 'chart':
            if not isinstance(b.get('series'), list) or not b['series']:
                raise SystemExit(f'beat {i + 1} (chart): requires non-empty "series" list')
            arr = (b.get('note') or {}).get('arrow_to')
            if arr and (not isinstance(arr, list) or len(arr) < 1 or arr[0] >= len(b['series'])):
                raise SystemExit(f'beat {i + 1} (chart): note.arrow_to series index out of range')
        if bt == 'timeline':
            evs = b.get('events')
            if not isinstance(evs, list) or not evs or any('year' not in e or 'label' not in e for e in evs):
                raise SystemExit(f'beat {i + 1} (timeline): each event requires "year" and "label"')
        if bt == 'cards' and (not isinstance(b.get('cards'), list) or not b['cards']):
            raise SystemExit(f'beat {i + 1} (cards): requires non-empty "cards" list')

        # Cutout existence checks
        for ref_key in ('subject', 'image'):
            if ref_key in b and b[ref_key] not in cutouts:
                raise SystemExit(f'beat {i + 1}: cutout "{b[ref_key]}" not found in cutouts.json')
        if bt == 'versus':
            for side in ('left', 'right'):
                cname = b[side].get('subject') or b[side].get('image')
                if cname and cname not in cutouts:
                    raise SystemExit(f'beat {i + 1} ({side}): cutout "{cname}" not found in cutouts.json')
    return warn


# ---------------------------------------------------------------- scene builder

class Scene:
    def __init__(self, sb, cutouts, timing):
        self.sb, self.cut, self.timing = sb, cutouts, timing
        self.theme = resolve_theme(sb)
        self.fmt, self.W, self.H, self.safe = resolve_format(sb)
        self.portrait = self.H > self.W
        self.stacked = self.W <= 1200 or (self.fmt == '16:9' and self.safe['left'] >= 650)  # 9:16, 4:5, 1:1, and 16:9 reels_crop use vertical stack
        self.INK = self.theme['palette']['ink']
        self.DECOR = self.theme['palette'].get('decor', self.INK)
        self.ACCENT = self.theme['palette']['accent']
        self.PAPER = self.theme['palette']['paper']
        self.layers, self.beats, self.sfx, self.warn = [], [], [], []
        self._accent_boxes = {}   # beat_i -> [[x0, y0, x1, y1], ...]
        self._protect_boxes = {}  # beat_i -> [[x0, y0, x1, y1], ...] (annotated circles to keep clear of tags)

    # -- brush layers
    def layer(self, id, kind, strokes, pad=40, **kw):
        pts = [p for s in strokes for p in s] + kw.get('poly', [])
        x0, y0, x1, y1 = bbox(pts)
        x, y = math.floor(x0 - pad), math.floor(y0 - pad)
        w, h = math.ceil(x1 - x + pad * 2), math.ceil(y1 - y + pad * 2)
        loc = lambda s: [[round(px - x, 1), round(py - y, 1)] for px, py in s]
        if 'poly' in kw:
            kw['poly'] = loc(kw['poly'])
        color = kw.get('color', self.INK)
        if is_light_hex(color):
            kw['dual'] = True
        self.layers.append(dict(id=id, x=x, y=y, w=int(w), h=int(h), kind=kind, strokes=[loc(s) for s in strokes], **kw))
        return id

    def ink(self, id, strokes, weight=2.0, reveal=46, color=None):
        return self.layer(id, 'marker', strokes, color=color or self.DECOR, weight=weight, reveal=reveal)

    def highlight(self, id, strokes, weight=12, reveal=110, color=None):
        return self.layer(id, 'highlight', strokes, pad=60, color=color or self.ACCENT, weight=weight, reveal=reveal)

    def block(self, id, poly, rows=6, color=None, beat_i=None):
        if len(poly) < 12:
            poly = subdivide(poly, seed=sum(ord(c) for c in id))
        x0, y0, x1, y1 = bbox(poly)
        if beat_i is not None:
            self._accent_boxes.setdefault(beat_i, []).append([x0 - 14, y0 - 22, x1 + 14, y1 + 22])
        path = []
        for i in range(rows):
            yy = y0 + (y1 - y0) * (i + 0.5) / rows
            path += [[x0, yy], [x1, yy]] if i % 2 == 0 else [[x1, yy], [x0, yy]]
        return self.layer(id, 'block', [path], poly=poly, color=color or self.ACCENT, weight=1, reveal=max(20, int((y1 - y0) / rows * 1.9)))

    def subject_block_poly(self, x, y, w, h, cut_meta, min_w, min_h, jitter_seed=1):
        """Build an alpha-aware accent block polygon centered around the visible subject silhouette."""
        ab = cut_meta.get('alpha_bbox') or [0.18, 0.10, 0.85, 0.72]
        vx0, vy0 = x + w * ab[0], y + h * ab[1]
        vx1, vy1 = x + w * ab[2], y + h * ab[3]
        vw, vh = vx1 - vx0, vy1 - vy0
        bw = max(vw * 0.82, min_w)
        bh = max(vh * 0.72, min_h)
        cx = (vx0 + vx1) / 2
        cy = vy0 + vh * 0.44
        bx0 = max(self.safe['left'] - 20, cx - bw / 2)
        bx1 = min(self.W - self.safe['right'] + 20, bx0 + bw)
        bx0 = max(self.safe['left'] - 20, bx1 - bw)
        by0 = max(self.safe['top'] - 20, cy - bh / 2)
        by1 = by0 + bh
        r = random.Random(jitter_seed)
        return [
            [bx0 + r.uniform(-10, 14), by0 + r.uniform(-8, 12)],
            [bx1 + r.uniform(-12, 10), by0 + r.uniform(-14, 6)],
            [bx1 + r.uniform(-6, 14), by1 + r.uniform(-10, 8)],
            [bx0 + r.uniform(-14, 8), by1 + r.uniform(-6, 12)],
        ]

    # -- cut-outs
    def place(self, name, x, y, k):
        c = self.cut[name]
        S, ox, oy = c['scale'], c['ox'], c['oy']
        return lambda p: [x + (p[0] * S - ox) * k, y + (p[1] * S - oy) * k]

    def point(self, beat, ref, mapper):
        if isinstance(ref, str):
            pts = beat.get('points', {})
            if ref not in pts:
                raise SystemExit(f'beat "{beat.get("line", "")[:40]}": unknown point "{ref}" (define it in "points")')
            ref = pts[ref]
        return mapper(ref)

    def cutout_el(self, name, x, y, k, at, rot=0, wiggle_span=None):
        c = self.cut[name]
        el = dict(t='cutout', src=f'img/{c["file"]}', x=round(x, 1), y=round(y, 1),
                  w=round(c['w'] * k, 1), h=round(c['h'] * k, 1), rot=rot, at=at)
        if 'alpha_bbox' in c:
            el['alpha_bbox'] = c['alpha_bbox']
        wg = c.get('wiggle')
        if wg and wiggle_span:
            el['wiggle'] = dict(src=f'img/{wg["file"]}', x=wg['x'] * k, y=wg['y'] * k, w=wg['w'] * k, h=wg['h'] * k,
                                pivot=[wg['pivot'][0] * k, wg['pivot'][1] * k], **{'from': wiggle_span[0], 'to': wiggle_span[1]})
        return el

    def prop_el(self, name, x, y, maxdim, rot, at):
        if not name:
            return None
        if name not in self.cut:
            self.warn.append(f'prop "{name}" has no cut-out; skipped')
            return None
        c = self.cut[name]; k = maxdim / max(c['w'], c['h'])
        return self.cutout_el(name, x, y, k, at, rot)

    # -- timing
    def words_for(self, i):
        return self.word_ranges[i]

    def cue(self, beat_i, cue, default):
        if cue is None:
            return default
        if isinstance(cue, (int, float)):
            return int(cue)
        m = re.match(r'^(.*?)([+-]\d+)?$', str(cue).strip())
        word, off = m.group(1).strip(), int(m.group(2) or 0)
        start = self.beats_t[beat_i][0]
        if word.lower() == 'end':
            return self.beats_t[beat_i][1] - start + off
        a, b = self.words_for(beat_i)
        toks = [norm(t) for t in word.split()]
        words = self.timing['words']
        for j in range(a, b):
            if all(j + q < len(words) and norm(words[j + q]['w']).startswith(toks[q]) for q in range(len(toks))):
                return VO_START + round(words[j]['s'] * FPS) - start + off
        self.warn.append(f'cue "{cue}" not found in beat {beat_i + 1}; using default {default}')
        return default

    # ------------------------------------------------------------ build
    def build(self):
        beats = self.sb['beats']
        self.map_words(beats)
        starts = []
        for i, _ in enumerate(beats):
            a, _b = self.word_ranges[i]
            s = 0 if i == 0 else VO_START + round(self.timing['words'][a]['s'] * FPS) - LEAD
            starts.append(max(s, (starts[-1] + 24) if starts else 0))
        end = VO_START + round(self.timing['duration'] * FPS) + TAIL
        self.beats_t = [(s, starts[i + 1] if i + 1 < len(starts) else max(end, s + 45)) for i, s in enumerate(starts)]

        for i, beat in enumerate(beats):
            kind = beat.get('type', 'subject')
            fn = getattr(self, f'beat_{kind}', None)
            if not fn:
                raise SystemExit(f'unknown beat type "{kind}"')
            s, e = self.beats_t[i]
            cam_cycle = ['push_in', 'pan_right', 'pull_out', 'pan_left']
            cam_move = 'static' if kind in ('stat', 'closer') else cam_cycle[i % len(cam_cycle)]
            b = dict(start=s, end=e, dots=kind in ('diagram', 'chart', 'stat', 'closer', 'versus', 'timeline', 'cards'),
                     push=0.035, cam_move=cam_move, shake_at=[2], elements=[], top=[])
            if self.fmt == '16:9' and self.safe['left'] >= 650 and kind != 'doc_title':
                b['elements'].append(dict(t='grid', x=60, y=140, w=520, h=420, rot=-1.5, alpha=0.22))
                b['elements'].append(dict(t='grid', x=1340, y=480, w=520, h=420, rot=1.2, alpha=0.22))
            if beat.get('bg_video'):
                b['bg_video'] = beat['bg_video']
            fn(i, beat, b)
            self.resolve_collisions(i, b)
            if beat.get('bg'): b['bg'] = beat['bg']
            if beat.get('bg_style'): b['bgStyle'] = beat['bg_style']
            if 'dots' in beat: b['dots'] = bool(beat['dots'])
            self.beats.append(b)

        # Unique transition overlays straddling beat ends without altering audio timing
        for i, beat in enumerate(beats):
            if i and beat.get('enter', 'slide' if beat.get('type') == 'chart' else 'cut') == 'wipe':
                prev = self.beats[i - 1]; dur = prev['end'] - prev['start']
                lid = self.wipe_layer(i)
                prev['top'].append(dict(t='brush', id=lid, **{'from': max(0, dur - 12), 'to': dur}, ease='in'))
                self.sfx.append(['scribble', max(0, prev['end'] - 13), 16, 0.5])

        self.auto_sfx()
        voice = self.timing.get('voice') or self.sb.get('voice', 'audio/vo.mp3')
        scene = dict(
            fps=FPS, width=self.W, height=self.H, duration=self.beats[-1]['end'],
            format=self.fmt, safe=self.safe, theme=self.theme,
            voice=dict(src=voice, start=VO_START),
            layers=self.layers, beats=self.beats,
            sfx=sorted(self.sfx, key=lambda s: s[1]),
        )
        if self.sb.get('music'):
            m = self.sb['music'] if isinstance(self.sb['music'], dict) else {'src': self.sb['music']}
            speech_spans = []
            for b in self.beats:
                a, b_ = b['start'], b['end']
                if speech_spans and a <= speech_spans[-1][1] + 6:
                    speech_spans[-1][1] = max(speech_spans[-1][1], b_)
                else:
                    speech_spans.append([a, b_])
            scene['music'] = {
                'src': m['src'],
                'volume': m.get('volume', 0.25),
                'duckTo': m.get('duck_to', 0.08),
                'fadeOut': m.get('fade_out', 20),
                'speechSpans': speech_spans,
            }
        if self.sb.get('captions'):
            cap = self.sb['captions'] if isinstance(self.sb['captions'], dict) else {'style': 'reel-pill'}
            if cap.get('enabled', True):
                scene['captions'] = {
                    'style': cap.get('style', 'reel-pill'),
                    'words': [
                        {'w': w['w'], 's': VO_START + round(w['s'] * FPS), 'e': VO_START + round(w['e'] * FPS)}
                        for w in self.timing['words']
                    ],
                }
        return scene

    def map_words(self, beats):
        words = self.timing['words']
        if isinstance(self.timing.get('beat_ranges'), list) and len(self.timing['beat_ranges']) == len(beats):
            self.word_ranges = [tuple(r) for r in self.timing['beat_ranges']]
            return
        j = 0; self.word_ranges = []
        for beat in beats:
            n = len(beat['line'].split())
            self.word_ranges.append((min(j, len(words) - 1), min(j + n, len(words))))
            j += n
        if j != len(words):
            self.warn.append(f'script has {j} words but timing has {len(words)}; run `vox.py timing` again')

    def wipe_layer(self, i):
        r = random.Random(10 + i * 7); scr = []
        step_y = max(120, int(self.H / 7.5))
        step_x = max(200, int(self.W / 7))
        rows = int(self.H / step_y) + 2
        cols = int(self.W / step_x) + 2
        for row in range(rows):
            y0 = -80 + row * step_y
            pts = [[-140 + k * step_x + r.uniform(-25, 25), y0 + (step_y * 0.9 if k % 2 else 0) + r.uniform(-20, 20)] for k in range(cols)]
            scr.append(pts if row % 2 == 0 else pts[::-1])
        lid = f'b{i}_wipe'
        self.layers.append(dict(id=lid, x=0, y=0, w=self.W, h=self.H, kind='scribble', strokes=scr,
                                color=self.ACCENT, weight=16, reveal=220))
        return lid

    def auto_sfx(self):
        for b in self.beats:
            s = b['start']; slaps = 0; typed = False; last_marker = -99
            for el in b['elements']:
                t = el.get('t')
                if t == 'cutout' and slaps < 2:
                    self.sfx.append(['slap', s + el['at'], 12, 0.35]); slaps += 1
                elif t in ('tag', 'typed') and not typed:
                    at = el['at'] if t == 'tag' else el['lines'][0]['at']
                    self.sfx.append(['type', s + at, 14, 0.18]); typed = True
                elif t == 'brush' and not el['id'].endswith('_block') and not el['id'].endswith('_disc') and not el['id'].endswith('_wipe') and el['to'] > el['from']:
                    if el['from'] - last_marker > 5:
                        self.sfx.append(['marker', s + el['from'], min(18, el['to'] - el['from'] + 6), 0.28]); last_marker = el['from']
                elif t == 'slide':
                    self.sfx.append(['slide', max(0, s - 1), 16, 0.5])
                elif t == 'ransom':
                    self.sfx.append(['slap', s + el['at'], 10, 0.25])

    def resolve_collisions(self, beat_i, b):
        """Clamp text/tags inside safe viewport and nudge overlapping tags."""
        x0_s, y0_s = self.safe['left'], self.safe['top']
        x1_s, y1_s = self.W - self.safe['right'], self.H - self.safe['bottom']
        placed = []
        # Reserve typed & hand boxes first
        for el in b['elements']:
            if el.get('t') in ('typed', 'hand', 'ransom') and '_bbox' in el:
                bx = el['_bbox']
                dx = 0
                if bx[0] < x0_s:
                    dx = x0_s - bx[0]
                elif bx[2] > x1_s:
                    dx = x1_s - bx[2]
                if dx and el.get('align') != 'center':
                    el['x'] += dx
                    bx[0] += dx; bx[2] += dx
                placed.append(bx)

        # Clamp and nudge tags against accent blocks, reserved text boxes, and annotated circles
        accent_boxes = self._accent_boxes.get(beat_i, [])
        protect_boxes = self._protect_boxes.get(beat_i, [])
        for el in b['elements']:
            if el.get('t') != 'tag' or '_bbox' not in el:
                continue
            bx = el['_bbox']
            bw, bh = bx[2] - bx[0], bx[3] - bx[1]
            nx = min(max(bx[0], x0_s), max(x0_s, x1_s - bw))
            ny = min(max(bx[1], y0_s), max(y0_s, y1_s - bh))
            # Check collision against placed boxes & annotated circles (unless tag is an external leader label)
            obstacles = placed + ([] if el.get('_leader') else protect_boxes)
            for _ in range(6):
                cand = [nx, ny, nx + bw, ny + bh]
                hit = next((pb for pb in obstacles if _box_overlap(cand, pb) > 0.12 * bw * bh), None)
                if not hit:
                    break
                if hit in protect_boxes and hit[1] - bh - 12 >= y0_s:
                    ny = hit[1] - bh - 14
                elif ny - bh - 12 >= y0_s:
                    ny -= bh + 14
                elif ny + bh + 12 <= y1_s - bh:
                    ny += bh + 14
                else:
                    break
            dx, dy = nx - bx[0], ny - bx[1]
            el['x'] += dx; el['y'] += dy
            el['_bbox'] = [nx, ny, nx + bw, ny + bh]
            placed.append(el['_bbox'])

            # Auto-invert tag whenever >=20% of its box overlaps an accent block/disc
            if not el.get('bg') and any(_box_overlap(el['_bbox'], ab) > 0.20 * bw * bh for ab in accent_boxes):
                el['bg'] = self.INK
                el['fg'] = self.ACCENT

    # ------------------------------------------------------------ shared elements

    def add_tag(self, b, text, x, y, at, size=22, rot=-2):
        tw = text_w(text, size, 'elite') + 30
        th = size * 1.45 + 10
        el = dict(t='tag', text=text, x=round(x, 1), y=round(y, 1), at=at, size=size, rot=rot,
                  _bbox=[round(x, 1), round(y, 1), round(x + tw, 1), round(y + th, 1)])
        b['elements'].append(el)
        return el

    def add_typed(self, b, x, y, size, lh, lines_spec, font='serif', align='left', cps=2, color=None):
        tw = max(text_w(ln['text'], size, font) for ln in lines_spec)
        th = len(lines_spec) * size * lh
        x0 = x - tw / 2 if align == 'center' else x
        el = dict(t='typed', x=round(x, 1), y=round(y, 1), size=size, lh=lh, font=font, align=align, cps=cps,
                  lines=lines_spec, _bbox=[round(x0, 1), round(y, 1), round(x0 + tw, 1), round(y + th, 1)])
        if color:
            el['color'] = color
        b['elements'].append(el)
        return el

    def title_column(self, i, beat, b, x, y, size, lh, fig_y, default_at=8, gap=16, align='left', max_w=None):
        if beat.get('fig'):
            fx = x - 70 if align == 'center' else x + 2
            self.add_tag(b, beat['fig'], fx, fig_y, at=4, size=20 if self.portrait else 24)
            y = max(y, fig_y + (54 if self.portrait else 56))
        lines = beat.get('title') or []
        if isinstance(lines, str):
            lines = [lines]
        if max_w and lines:
            longest = max(text_w(t, size, 'serif') for t in lines)
            if longest > max_w:
                size = max(36, int(size * max_w / longest))
                lh = round(size * 1.12)
        cues = beat.get('title_cues') or [None] * len(lines)
        if lines:
            spec = [dict(text=t, at=self.cue(i, c, default_at + gap * k)) for k, (t, c) in enumerate(zip(lines, cues))]
            self.add_typed(b, x, y, size, lh / size, spec, font='serif', align=align)
        return y + len(lines) * lh

    def note(self, i, beat, b, x, y, size, default_at, swipe=True, max_w=430, align='left'):
        n = beat.get('note')
        if not n:
            return None
        text = n['text']
        max_line_w = max(text_w(l, size, 'marker') for l in text.split('\n'))
        if max_line_w > max_w:
            size = max(28, int(size * max_w / max_line_w))
        at = self.cue(i, n.get('cue'), default_at)
        lns = text.split('\n')
        nl = len(lns)
        tw = max(text_w(l, size, 'marker') for l in lns)
        nx = x - tw / 2 if align == 'center' else x
        if swipe:
            for li, ln_txt in enumerate(lns):
                lw = text_w(ln_txt, size, 'marker')
                ly = y + li * size * 1.05
                lx = nx + (tw - lw) / 2 if align == 'center' else nx
                sw = self.highlight(f'b{i}_note_swipe{li}',
                                    [[[lx - 14, ly + size * 0.90], [lx + lw * 0.5, ly + size * 0.84], [lx + lw + 14, ly + size * 0.78]]],
                                    weight=round(12 * size / 92, 1), reveal=int(120 * size / 92))
                b['elements'].append(dict(t='brush', id=sw, **{'from': max(0, at - 2 + li * 4), 'to': at + 5 + li * 4}, ease='out'))
        el = dict(t='hand', text=text, x=round(nx, 1), y=round(y, 1), size=size, rot=-4,
                  **{'from': at, 'to': at + 9 * nl},
                  _bbox=[round(nx, 1), round(y, 1), round(nx + tw, 1), round(y + nl * size * 1.08, 1)])
        b['elements'].append(el)
        return dict(x=nx, y=y, size=size, at=at, w=tw)

    def note_arrow(self, i, b, note, target, kind='left'):
        x, y, at = note['x'], note['y'], note['at']
        if kind == 'left':
            s = [x - 24, y + note['size'] * 0.4]
            pts = bez([s, [s[0] - 120, s[1] + 44], [target[0] + 65, target[1] + 68], target])
        else:
            s = [x + note.get('w', 120) * 0.35, y + note['size'] * 1.35]
            pts = bez([s, [s[0] - 20, s[1] + 120], [target[0] + 75, target[1] - 32], target])
        lid = self.ink(f'b{i}_note_arrow', [pts] + head(pts, 30), weight=2.0, reveal=44)
        b['elements'].append(dict(t='brush', id=lid, **{'from': at + 8, 'to': at + 16}))

    def annotations(self, i, beat, b, mapper, k, cut_scale, default_at=20):
        circles = {}
        for n, a in enumerate(beat.get('annotate', [])):
            if 'circle' in a:
                p = self.point(beat, a['circle'], mapper)
                rx, ry = [v * k * cut_scale for v in a.get('size', [130, 160])]
                at = self.cue(i, a.get('cue'), default_at)
                lid = self.ink(f'b{i}_circle{n}', [ellipse_pts(p[0], p[1] + 6, rx, ry, seed=n + 2)], weight=2.1, reveal=50)
                b['elements'].append(dict(t='brush', id=lid, **{'from': at, 'to': at + 12}))
                self._protect_boxes.setdefault(i, []).append([p[0] - rx, p[1] + 6 - ry, p[0] + rx, p[1] + 6 + ry])
                circles[a['circle'] if isinstance(a['circle'], str) else n] = (p, rx * 1.12, ry * 1.12)
            elif 'marks' in a:
                p = self.point(beat, a['marks'], mapper)
                at = self.cue(i, a.get('cue'), 8)
                a0, a1 = (-38, 38) if a.get('dir', 'right') == 'right' else (142, 218)
                lid = self.ink(f'b{i}_marks{n}', [arc(p[0], p[1], r, a0, a1) for r in (48, 78, 108)], weight=1.9, reveal=36)
                b['elements'].append(dict(t='brush', id=lid, **{'from': at, 'to': at + 8}))
            elif 'underline' in a:
                p0 = self.point(beat, a['underline'][0], mapper); p1 = self.point(beat, a['underline'][1], mapper)
                at = self.cue(i, a.get('cue'), default_at)
                lid = self.ink(f'b{i}_under{n}', [bez([p0, [(p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + 8], p1])], weight=2.0)
                b['elements'].append(dict(t='brush', id=lid, **{'from': at, 'to': at + 8}))
        return circles

    def arrow_target(self, circles, ref, p, side='right'):
        if ref in circles:
            (cx, cy), rx, ry = circles[ref]
            if side == 'top':
                return [cx, cy - ry]
            return [cx + rx * 1.12, cy + ry * 0.3] if side == 'right' else [cx, cy + ry]
        return p

    # ------------------------------------------------------------ beat types

    def beat_subject(self, i, beat, b):
        name = beat['subject']; c = self.cut[name]
        E = b['elements']
        blk_col = beat.get('block_color')
        wig = beat.get('wiggle')
        span = (self.cue(i, wig.get('from'), 6), self.cue(i, wig.get('to'), b['end'] - b['start'] - 14)) if wig else None

        if self.stacked:
            top, bot = self.safe['top'], self.H - self.safe['bottom']
            left, right = self.safe['left'], self.W - self.safe['right']
            avail_h, avail_w = bot - top, right - left
            tsize = 68 if avail_h >= 1100 else 56
            ny = self.title_column(i, beat, b, left + 8, top + 62, tsize, round(tsize * 1.12), top + 10, max_w=avail_w - 220)
            note = self.note(i, beat, b, left + 16, ny + 16, 66 if avail_h >= 1100 else 54, 30, max_w=avail_w - 220)
            hdr_bot = (note['y'] + note['size'] + 24) if note else (ny + 24)
            sub_h = max(320, bot - hdr_bot - 16)
            k = min(1.0, (self.W - 140) / c['w'], min(860, sub_h) / c['h'])
            w, h = c['w'] * k, c['h'] * k
            x = (self.W - w) / 2
            y = self.H - h - (180 if self.portrait else 60) if c.get('touches_bottom') else max(hdr_bot + 10, bot - h - 10)
            mp = self.place(name, x, y, k)
            E.append(dict(t='grid', x=left, y=top + 40, w=min(540, int(avail_w * 0.65)), h=min(420, int(avail_h * 0.34)), rot=-1.5))
            pe = self.prop_el(beat.get('prop'), right - 200, top + 24, min(220, int(avail_h * 0.2)), -16 if i % 2 == 0 else 14, 12)
            if pe:
                E.append(pe)
            poly = self.subject_block_poly(x, y, w, h, c, min_w=min(540, avail_w - 60), min_h=min(460, int(sub_h * 0.72)), jitter_seed=i + 1)
            E.append(dict(t='brush', id=self.block(f'b{i}_block', poly, color=blk_col, beat_i=i), **{'from': 0, 'to': 9}, ease='out'))
            E.append(self.cutout_el(name, x, y, k, 2, wiggle_span=span))
            sx0 = max(left, x + w * 0.08)
            if self.theme.get('preset') != 'bengaluru-re':
                E.append(dict(t='brush', id=self.ink(f'b{i}_scribble', [zigzag(sx0, max(top + 30, y - 10), sx0 + 230, max(top + 10, y - 28), 6, 26, i + 3)], 1.7, 54), **{'from': 14, 'to': 24}))
            circles = self.annotations(i, beat, b, mp, k, c['scale'])
            if note and beat['note'].get('arrow_to'):
                ref = beat['note']['arrow_to']
                self.note_arrow(i, b, note, self.arrow_target(circles, ref, self.point(beat, ref, mp), side='top'), kind='down')
            return

        # 16:9 / 1:1 / 4:5 horizontal split
        mirror = beat.get('layout') == 'mirror'
        k = min(1.0, (self.W * 0.52) / c['w'], (self.H * 0.83) / c['h'])
        w, h = c['w'] * k, c['h'] * k
        y = self.H + 40 - h if c.get('touches_bottom') else self.H - h - 70
        x = min(max(self.W * 0.46 - w / 2, 220), self.W * 0.72 - w) if not mirror else max(self.W * 0.48, self.W - w - 120)
        mp = self.place(name, x, y, k)
        E.append(dict(t='grid', x=110 if not mirror else self.W - 710, y=110, w=600, h=540, rot=-1.5))
        if beat.get('clipping'):
            cl = beat['clipping']
            E.append(dict(t='clipping', x=70 if not mirror else self.W - 500, y=600, w=430, h=420, rot=-2, at=6, **cl))
        prop_x, prop_y, prop_rot = (210, 140, -32) if i % 2 == 0 else (150, 620, 18)
        if beat.get('clipping'):
            prop_x, prop_y, prop_rot = (210, 140, -32)
        pe = self.prop_el(beat.get('prop'), prop_x, prop_y, 350, prop_rot, 12)
        if pe:
            E.append(pe)
        poly = self.subject_block_poly(x, y, w, h, c, min_w=520, min_h=480, jitter_seed=i + 1)
        E.append(dict(t='brush', id=self.block(f'b{i}_block', poly, color=blk_col, beat_i=i), **{'from': 0, 'to': 9}, ease='out'))
        E.append(self.cutout_el(name, x, y, k, 2, wiggle_span=span))
        # Draw scribble after cutout near top-left shoulder so it isn't hidden
        ab = c.get('alpha_bbox') or [0.18, 0.10, 0.85, 0.72]
        sx0 = max(self.safe['left'], x + w * ab[0] - 60)
        sy0 = max(self.safe['top'] + 20, y + h * ab[1] + 20)
        E.append(dict(t='brush', id=self.ink(f'b{i}_scribble', [zigzag(sx0, sy0, sx0 + 230, sy0 - 22, 6, 36, i + 3)], 1.7, 54), **{'from': 14, 'to': 24}))
        circles = self.annotations(i, beat, b, mp, k, c['scale'])

        cx = 90 if mirror else max(self.W - 500, x + w + 30)
        col_w = (x - 110) if mirror else (self.W - self.safe['right'] - cx)
        ny = self.title_column(i, beat, b, cx - 2, 340, 74, 83, 282, max_w=max(320, col_w)) + 46
        note = self.note(i, beat, b, cx + 10, ny, 88, 32, max_w=max(300, col_w - 20))
        if note and beat['note'].get('arrow_to'):
            ref = beat['note']['arrow_to']
            self.note_arrow(i, b, note, self.arrow_target(circles, ref, self.point(beat, ref, mp)))

    def beat_diagram(self, i, beat, b):
        name = beat['image']; c = self.cut[name]
        E = b['elements']
        blk_col = beat.get('block_color')
        if self.stacked:
            top, bot = self.safe['top'], self.H - self.safe['bottom']
            left, right = self.safe['left'], self.W - self.safe['right']
            avail_h, avail_w = bot - top, right - left
            tsize = 64 if avail_h >= 1100 else 52
            ny = self.title_column(i, beat, b, left + 16, top + 64, tsize, round(tsize * 1.12), top + 12, default_at=6, gap=14, max_w=avail_w - 24)
            note = self.note(i, beat, b, left + 22, ny + 16, 48 if avail_h >= 1100 else 42, 56, swipe=True, max_w=avail_w - 48)
            hdr_bot = (note['y'] + note['size'] + 24) if note else (ny + 24)
            E.insert(0, dict(t='grid', x=left, y=top, w=min(620, int(avail_w * 0.72)), h=max(240, int(hdr_bot - top + 12)), rot=1))
            prop_space = 180 if beat.get('prop') and avail_h >= 1100 else 10
            max_dh = max(280, min(700, bot - hdr_bot - prop_space))
            k = min(1.0, (avail_w + 40) / c['w'], max_dh / c['h'])
            w, h = c['w'] * k, c['h'] * k
            x = (left + right - w) / 2
            y = hdr_bot + ((bot - prop_space - hdr_bot) - h) / 2
            cx0, cy0 = x + w / 2, y + h / 2
        else:
            k = min(1.0, (self.W * 0.46) / c['w'], (self.H * 0.65) / c['h'])
            w, h = c['w'] * k, c['h'] * k
            x, y = self.W * 0.365 - w / 2, self.H * 0.494 - h / 2
            cx0, cy0 = x + w / 2, y + h / 2 + 7
            E.append(dict(t='grid', x=self.W - 670, y=120, w=640, h=470, rot=1))

        mp = self.place(name, x, y, k)
        rx = max(w * 0.44, min(w, h) * 0.40); ry = max(h * 0.48, min(w, h) * 0.40)
        disc = [[cx0 + math.cos(a) * rx * (1 + 0.025 * math.sin(5 * a)), cy0 + math.sin(a) * ry * (1 + 0.025 * math.sin(5 * a))]
                for a in [q / 40 * 2 * math.pi for q in range(40)]]
        E.append(dict(t='brush', id=self.block(f'b{i}_disc', disc, rows=7, color=blk_col, beat_i=i), **{'from': 0, 'to': 10}, ease='out'))
        E.append(self.cutout_el(name, x, y, k, 2))

        pe = self.prop_el(beat.get('prop'),
                          (self.W - self.safe['right'] - 170) if self.stacked else (self.W - 270),
                          (self.H - self.safe['bottom'] - 240) if self.stacked else 600,
                          200 if self.stacked else 440, 10, 22)
        if pe:
            E.append(pe)

        for n, ar in enumerate(beat.get('arrows', [])):
            pts = [self.point(beat, p, mp) for p in ar['path']]
            body = bez(pts, n=12 * len(pts))
            strokes = [body] + head(body, 34)
            if ar.get('spark'):
                sx, sy = pts[0]
                strokes += [[[sx + math.cos(a) * 22, sy + math.sin(a) * 22], [sx + math.cos(a) * 48, sy + math.sin(a) * 48]]
                            for a in (math.radians(d) for d in (-150, -110, -70, -30))]
            at = self.cue(i, ar.get('cue'), 12 + 20 * n)
            if ar.get('dashed'):
                lid = self.layer(f'b{i}_arrow{n}', 'dashed', strokes, color=self.INK, weight=2.5, dashed=[0], dash=26, gap=17, reveal=48)
            else:
                lid = self.ink(f'b{i}_arrow{n}', strokes, weight=2.2, reveal=50)
            E.append(dict(t='brush', id=lid, **{'from': at, 'to': at + 15}, ease='sin' if ar.get('dashed') else 'inout'))

        for n, ci in enumerate(beat.get('circles', [])):
            p = self.point(beat, ci['at'], mp)
            crx, cry = [v * k * c['scale'] for v in ci.get('size', [150, 100])]
            at = self.cue(i, ci.get('cue'), 30)
            strokes = [ellipse_pts(p[0], p[1] + 4, crx, cry, 190, 1.08, -8, seed=n + 5)]
            lx0 = p[0] + crx * 1.1
            if ci.get('label'):
                strokes.append([[lx0, p[1] + 10], [lx0 + 110, p[1] + 18]])
            lid = self.ink(f'b{i}_circle{n}', strokes, weight=2.1, reveal=44)
            E.append(dict(t='brush', id=lid, **{'from': at, 'to': at + 11}))
            self._protect_boxes.setdefault(i, []).append([p[0] - crx, p[1] + 4 - cry, p[0] + crx, p[1] + 4 + cry])
            if ci.get('label'):
                tl = self.add_tag(b, ci['label'], lx0 + 118, p[1] - 2, at=at + 6, size=20 if self.stacked else 22, rot=2)
                tl['_leader'] = True

        for n, tg in enumerate(beat.get('tags', [])):
            p = self.point(beat, tg['at'], mp)
            self.add_tag(b, tg['text'], p[0] + tg.get('dx', -200), p[1] + tg.get('dy', -96),
                         at=self.cue(i, tg.get('cue'), 14), size=20 if self.stacked else 22, rot=-3)

        if not self.stacked:
            ny = self.title_column(i, beat, b, self.W - 622, 246, 72, 79, 190, default_at=6, gap=14, max_w=540) + 58
            self.note(i, beat, b, self.W - 610, ny, 50, 60, swipe=True, max_w=540)

    def beat_chart(self, i, beat, b):
        E = b['elements']
        E.append(dict(t='slide', at=0, grid=True))
        if self.stacked:
            top, bot = self.safe['top'], self.H - self.safe['bottom']
            left, right = self.safe['left'], self.W - self.safe['right']
            avail_h, avail_w = bot - top, right - left
            X0, X1 = left + 45, right - 15
            if beat.get('fig'):
                self.add_tag(b, beat['fig'], X0, top + 12, at=7, size=20)
            title = beat.get('title')
            ty = top + (64 if beat.get('fig') else 16)
            if title:
                tstr = title if isinstance(title, str) else title[0]
                self.add_typed(b, X0, ty, 58 if avail_h >= 1100 else 48, 1.1, [dict(text=tstr, at=9)], font='serif')
                ty += 78
            Y0 = max(ty + 40, top + int(avail_h * 0.22))
            Y1 = bot - (165 if beat.get('note') else 65)
            pe = self.prop_el(beat.get('prop'), right - 175, top + 16, min(200, int(avail_h * 0.16)), -12, 14)
        else:
            X0, X1, Y0, Y1 = 230, (self.W - 320 if (beat.get('prop') and beat.get('xlabels')) else self.W - 230), 360, 840
            if beat.get('fig'):
                self.add_tag(b, beat['fig'], X0 + 2, 112, at=7)
            title = beat.get('title')
            if title:
                tstr = title if isinstance(title, str) else title[0]
                self.add_typed(b, X0, 168, 72, 1.1, [dict(text=tstr, at=9)], font='serif')
            pe = self.prop_el(beat.get('prop'), self.W - 260, 430 if beat.get('xlabels') else 660, 210 if beat.get('xlabels') else 300, -12, 14)
        if pe:
            E.append(pe)

        series = beat['series']
        vals = [self.series_values(s) for s in series]
        allv = []
        for s, vv in zip(series, vals):
            allv += vv
            for m in s.get('morph', []):
                base = s.get('baseline', 0)
                allv += m['values'] if 'values' in m else [base + (v - base) * m['scale'] for v in vv]
        lo, hi = min(allv), max(allv)
        if beat.get('zero') and lo > 0:
            lo = 0
        pad = (hi - lo) * 0.06 or 1
        lo, hi = lo - pad, hi + pad
        ymap = lambda v: Y1 - (v - lo) / (hi - lo) * (Y1 - Y0)
        pts_of = lambda vv: [[X0 + (X1 - X0) * q / max(1, len(vv) - 1), ymap(v)] for q, v in enumerate(vv)]

        finals = []
        for n, (s, vv) in enumerate(zip(series, vals)):
            at = max(8, self.cue(i, s.get('cue'), 11 + 22 * n))
            style = s.get('style', 'ink')
            pts = pts_of(vv)
            if style == 'highlight':
                lid = self.layer(f'b{i}_s{n}', 'highlight', [pts], pad=60, color=self.ACCENT, weight=5.4, reveal=80)
                dur = 21
            elif style == 'dashed':
                lid = self.layer(f'b{i}_s{n}', 'dashed', [pts], color=self.INK, weight=2.2, dashed=[0], dash=20, gap=13, reveal=60)
                dur = 18
            else:
                lid = self.layer(f'b{i}_s{n}', 'wave', [pts], color=self.INK, weight=1.9, pen='rotring', reveal=60)
                dur = 13
            morphs = s.get('morph', [])
            m_at = [self.cue(i, m.get('cue'), at + dur + 8 + 6 * q) for q, m in enumerate(morphs)]
            E.append(dict(t='brush', id=lid, **{'from': at, 'to': at + dur}, ease='linear', **({'until': m_at[0]} if morphs else {})))
            last = pts; base = s.get('baseline', 0)
            for q, m in enumerate(morphs):
                mv = m['values'] if 'values' in m else [base + (v - base) * m['scale'] for v in vv]
                last = pts_of(mv)
                mid = self.layer(f'b{i}_s{n}m{q}', 'wave' if style == 'ink' else style if style != 'dashed' else 'dashed', [last],
                                 color=self.ACCENT if style == 'highlight' else self.INK, weight=5.4 if style == 'highlight' else 1.9,
                                 pen='rotring', reveal=60, pad=60, **({'dashed': [0], 'dash': 20, 'gap': 13} if style == 'dashed' else {}))
                E.append(dict(t='brush', id=mid, **{'from': m_at[q], 'to': m_at[q]}, **({'until': m_at[q + 1]} if q + 1 < len(morphs) else {})))
            finals.append(last)
            if s.get('dots'):
                E.append(dict(t='dots', pts=[[round(p[0], 1), round(p[1], 1)] for p in pts], at=at + dur, r=7, every=1))
            if s.get('label'):
                lb = s['label']; f = lb.get('at', 0.2); p = pts[min(len(pts) - 1, int(f * (len(pts) - 1)))]
                E.append(dict(t='hand', text=lb['text'], x=p[0] - 20, y=p[1] + lb.get('dy', -150), size=48 if self.portrait else 52, rot=-5,
                              **{'from': at + 9, 'to': at + 18}))
            if s.get('tag'):
                self.add_typed(b, X0 + 2, pts[0][1] + 18, 22 if self.portrait else 24, 1.1, [dict(text=s['tag'], at=at + 6)], font='elite', cps=3)

        for n, xl in enumerate(beat.get('xlabels', [])):
            xl = xl if isinstance(xl, dict) else dict(text=xl, at=n / max(1, len(beat['xlabels']) - 1))
            self.add_typed(b, X0 + (X1 - X0) * xl['at'] - 30, Y1 + 26, 20 if self.portrait else 22, 1.1, [dict(text=xl['text'], at=12)], font='elite', cps=4)

        n = beat.get('note')
        if n:
            nx = X0 + 10 if self.stacked else 1420
            ny = min(self.H - self.safe['bottom'] - 64, Y1 + 78) if self.stacked else 246
            note = self.note(i, beat, b, nx, ny, 44 if self.stacked else 54, 60, swipe=False, max_w=460)
            if n.get('arrow_to'):
                si, f = n['arrow_to']; fp = finals[si]; p = fp[min(len(fp) - 1, int(f * (len(fp) - 1)))]
                self.note_arrow(i, b, note, [p[0] + 12, p[1] - 10], kind='down')

    def series_values(self, s):
        v = s['values']
        if v == 'burst':
            rr = random.Random(s.get('seed', 3)); noise = s.get('noise', 0); out = []
            for q in range(293):
                x = q / 292
                env = math.exp(-((x - 0.5) / 0.171) ** 2)
                out.append(205 * env * math.sin((x - 0.5) * 1460 / 62 * math.pi + 0.6) * (1 + noise * rr.uniform(-1, 1)))
            return out
        return [float(q) for q in v]

    def beat_stat(self, i, beat, b):
        E = b['elements']
        blk_col = beat.get('block_color')
        num = beat['number']
        at = self.cue(i, beat.get('number_cue'), 6)
        if self.stacked:
            top, bot = self.safe['top'], self.H - self.safe['bottom']
            left, right = self.safe['left'], self.W - self.safe['right']
            avail_h, avail_w = bot - top, right - left
            cx = (left + right) / 2
            cy = top + avail_h * 0.36
            bh = min(310, int(avail_h * 0.30))
            by0, by1 = cy - bh / 2, cy + bh / 2
            E.append(dict(t='grid', x=left, y=min(bot - 260, by1 + 60), w=min(480, int(avail_w * 0.65)), h=min(360, int(avail_h * 0.30)), rot=1.5))
            poly = [[left + 20, by0 + 15], [right - 10, by0 - 10], [right + 10, by1], [left + 5, by1 + 20]]
            E.append(dict(t='brush', id=self.block(f'b{i}_block', poly, color=blk_col, beat_i=i), **{'from': 0, 'to': 9}, ease='out'))
            pe = self.prop_el(beat.get('prop'), left, bot - min(240, int(avail_h * 0.24)), min(240, int(avail_h * 0.22)), -14, 14)
            if pe:
                E.append(pe)
            if beat.get('fig'):
                self.add_tag(b, beat['fig'], left + 24, max(top + 8, by0 - 68), at=4, size=20)
            size = min(150, int((avail_w - 80) / max(1, len(num) * 0.85)))
            rw_w = text_w(num, size, 'anton') * 1.25
            E.append(dict(t='ransom', text=num, x=cx, y=cy - size * 0.62, at=at, size=size, align='center',
                          _bbox=[cx - rw_w / 2, cy - size * 0.62, cx + rw_w / 2, cy + size * 0.62]))
            cap = beat.get('caption') or []
            if isinstance(cap, str):
                cap = [cap]
            if cap:
                spec = [dict(text=t, at=self.cue(i, (beat.get('caption_cues') or [None] * 9)[q], at + 10 + 14 * q)) for q, t in enumerate(cap)]
                self.add_typed(b, cx, by1 + 38, 52 if avail_h >= 1100 else 44, 1.15, spec, font='serif', align='center')
            self.note(i, beat, b, cx, bot - 110, 56 if avail_h >= 1100 else 46, at + 24, max_w=avail_w - 80, align='center')
            return

        E.append(dict(t='grid', x=self.W - 540, y=self.H - 440, w=460, h=380, rot=1.5))
        poly = [[470, 245], [1450, 212], [1478, 575], [445, 612]]
        E.append(dict(t='brush', id=self.block(f'b{i}_block', poly, color=blk_col, beat_i=i), **{'from': 0, 'to': 9}, ease='out'))
        pe = self.prop_el(beat.get('prop'), 120, 600, 400, -14, 14)
        if pe:
            E.append(pe)
        if beat.get('fig'):
            self.add_tag(b, beat['fig'], 490, 172, at=4)
        avail_w = self.W - self.safe['left'] - self.safe['right']
        size = min(210, int(min(1250, avail_w * 0.88) / max(1, len(num) * 0.82)))
        rw_w = text_w(num, size, 'anton') * 1.25
        E.append(dict(t='ransom', text=num, x=960, y=410 - size * 0.62, at=at, size=size, align='center',
                      _bbox=[960 - rw_w / 2, 410 - size * 0.62, 960 + rw_w / 2, 410 + size * 0.62]))
        cap = beat.get('caption') or []
        if isinstance(cap, str):
            cap = [cap]
        if cap:
            cap_sz = 40 if avail_w <= 600 else 60
            spec = [dict(text=t, at=self.cue(i, (beat.get('caption_cues') or [None] * 9)[q], at + 10 + 14 * q)) for q, t in enumerate(cap)]
            self.add_typed(b, 960, 660, cap_sz, 1.15, spec, font='serif', align='center')
        self.note(i, beat, b, 1150, 880, 64, at + 24, max_w=640)

    def beat_closer(self, i, beat, b):
        name = beat['subject']; c = self.cut[name]
        E = b['elements']
        blk_col = beat.get('block_color')
        lines = beat.get('headline') or []
        cues = beat.get('headline_cues') or [None] * len(lines)
        rw = beat.get('ransom')
        src = self.sb.get('source')

        if self.stacked:
            top, bot = self.safe['top'], self.H - self.safe['bottom']
            left, right = self.safe['left'], self.W - self.safe['right']
            avail_h, avail_w = bot - top, right - left
            max_cut_h = int(avail_h * 0.40)
            k = min(1.0, (avail_w + 40) / c['w'], max_cut_h / c['h'])
            w, h = c['w'] * k, c['h'] * k
            x = (left + right - w) / 2; y = top + 12
            mp = self.place(name, x, y, k)
            poly = self.subject_block_poly(x, y, w, h, c, min_w=min(540, avail_w - 40), min_h=min(360, max_cut_h), jitter_seed=i + 1)
            E.append(dict(t='brush', id=self.block(f'b{i}_block', poly, color=blk_col, beat_i=i), **{'from': 0, 'to': 8}, ease='out'))
            E.append(self.cutout_el(name, x, y, k, 2))
            sy = max(top + int(avail_h * 0.36), y + h - 24)
            sh = max(360, bot - sy)
            E.append(dict(t='sheet', x=left - 10, y=sy, w=avail_w + 20, h=sh))
            if self.theme.get('preset') != 'bengaluru-re':
                E.append(dict(t='brush', id=self.ink(f'b{i}_scribble', [zigzag(left + 40, sy + sh - 125, left + 220, sy + sh - 135, 6, 20, i + 9)], 1.7, 54), **{'from': 20, 'to': 30}))
            pe = self.prop_el(beat.get('prop'), right - 190, sy + sh - 195, min(190, int(sh * 0.34)), -48, 18)
            if pe:
                E.append(pe)
            circles = self.annotations(i, beat, b, mp, k, c['scale'], default_at=34)
            hl_size = 68 if sh >= 560 else 48
            hl_lh = round(hl_size * 1.1)
            spec = [dict(text=t, at=self.cue(i, cu, 5 + 14 * q)) for q, (t, cu) in enumerate(zip(lines, cues))]
            if spec:
                self.add_typed(b, left + 28, sy + 36, hl_size, 1.08, spec, font='serif', cps=3)
            if rw:
                size = min(60 if sh >= 560 else 46, int((avail_w - 140) / max(1, len(rw) * 0.95)))
                ry = sy + 36 + hl_lh * len(lines) + 18
                at = self.cue(i, beat.get('ransom_cue'), 30)
                rw_w = text_w(rw, size, 'anton') * 1.25
                E.append(dict(t='ransom', text=rw, x=left + 28, y=ry, at=at, size=size,
                              _bbox=[left + 28, ry, left + 28 + rw_w, ry + size * 1.4]))
                uy = ry + size * 1.9
                ul = self.highlight(f'b{i}_underline', [[[left + 28, uy], [left + 28 + min(avail_w - 80, rw_w), uy - 10]]], weight=6.0, reveal=90)
                E.append(dict(t='brush', id=ul, **{'from': at + 10, 'to': at + 20}, ease='outcubic'))
            if src:
                self._add_source_credit(b, src, left + 30, sy + sh - 72, max_chars=36, size=19)
            n = beat.get('note')
            if n:
                ref = n.get('under') or next(iter(circles), None)
                if ref is not None and ref in circles:
                    (cx, cy), rx, ry = circles[ref]
                    nx, ny = cx - 100, cy + ry + 16
                else:
                    nx, ny = left + 30, sy + sh - 190
                self.note(i, beat, b, nx, ny, 50, 42, max_w=avail_w - 120)
            return

        # Landscape / square closer
        k = min(1.0, 1180 / c['w'], 900 / c['h'])
        w, h = c['w'] * k, c['h'] * k
        x = max(60, 650 - w / 2) if w < 1100 else 60
        y = self.H + 30 - h if c.get('touches_bottom') else self.H - h - 70
        mp = self.place(name, x, y, k)
        poly = self.subject_block_poly(x, y, w, h, c, min_w=520, min_h=540, jitter_seed=i + 1)
        E.append(dict(t='brush', id=self.block(f'b{i}_block', poly, color=blk_col, beat_i=i), **{'from': 0, 'to': 8}, ease='out'))
        E.append(self.cutout_el(name, x, y, k, 2))
        E.append(dict(t='sheet', x=self.W - 684, y=96, w=720, h=self.H - 160))
        E.append(dict(t='brush', id=self.ink(f'b{i}_scribble', [zigzag(self.W - 604, 744, self.W - 380, 734, 6, 30, i + 9)], 1.7, 54), **{'from': 20, 'to': 30}))
        pe = self.prop_el(beat.get('prop'), self.W - 280, 640, 260, -62, 18)
        if pe:
            E.append(pe)
        circles = self.annotations(i, beat, b, mp, k, c['scale'], default_at=34)
        spec = [dict(text=t, at=self.cue(i, cu, 5 + 14 * q)) for q, (t, cu) in enumerate(zip(lines, cues))]
        if spec:
            self.add_typed(b, self.W - 620, 214, 96, 1.1, spec, font='serif', cps=3)
        if rw:
            size = min(70, int(590 / max(1, len(rw) * 0.95)))
            ry = 214 + 106 * len(lines) + 40
            at = self.cue(i, beat.get('ransom_cue'), 30)
            rw_w = text_w(rw, size, 'anton') * 1.25
            E.append(dict(t='ransom', text=rw, x=self.W - 620, y=ry, at=at, size=size,
                          _bbox=[self.W - 620, ry, self.W - 620 + rw_w, ry + size * 1.4]))
            uy = ry + size * 2.14
            ul = self.highlight(f'b{i}_underline', [[[self.W - 620, uy], [self.W - 340, uy - 6], [self.W - 620 + min(575, len(rw) * size * 0.95), uy - 14]]], weight=6.5, reveal=90)
            E.append(dict(t='brush', id=ul, **{'from': at + 10, 'to': at + 20}, ease='outcubic'))
        if src:
            self._add_source_credit(b, src, self.W - 618, self.H - 155, max_chars=34, size=20)
        n = beat.get('note')
        if n:
            ref = n.get('under') or next(iter(circles), None)
            if ref is not None and ref in circles:
                (cx, cy), rx, ry = circles[ref]
                nx, ny = cx - 130, cy + ry + 20
            else:
                nx, ny = 600, 900
            self.note(i, beat, b, nx, ny, 60, 42, max_w=520)

    def _add_source_credit(self, b, src, x, y, max_chars=34, size=20):
        words, rows, cur = src.split(), [], ''
        for wd in words:
            if len(cur) + len(wd) + 1 > max_chars and cur:
                rows.append(cur); cur = wd
            else:
                cur = (cur + ' ' + wd).strip()
        rows.append(cur)
        spec = [dict(text=('Source: ' if q == 0 else '') + r, at=14 + 6 * q) for q, r in enumerate(rows[:3])]
        self.add_typed(b, x, y, size, 1.35, spec, font='elite', cps=6, color='source')

    # ---- New beat types: versus, document, timeline, cards

    def beat_versus(self, i, beat, b):
        E = b['elements']
        L, R = beat['left'], beat['right']
        lc, rc = self.cut[L.get('subject') or L.get('image')], self.cut[R.get('subject') or R.get('image')]
        if self.stacked:
            top, bot = self.safe['top'], self.H - self.safe['bottom']
            left, right = self.safe['left'], self.W - self.safe['right']
            avail_h, avail_w = bot - top, right - left
            ny = self.title_column(i, beat, b, left + 8, top + 40, 56 if avail_h >= 1100 else 46, 62, top, max_w=avail_w)
            band_top = ny + 18
            band_bot = bot - (110 if beat.get('note') else 20)
            band_h = max(240, (band_bot - band_top) / 2 - 20)
            mid_y = (band_top + band_bot) / 2
            for idx, (side, cm, sy, col) in enumerate([(L, lc, band_top, L.get('color') or self.ACCENT), (R, rc, mid_y + 18, R.get('color') or self.INK)]):
                sname = side.get('subject') or side.get('image')
                k = min(1.0, (avail_w * 0.56) / cm['w'], band_h / cm['h'])
                w, h = cm['w'] * k, cm['h'] * k
                x = left + 16 if idx == 0 else right - w - 16
                poly = self.subject_block_poly(x, sy, w, h, cm, min_w=min(380, avail_w * 0.5), min_h=min(300, band_h * 0.85), jitter_seed=i * 3 + idx)
                E.append(dict(t='brush', id=self.block(f'b{i}_vblk{idx}', poly, color=col, beat_i=i), **{'from': idx * 8, 'to': idx * 8 + 8}, ease='out'))
                E.append(self.cutout_el(sname, x, sy, k, idx * 8 + 2))
                self.add_tag(b, side['label'], x + 10, sy + h - 44, at=idx * 8 + 6, size=20)
            vs_txt = beat.get('vs_text', 'VS')
            vsize = 64 if avail_h >= 1100 else 50
            vs_w = text_w(vs_txt, vsize, 'anton') * 1.25
            vcx = (left + right) / 2
            E.append(dict(t='ransom', text=vs_txt, x=vcx, y=mid_y - vsize * 0.7, at=10, size=vsize, align='center',
                          _bbox=[vcx - vs_w / 2, mid_y - vsize * 0.7, vcx + vs_w / 2, mid_y + vsize * 0.6]))
            self.note(i, beat, b, left + 20, bot - 96, 48 if avail_h >= 1100 else 42, 26, max_w=avail_w - 40)
            return
        self.title_column(i, beat, b, 960, 72, 60, 68, 42, align='center', max_w=1200)
        for idx, (side, cm, cx, col) in enumerate([(L, lc, 480, L.get('color') or self.ACCENT), (R, rc, 1440, R.get('color') or self.INK)]):
            sname = side.get('subject') or side.get('image')
            k = min(1.0, 620 / cm['w'], 560 / cm['h'])
            w, h = cm['w'] * k, cm['h'] * k
            x, y = cx - w / 2, 560 - h / 2
            poly = self.subject_block_poly(x, y, w, h, cm, min_w=460, min_h=420, jitter_seed=i * 3 + idx)
            E.append(dict(t='brush', id=self.block(f'b{i}_vblk{idx}', poly, color=col, beat_i=i), **{'from': idx * 8, 'to': idx * 8 + 8}, ease='out'))
            E.append(self.cutout_el(sname, x, y, k, idx * 8 + 2))
            self.add_tag(b, side['label'], cx - 120, y + h + 16, at=idx * 8 + 6, size=24)
        vs_txt = beat.get('vs_text', 'VS')
        vs_w = text_w(vs_txt, 76, 'anton') * 1.25
        E.append(dict(t='ransom', text=vs_txt, x=960, y=450, at=10, size=76, align='center',
                      _bbox=[960 - vs_w / 2, 450, 960 + vs_w / 2, 550]))
        self.note(i, beat, b, 760, 910, 56, 26)

    def beat_document(self, i, beat, b):
        E = b['elements']
        top, bot = self.safe['top'], self.H - self.safe['bottom']
        left, right = self.safe['left'], self.W - self.safe['right']
        avail_h, avail_w = bot - top, right - left
        sx = (left + 10) if self.stacked else 220
        sy = (top + 16) if self.stacked else 110
        sw = (avail_w - 20) if self.stacked else (self.W - 440)
        sh = (avail_h - 32) if self.stacked else (self.H - 220)
        E.append(dict(t='sheet', x=sx, y=sy, w=sw, h=sh, color='paper'))
        if beat.get('fig'):
            self.add_tag(b, beat['fig'], sx + 44, sy + 34, at=4, size=20 if self.stacked else 24)
        headline = beat.get('headline') or beat.get('title')
        cy = sy + (92 if beat.get('fig') else 44)
        if headline:
            hl = [headline] if isinstance(headline, str) else headline
            hsz = 44 if self.stacked else 54
            self.add_typed(b, sx + 44, cy, hsz, 1.1, [dict(text=t, at=6 + 10 * q) for q, t in enumerate(hl)], font='serifBold')
            cy += len(hl) * round(hsz * 1.15) + 22
        quote = beat.get('quote') or beat.get('body') or ''
        footer_h = 190 if beat.get('note') else 110
        max_body_h = max(120, (sy + sh - footer_h) - cy)
        qsize = 38 if self.stacked else 44
        lines = []
        while qsize >= 24:
            max_c = max(18, int((sw - 96) / (qsize * 0.56)))
            words = quote.split(); lines = []; cur = ''
            for wd in words:
                if len(cur) + len(wd) + 1 > max_c and cur:
                    lines.append(cur); cur = wd
                else:
                    cur = (cur + ' ' + wd).strip()
            if cur:
                lines.append(cur)
            if len(lines) * qsize * 1.38 <= max_body_h:
                break
            qsize -= 4
        dur = max(30, b['end'] - b['start'])
        hl_targets = [w.lower() for w in beat.get('highlight_words', [])]
        # Pace typing so the quote finishes cleanly within the first 60% of the beat
        max_chars = max((len(ln) for ln in lines), default=1)
        cps = max(4, math.ceil(max_chars / max(4, (dur * 0.45) / max(1, len(lines)))))
        line_step = max(2, int((dur * 0.40) / max(1, len(lines))))
        # Draw highlight swipes BEFORE text so dark ink stays crisp on top
        for q, ln in enumerate(lines):
            if not hl_targets or any(hw in ln.lower() for hw in hl_targets):
                lw = text_w(ln, qsize, 'serif')
                ly = cy + q * qsize * 1.38 + qsize * 0.68
                hid = self.highlight(f'b{i}_doc_hl{q}', [[[sx + 40, ly], [sx + 40 + lw, ly - 4]]], weight=9.0, reveal=110)
                t0 = min(dur - 16, 10 + line_step * q)
                E.append(dict(t='brush', id=hid, **{'from': t0, 'to': t0 + 8}, ease='out'))
        spec = [dict(text=ln, at=6 + line_step * q) for q, ln in enumerate(lines)]
        self.add_typed(b, sx + 44, cy, qsize, 1.38, spec, font='serif', cps=cps)
        if beat.get('source_label'):
            self._add_source_credit(b, beat['source_label'], sx + 44, sy + sh - 66, max_chars=36, size=20)
        pe = self.prop_el(beat.get('prop'), sx + sw - 200, sy + sh - 200, min(200, int(sh * 0.25)), -18, 12)
        if pe:
            E.append(pe)
        self.note(i, beat, b, sx + 44, sy + sh - 155, 48 if self.stacked else 52, min(28, int(dur * 0.45)), max_w=sw - 240)

    def _wrap(self, text, max_c):
        words, out, cur = text.split(), [], ''
        for w in words:
            if len(cur) + len(w) + 1 > max_c and cur:
                out.append(cur); cur = w
            else:
                cur = (cur + ' ' + w).strip()
        if cur:
            out.append(cur)
        return out

    def beat_timeline(self, i, beat, b):
        E = b['elements']
        events = beat['events']
        n = len(events)
        if self.stacked:
            top, bot = self.safe['top'], self.H - self.safe['bottom']
            left, right = self.safe['left'], self.W - self.safe['right']
            avail_w = right - left
            ny = self.title_column(i, beat, b, left + 8, top + 30, 52, 58, top, max_w=avail_w)
            x_sp = left + 60
            y0, y1 = ny + 54, bot - 85
            lid = self.ink(f'b{i}_spine', [[[x_sp, y0], [x_sp, y1]]], weight=2.4, reveal=50)
            E.append(dict(t='brush', id=lid, **{'from': 4, 'to': 18}))
            dots = []
            lbl_size = min(36, max(24, int((y1 - y0) / max(n, 2) * 0.26)))
            max_c = max(16, int((avail_w - 110) / (lbl_size * 0.56)))
            for q, ev in enumerate(events):
                ey = y0 + (y1 - y0) * q / max(1, n - 1)
                at = self.cue(i, ev.get('cue'), 10 + 18 * q)
                dots.append([x_sp, ey])
                self.add_tag(b, str(ev['year']), x_sp + 36, ey - 26, at=at, size=20, rot=-1)
                lns = self._wrap(ev['label'], max_c)[:2]
                self.add_typed(b, x_sp + 40, ey + 24, lbl_size, 1.12, [dict(text=t, at=at + 5 + 4 * k) for k, t in enumerate(lns)], font='serif')
            E.append(dict(t='dots', pts=dots, at=10, r=9, every=12))
        else:
            self.title_column(i, beat, b, 120, 120, 64, 72, 66, max_w=1200)
            y_sp = 560; x0, x1 = 310, self.W - 310
            lid = self.ink(f'b{i}_spine', [[[x0, y_sp], [x1, y_sp]]], weight=2.4, reveal=50)
            E.append(dict(t='brush', id=lid, **{'from': 4, 'to': 18}))
            dots = []
            slot_w = (x1 - x0) / max(n - 1, 1)
            lbl_size = min(34, max(24, int(slot_w * 0.14)))
            max_c = max(14, int(slot_w / (lbl_size * 0.58)))
            for q, ev in enumerate(events):
                ex = x0 + (x1 - x0) * q / max(1, n - 1)
                at = self.cue(i, ev.get('cue'), 10 + 18 * q)
                dots.append([ex, y_sp])
                self.add_tag(b, str(ev['year']), ex - 45, y_sp - 80, at=at, size=24, rot=-2)
                lns = self._wrap(ev['label'], max_c)[:2]
                self.add_typed(b, ex, y_sp + 36, lbl_size, 1.15, [dict(text=t, at=at + 5 + 4 * k) for k, t in enumerate(lns)], font='serif', align='center')
            E.append(dict(t='dots', pts=dots, at=10, r=10, every=12))

    def beat_cards(self, i, beat, b):
        E = b['elements']
        cards = beat['cards'][:4]
        items = []
        if self.stacked:
            top, bot = self.safe['top'], self.H - self.safe['bottom']
            left, right = self.safe['left'], self.W - self.safe['right']
            avail_w = right - left
            ny = self.title_column(i, beat, b, left + 8, top + 20, 52 if bot - top >= 1100 else 44, 58, top, max_w=avail_w)
            gap = 24
            cw = int((avail_w - gap) / 2)
            ch = min(420, max(220, int((bot - ny - 54 - gap) / 2)))
            gx0, gy0 = left, ny + 28
        else:
            ny = self.title_column(i, beat, b, 120, 110, 60, 68, 56, max_w=1100)
            cw, ch = 760, 320
            gx0, gy0 = 140, ny + 36
            gap = 40
        for q, cd in enumerate(cards):
            col, row = q % 2, q // 2
            cx = gx0 + col * (cw + gap)
            cy = gy0 + row * (ch + gap)
            at = self.cue(i, cd.get('cue'), 6 + 10 * q)
            items.append({'x': cx, 'y': cy, 'w': cw, 'h': ch, 'at': at, 'rot': (-1.5, 1.8, 1.2, -1.6)[q],
                          'fig': cd.get('fig', ''), 'title': cd.get('title', ''), 'body': cd.get('body', ''), 'stat': cd.get('stat', '')})
        E.append(dict(t='cards', items=items))

    def beat_doc_title(self, i, beat, b):
        b['dots'] = False
        b['doc_title'] = {
            'archetype': beat.get('archetype', 'investigation_thread'),
            'topTag': beat.get('top_tag', 'THE'),
            'heroWord': beat.get('hero_word', 'UNTOLD'),
            'highlightWord': beat.get('highlight_word', 'STORY'),
            'badgeText': beat.get('badge_text', 'A DOCUMENTARY SERIES'),
        }


def build_scene(sb, cutouts, timing):
    w_val = validate_storyboard(sb, cutouts)
    sc = Scene(sb, cutouts, timing)
    scene = sc.build()
    return scene, w_val + sc.warn

#!/usr/bin/env python3
"""Prepare and cleanly isolate HD full-color cutouts for acrenkey-day0-hni-9x16."""

from pathlib import Path
from PIL import Image, ImageChops, ImageFilter, ImageEnhance
import numpy as np

ROOT = Path(__file__).resolve().parent
WS = ROOT.parent
OUT = ROOT / "assets" / "img"
OUT.mkdir(parents=True, exist_ok=True)


def extract_diff_cutout(scene_name: str, out_name: str, y0: int = 560, y1: int = 1130, x0: int = 235, x1: int = 845, upscale: float = 1.6, diff_thresh: float = 24.0):
    """Extract solid, clean foreground paper collage cluster added on top of Scene 10_Base.png."""
    import cv2

    base = Image.open(WS / "day1_scenes" / "Scene 10_Base.png").convert("RGB")
    fg = Image.open(WS / "day1_scenes" / scene_name).convert("RGB")

    b_arr = np.array(base, dtype=np.float32)[y0:y1, x0:x1]
    f_arr = np.array(fg, dtype=np.float32)[y0:y1, x0:x1]

    diff = np.sqrt(((f_arr - b_arr) ** 2).sum(axis=2))
    core = ((diff > diff_thresh).astype(np.uint8)) * 255
    k7 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    core = cv2.morphologyEx(core, cv2.MORPH_CLOSE, k7)

    # Fill interior holes using border floodfill from all 4 corners
    inv = 255 - core
    h_m, w_m = inv.shape
    ff_mask = np.zeros((h_m + 2, w_m + 2), np.uint8)
    inv_filled = inv.copy()
    for sx, sy in [(0, 0), (w_m - 1, 0), (0, h_m - 1), (w_m - 1, h_m - 1)]:
        if inv_filled[sy, sx] == 255:
            cv2.floodFill(inv_filled, ff_mask, (sx, sy), 128)
    core[inv_filled == 255] = 255

    # Keep only major central components (removes stray halftone dots / specks)
    n_labels, labels, stats, _ = cv2.connectedComponentsWithStats((core > 0).astype(np.uint8), connectivity=8)
    keep = np.zeros(core.shape, dtype=bool)
    for idx in range(1, n_labels):
        if stats[idx, cv2.CC_STAT_AREA] >= 4500:
            keep |= (labels == idx)

    k_dil = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))
    near = cv2.dilate(keep.astype(np.uint8), k_dil) > 0
    alpha = np.where(keep, 1.0, np.where(near, np.clip((diff - 14.0) / 20.0, 0.0, 0.72), 0.0))

    alpha_img = Image.fromarray((alpha * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(1.8))

    a_np = np.array(alpha_img)
    ys, xs = np.where(a_np > 14)
    if len(xs) == 0:
        raise RuntimeError(f"Empty extraction for {scene_name}")
    pad = 12
    cx0, cy0 = max(0, xs.min() - pad), max(0, ys.min() - pad)
    cx1, cy1 = min(f_arr.shape[1], xs.max() + pad), min(f_arr.shape[0], ys.max() + pad)

    crop_rgb = Image.fromarray(f_arr[cy0:cy1, cx0:cx1].astype(np.uint8), mode="RGB")
    crop_a = alpha_img.crop((cx0, cy0, cx1, cy1))
    rgba = crop_rgb.convert("RGBA")
    rgba.putalpha(crop_a)

    if upscale and upscale != 1.0:
        nw, nh = int(rgba.width * upscale), int(rgba.height * upscale)
        rgba = rgba.resize((nw, nh), Image.Resampling.LANCZOS)
        r, g, b, a = rgba.split()
        rgb = Image.merge("RGB", (r, g, b)).filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=3))
        rgba = Image.merge("RGBA", (*rgb.split(), a))

    rgba.save(OUT / out_name)
    print(f"Saved {out_name}: {rgba.size}")


def extract_skyline():
    """Extract colorful Bengaluru Vidhana Soudha & Metro horizon panorama from Scene 1.png."""
    fg = Image.open(WS / "day1_scenes" / "Scene 1.png").convert("RGBA")
    # Inner artwork skyline occupies x=200..879, y=1265..1544
    crop = fg.crop((200, 1255, 879, 1545))
    w, h = crop.size
    # Build smooth vertical top-sky feather (y 0..65 ramps 0->255) & soft side edge feather (6px)
    mask_y = np.ones((h, w), dtype=np.float32)
    mask_y[:75, :] = np.linspace(0.0, 1.0, 75)[:, None]
    mask_y[-8:, :] = np.linspace(1.0, 0.0, 8)[:, None]
    mask_y[:, :6] *= np.linspace(0.0, 1.0, 6)[None, :]
    mask_y[:, -6:] *= np.linspace(1.0, 0.0, 6)[None, :]

    r, g, b, a = crop.split()
    new_a = Image.fromarray((np.array(a, dtype=np.float32) * mask_y).clip(0, 255).astype(np.uint8), mode="L")
    crop = Image.merge("RGBA", (r, g, b, new_a))
    # Upscale 1.65x for clean full-width 1120px skyline strip
    crop = crop.resize((int(w * 1.65), int(h * 1.65)), Image.Resampling.LANCZOS)
    crop.save(OUT / "bengaluru_skyline.png")
    print(f"Saved bengaluru_skyline.png: {crop.size}")


def trim_and_copy(src_rel: str, out_name: str, x_slice=None):
    im = Image.open(WS / src_rel).convert("RGBA")
    if x_slice:
        w, h = im.size
        im = im.crop((int(w * x_slice[0]), 0, int(w * x_slice[1]), h))
    a = np.array(im)[:, :, 3]
    ys, xs = np.where(a > 12)
    if len(xs):
        pad = 8
        im = im.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), min(im.width, xs.max() + pad), min(im.height, ys.max() + pad)))
    im.save(OUT / out_name)
    print(f"Saved {out_name}: {im.size}")


def build_closer_tabletop():
    """Softly vignette closer_keys_model.jpg (1024x1024) around hero architectural house, brass key & wax-sealed letter."""
    im = Image.open(WS / "acrenkey-day0-9x16/raw/closer_keys_model.jpg").convert("RGBA")
    # Crop tighter onto objects (avoid excess empty beige top/bottom)
    im = im.crop((70, 150, 954, 880))  # 884 x 730
    w, h = im.size
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w / 2.0) / (w * 0.48)
    ny = (yy - h * 0.52) / (h * 0.46)
    dist = np.sqrt(nx * nx + ny * ny)
    alpha = np.clip((1.04 - dist) / 0.20, 0.0, 1.0)
    im.putalpha(Image.fromarray((alpha * 255).astype(np.uint8), mode="L"))
    im = im.resize((1120, int(h * 1120 / w)), Image.Resampling.LANCZOS)
    im.save(OUT / "closer_keys_table.png")
    print(f"Saved closer_keys_table.png: {im.size}")


def build_card_plate(src_rel: str, out_name: str):
    """Save clean color editorial texture plates into assets/img/."""
    im = Image.open(WS / src_rel).convert("RGB")
    im.save(OUT / out_name, quality=95)
    print(f"Saved {out_name}: {im.size}")


if __name__ == "__main__":
    extract_skyline()
    extract_diff_cutout("Scene 1.png", "map_islands.png", y0=580, y1=1085, x0=286, x1=814, diff_thresh=24.0)
    extract_diff_cutout("Scene 2.png", "iso_residence.png", y0=560, y1=1085, x0=288, x1=818, diff_thresh=27.0)
    extract_diff_cutout("Scene 3.png", "water_tanker_risk.png", y0=560, y1=1085, x0=282, x1=830, diff_thresh=25.0)
    extract_diff_cutout("Scene 4.png", "luxury_towers.png", y0=530, y1=1090, x0=282, x1=842, diff_thresh=25.0)
    extract_diff_cutout("Scene 5.png", "metro_viaduct.png", y0=560, y1=1085, x0=280, x1=825, diff_thresh=25.0)
    extract_diff_cutout("Scene 6.png", "dual_floorplans.png", y0=550, y1=1085, x0=294, x1=806, diff_thresh=27.0)
    extract_diff_cutout("Scene 8.png", "tabebuia_blocks.png", y0=540, y1=1090, x0=282, x1=828, diff_thresh=25.0)
    extract_diff_cutout("Scene 11.png", "legal_folio.png", y0=505, y1=1085, x0=260, x1=838, diff_thresh=23.0)

    trim_and_copy("assets/samples_contextual/AK-IMG-0923_cutout.png", "legal_wax_dossier.png", x_slice=(0.0, 0.49))
    trim_and_copy("assets/samples_contextual/AK-IMG-0923_cutout.png", "ribbon_register.png", x_slice=(0.515, 1.0))
    trim_and_copy("assets/samples_contextual/AK-IMG-1104_cutout.png", "metro_corridor_3d.png")
    trim_and_copy("assets/pilot_v2_recraft/AK-IMG-0103_cutout.png", "concierge_lobby.png")
    trim_and_copy("assets/pilot_v2_recraft/AK-IMG-1437_cutout.png", "structural_cutaway.png")
    trim_and_copy("assets/pilot/AK-IMG-1201_cutout.png", "deco_frame.png")
    trim_and_copy("acrenkey-explainer-9x16/public/img/site_masterplan.png", "site_masterplan.png")
    trim_and_copy("acrenkey-explainer-9x16/public/img/floorplan_tower.png", "floorplan_tower.png")
    trim_and_copy("acrenkey-explainer-9x16/public/img/diligence_meeting.png", "diligence_meeting.png")

    build_closer_tabletop()
    build_card_plate("assets/recraft_batch/AK-IMG-0052.png", "zoning_parcels_bg.png")
    build_card_plate("assets/recraft_batch/AK-IMG-0048.png", "arch_strips_bg.png")
    build_card_plate("assets/recraft_batch/AK-IMG-0054.png", "contour_curves_bg.png")

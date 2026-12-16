import json
import os
import numpy as np
from PIL import Image

W, H = 864, 1152
PAD = 4

fx_im = Image.open('assets/anime_expr_fx.png').convert('RGBA')
ang_im = Image.open('assets/angry_expr_parts.png').convert('RGBA')
mouth_im = Image.open('assets/angry_mouth_part.png').convert('RGBA')

# Crop clean sprites
blush_L_crop = fx_im.crop((91, 105, 430, 420))
blush_R_crop = fx_im.crop((592, 104, 932, 420))
vein_crop = fx_im.crop((563, 759, 744, 942))

cheek_R_crop = ang_im.crop((140, 558, 433, 857))
cheek_L_crop = ang_im.crop((590, 560, 884, 857))

# Auto-crop angry_mouth_part.png
m_arr = np.array(mouth_im)
mys, mxs = np.where(m_arr[:, :, 3] > 6)
angry_mouth_crop = mouth_im.crop((int(mxs.min()) - 2, int(mys.min()) - 2, int(mxs.max()) + 3, int(mys.max()) + 3))

MODELS = [
    ('silver_crown', 'assets/silver_crown_model'),
    ('pink_demon', 'assets/model'),
    ('blue_rose', 'assets/blue_rose_model'),
    ('cyber_diva', 'assets/cyber_diva_model'),
    ('neon_candy', 'assets/neon_candy_model'),
]

NEW_IDS = {'shy_blush', 'angry_cheek_puff', 'angry_brow_R', 'angry_brow_L', 'angry_vein', 'angry_mouth'}

def save_cropped_part(canvas_im, out_path):
    arr = np.array(canvas_im)
    ys, xs = np.where(arr[:, :, 3] > 6)
    if len(xs) == 0:
        raise RuntimeError(f"Empty part: {out_path}")
    x0 = max(0, int(xs.min()) - PAD)
    y0 = max(0, int(ys.min()) - PAD)
    x1 = min(W, int(xs.max()) + 1 + PAD)
    y1 = min(H, int(ys.max()) + 1 + PAD)
    cropped = canvas_im.crop((x0, y0, x1, y1))
    cropped.save(out_path)
    return {'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0}

def paste_centered(canvas, sprite, cx, cy, tw, th):
    res = sprite.resize((max(4, int(round(tw))), max(4, int(round(th)))), Image.Resampling.LANCZOS)
    px = int(round(cx - res.width / 2))
    py = int(round(cy - res.height / 2))
    canvas.alpha_composite(res, (px, py))

for name, model_dir in MODELS:
    rig_path = os.path.join(model_dir, 'rig.json')
    parts_dir = os.path.join(model_dir, 'parts')
    with open(rig_path, 'r', encoding='utf-8') as f:
        rig = json.load(f)

    base_parts = [p for p in rig['parts'] if p['id'] not in NEW_IDS]
    pmap = {p['id']: p for p in base_parts}

    # Remove old angry_brow PNGs if present
    for old_f in ('angry_brow_R.png', 'angry_brow_L.png'):
        op = os.path.join(parts_dir, old_f)
        if os.path.exists(op):
            os.remove(op)

    fb = pmap['face_base']['bounds']
    er = pmap['eye_R_sclera']['bounds']
    el = pmap['eye_L_sclera']['bounds']
    mc = pmap['mouth_closed']['bounds']

    # 1. shy_blush
    blush_canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cheek_y = (er['y'] + er['h']) + (mc['y'] - (er['y'] + er['h'])) * 0.42
    rcx = er['x'] + er['w'] * 0.42
    lcx = el['x'] + el['w'] * 0.58
    bw = er['w'] * 0.88
    bh = bw * (blush_L_crop.height / blush_L_crop.width)
    paste_centered(blush_canvas, blush_L_crop, rcx, cheek_y, bw, bh)
    paste_centered(blush_canvas, blush_R_crop, lcx, cheek_y, bw, bh)
    blush_bounds = save_cropped_part(blush_canvas, os.path.join(parts_dir, 'shy_blush.png'))

    # 2. angry_cheek_puff
    puff_canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    puff_y = mc['y'] + mc['h'] * 0.35
    puff_w = fb['w'] * 0.38
    puff_h = puff_w * (cheek_R_crop.height / cheek_R_crop.width)
    paste_centered(puff_canvas, cheek_R_crop, fb['x'] + fb['w'] * 0.21, puff_y, puff_w, puff_h)
    paste_centered(puff_canvas, cheek_L_crop, fb['x'] + fb['w'] * 0.79, puff_y, puff_w, puff_h)
    puff_bounds = save_cropped_part(puff_canvas, os.path.join(parts_dir, 'angry_cheek_puff.png'))

    # 3. angry_mouth (reference pouty puffed-cheek mouth)
    am_canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    am_w = max(mc['w'] * 0.92, fb['w'] * 0.25)
    am_h = am_w * (angry_mouth_crop.height / angry_mouth_crop.width)
    paste_centered(am_canvas, angry_mouth_crop, mc['x'] + mc['w'] * 0.54, mc['y'] + mc['h'] * 0.48, am_w, am_h)
    am_bounds = save_cropped_part(am_canvas, os.path.join(parts_dir, 'angry_mouth.png'))

    # 4. angry_vein
    vein_canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    vein_sz = fb['w'] * 0.25
    paste_centered(vein_canvas, vein_crop, fb['x'] + fb['w'] * 0.92, fb['y'] + fb['h'] * 0.22, vein_sz, vein_sz)
    vein_bounds = save_cropped_part(vein_canvas, os.path.join(parts_dir, 'angry_vein.png'))

    fb_z = pmap['face_base']['zIndex']
    mc_z = pmap['mouth_closed']['zIndex']
    hb_z = pmap['hair_bangs']['zIndex']

    new_entries = [
        {'id': 'shy_blush', 'file': 'parts/shy_blush.png', 'zIndex': fb_z + 0.2, 'bounds': blush_bounds, 'meshCols': 14, 'meshRows': 8},
        {'id': 'angry_cheek_puff', 'file': 'parts/angry_cheek_puff.png', 'zIndex': fb_z + 0.4, 'bounds': puff_bounds, 'meshCols': 14, 'meshRows': 10},
        {'id': 'angry_mouth', 'file': 'parts/angry_mouth.png', 'zIndex': mc_z + 0.1, 'bounds': am_bounds, 'meshCols': 10, 'meshRows': 6},
        {'id': 'angry_vein', 'file': 'parts/angry_vein.png', 'zIndex': hb_z + 0.5, 'bounds': vein_bounds, 'meshCols': 8, 'meshRows': 8},
    ]
    all_parts = sorted(base_parts + new_entries, key=lambda p: p['zIndex'])
    for i, p in enumerate(all_parts):
        p['zIndex'] = i
    rig['parts'] = all_parts
    with open(rig_path, 'w', encoding='utf-8') as f:
        json.dump(rig, f, indent=2, ensure_ascii=False)
    print(f"{name}: updated layers (kept original brows, added angry_mouth; total {len(all_parts)} parts)")

import json
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 864, 1152
PAD = 8

TOOL_GEN = "../../user_uploaded_files/ttl=63d/tool_generated"
OUT_MODEL = "assets/blue_rose_model"
OUT_PARTS = os.path.join(OUT_MODEL, "parts")
os.makedirs(OUT_PARTS, exist_ok=True)
INTERMEDIATE_DIR = "../../artifacts/file_generation/ttl=63d/intermediate"
os.makedirs(INTERMEDIATE_DIR, exist_ok=True)

SHEETS = {
    "master": f"{TOOL_GEN}/watermarked_img_8437492128390076947.png",
    "back_hair": f"{TOOL_GEN}/watermarked_img_13162166478534451513.png",
    "back_acc": f"{TOOL_GEN}/watermarked_img_2013270936350310674.png",
    "arms": f"{TOOL_GEN}/watermarked_img_15478524153301213506.png",
    "arms_wave": f"{TOOL_GEN}/watermarked_img_17027869251364044115.png",
    "skirt_back": f"{TOOL_GEN}/watermarked_img_9476395924875143293.png",
    "skirt_front": f"{TOOL_GEN}/watermarked_img_1083102256904711096.png",
    "body_inner": f"{TOOL_GEN}/watermarked_img_3161253604235626733.png",
    "bodice": f"{TOOL_GEN}/watermarked_img_1845970590450116926.png",
    "accessories": f"{TOOL_GEN}/watermarked_img_10339580081469170123.png",
    "face_base": f"{TOOL_GEN}/watermarked_img_12458082289918440091.png",
    "hair_side": f"{TOOL_GEN}/watermarked_img_16867666287448011343.png",
    "hair_bangs": f"{TOOL_GEN}/watermarked_img_9780933929498245898.png",
    "happy_face": f"{TOOL_GEN}/watermarked_img_6062697972742778807.png",
}


def load_required_rgba(path):
    with open(path, "rb") as f:
        sig = f.read(8)
    assert sig == b"\x89PNG\r\n\x1a\n", f"{path} is not a PNG!"
    im = Image.open(path)
    assert im.mode == "RGBA", f"{path} is {im.mode}, expected RGBA"
    assert im.size == (W, H), f"{path} size {im.size} != {(W, H)}"
    arr = np.array(im)
    assert arr[0, 0, 3] == 0 and arr[0, -1, 3] == 0, f"{path} exterior not transparent"
    return arr


imgs = {k: load_required_rgba(v) for k, v in SHEETS.items()}


def new_canvas():
    return np.zeros((H, W, 4), dtype=np.uint8)


def mask_region(arr, x0, y0, x1, y1):
    out = new_canvas()
    out[y0:y1, x0:x1] = arr[y0:y1, x0:x1]
    return out


def place_scaled_part(src_arr, box, target_cx, target_cy, sc):
    crop = Image.fromarray(src_arr[box[1]:box[3], box[0]:box[2]])
    nw = max(2, int(round(crop.width * sc)))
    nh = max(2, int(round(crop.height * sc)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(resized, (int(round(target_cx - nw / 2)), int(round(target_cy - nh / 2))), resized)
    return np.array(canvas)


def transform_canvas(arr, scale, src_cx, src_cy, dst_cx, dst_cy):
    ys, xs = np.where(arr[:, :, 3] > 5)
    if len(xs) == 0:
        return new_canvas()
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    crop = Image.fromarray(arr[y0:y1, x0:x1])
    nw = max(2, int(round(crop.width * scale)))
    nh = max(2, int(round(crop.height * scale)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    dx = (src_cx - x0) * scale
    dy = (src_cy - y0) * scale
    paste_x = int(round(dst_cx - dx))
    paste_y = int(round(dst_cy - dy))
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(resized, (paste_x, paste_y), resized)
    return np.array(canvas)


def bbox_of(arr, x0, y0, x1, y1):
    sub = arr[y0:y1, x0:x1, 3]
    ys, xs = np.where(sub > 20)
    return x0 + int(xs.min()), y0 + int(ys.min()), x0 + int(xs.max()) + 1, y0 + int(ys.max()) + 1


parts_canvas = {}

# 1. back_hair
parts_canvas["back_hair"] = imgs["back_hair"].copy()

# 2. cat_tail† (y > 600, x < 432) & back_bow (y <= 680, excluding tail)
ba = imgs["back_acc"]
# On back_acc, bow is roughly y=430..675, tail is y=580..910 & x=240..445
tail_mask = (np.arange(H)[:, None] >= 580) & (np.arange(W)[None, :] < 445) & (ba[:, :, 3] > 5)
# Exclude the left ribbon tail of back_bow (which is further left or higher; let's separate cleanly by x/y)
# Actually let's check connected components or simple region: in back_acc, tail starts around x=425, y=580 and goes down-left
# Let's inspect back_acc or separate by checking bow ribbon vs tail
parts_canvas["cat_tail"] = mask_region(ba, 270, 580, 445, 910)
bow_arr = ba.copy()
bow_arr[580:910, 340:445] = 0
parts_canvas["back_bow"] = bow_arr

# 3. arms (arm_R left half, arm_L right half)
parts_canvas["arm_R"] = mask_region(imgs["arms"], 0, 0, 432, H)
parts_canvas["arm_L"] = mask_region(imgs["arms"], 432, 0, W, H)

# 4. skirt_back & skirt_front
parts_canvas["skirt_back"] = imgs["skirt_back"].copy()
parts_canvas["skirt_front"] = imgs["skirt_front"].copy()

# 5. body_inner: extend neck +24px upward into jawline & trim upper-arm edges so nothing peeks around bodice/sleeves
body_im = Image.fromarray(imgs["body_inner"])
draw_b = ImageDraw.Draw(body_im)
neck_col = tuple(int(c) for c in imgs["body_inner"][255, 432, :3])
draw_b.polygon([(416, 256), (419, 222), (445, 222), (448, 256)], fill=neck_col + (255,))
body_im = Image.alpha_composite(body_im, Image.fromarray(imgs["body_inner"]))
bi_arr = np.array(body_im)
# Trim outer shoulder/arm stubs (y=265..385) so they sit cleanly behind puff sleeves & bodice
for y in range(265, 395):
    bi_arr[y, :378, 3] = 0
    bi_arr[y, 486:, 3] = 0
parts_canvas["body_inner"] = bi_arr

# 6. neck_shadow: soft crescent under chin
ns_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(ns_im).ellipse((406, 236, 458, 266), fill=(165, 122, 128, 105))
ns_im = ns_im.filter(ImageFilter.GaussianBlur(4))
parts_canvas["neck_shadow"] = np.array(ns_im)

# 7. bodice: align to master waist (y=446)
bod_ys, bod_xs = np.where(imgs["bodice"][:, :, 3] > 20)
bod_bot = int(bod_ys.max())
parts_canvas["bodice"] = transform_canvas(imgs["bodice"], 0.92, 432, bod_bot, 432, 448)

# 8. neck_choker, cat_ear_R, cat_ear_L, hair_bow_R, hair_bow_L from accessories
acc = imgs["accessories"]
parts_canvas["neck_choker"] = mask_region(acc, 395, 240, 470, 275)
parts_canvas["cat_ear_R"] = mask_region(acc, 320, 40, 432, 140)
parts_canvas["cat_ear_L"] = mask_region(acc, 432, 40, 544, 140)
parts_canvas["hair_bow_R"] = mask_region(acc, 320, 125, 432, 210)
parts_canvas["hair_bow_L"] = mask_region(acc, 432, 125, 544, 210)

# 9. face_base: scale face_base_clean (189x248, chin=333) to match master face (chin=248, cheek width ~100px -> scale=0.56)
fb = imgs["face_base"]
fb_ys, fb_xs = np.where(fb[:, :, 3] > 20)
fb_chin = int(fb_ys.max())
parts_canvas["face_base"] = transform_canvas(fb, 0.56, 432, fb_chin, 432, 248)

# 10. hair_side_R, hair_side_L, hair_bangs
parts_canvas["hair_side_R"] = mask_region(imgs["hair_side"], 0, 0, 432, H)
parts_canvas["hair_side_L"] = mask_region(imgs["hair_side"], 432, 0, W, H)
parts_canvas["hair_bangs"] = imgs["hair_bangs"].copy()

# 11. Facial micro-layers (master eye centers: R=(397, 180), L=(467, 180), nose=(432, 206), mouth=(432, 224))
m = imgs["master"]
fb_aligned = parts_canvas["face_base"]

# Nose (subtle anime dot/tick at 432, 206)
nose_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(nose_im).line([(432, 203), (431, 207)], fill=(138, 92, 92, 230), width=2)
parts_canvas["nose"] = np.array(nose_im)

# Mouth closed (gentle smile from master around x=418..446, y=218..230)
mc_c = new_canvas()
mc_sub = m[218:231, 418:446]
mc_dark = (mc_sub[:, :, 3] > 100) & (mc_sub[:, :, 0] < 200) & (mc_sub[:, :, 1] < 170)
mc_c[218:231, 418:446, :3] = mc_sub[:, :, :3]
mc_c[218:231, 418:446, 3] = np.where(mc_dark, 255, 0)
if mc_dark.sum() < 5:
    mc_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(mc_im).arc((421, 218, 443, 227), start=15, end=165, fill=(116, 69, 73, 240), width=2)
    mc_c = np.array(mc_im)
parts_canvas["mouth_closed"] = mc_c

# Mouth pout (small O/U shape centered at 432, 225)
pout_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(pout_im).ellipse((427, 221, 437, 230), fill=(225, 125, 140, 235), outline=(92, 52, 58, 255), width=2)
parts_canvas["mouth_pout"] = np.array(pout_im)

# Extract happy_face closed eyes, brows, and open mouth
hf = imgs["happy_face"]
h_er = bbox_of(hf, 40, 410, 380, 580)
h_el = bbox_of(hf, 480, 410, 820, 580)
h_eye_dist = ((h_el[0] + h_el[2]) / 2) - ((h_er[0] + h_er[2]) / 2)
h_scale = 70.0 / h_eye_dist  # master eye-to-eye distance ~70px (397 to 467)

parts_canvas["eye_R_closed"] = place_scaled_part(hf, h_er, 397, 180, h_scale)
parts_canvas["eye_L_closed"] = place_scaled_part(hf, h_el, 467, 180, h_scale)

h_br = bbox_of(hf, 40, 290, 380, 400)
h_bl = bbox_of(hf, 480, 290, 820, 400)
parts_canvas["brow_R"] = place_scaled_part(hf, h_br, 397, 158, h_scale)
parts_canvas["brow_L"] = place_scaled_part(hf, h_bl, 467, 158, h_scale)

h_mo = bbox_of(hf, 280, 680, 580, 910)
mouth_scaled = place_scaled_part(hf, h_mo, 432, 225, h_scale * 0.85)
mr, mg, mb, ma = mouth_scaled[:, :, 0].astype(int), mouth_scaled[:, :, 1].astype(int), mouth_scaled[:, :, 2].astype(int), mouth_scaled[:, :, 3]
teeth_mask = (ma > 30) & (mr > 205) & (mg > 195) & (mb > 195)
tongue_mask = (ma > 30) & (mr > 170) & (mr - mb > 25) & (~teeth_mask)
lip_mask = (ma > 30) & (mr < 115) & (mg < 85) & (mb < 85)
cav_mask = ma > 30

parts_canvas["mouth_cavity"] = np.where(cav_mask[:, :, None], np.array([115, 42, 54, 255], dtype=np.uint8), 0).astype(np.uint8)
parts_canvas["mouth_cavity"][:, :, 3] = np.where(cav_mask, ma, 0)
parts_canvas["mouth_tongue"] = np.where(tongue_mask[:, :, None], mouth_scaled, 0).astype(np.uint8)
parts_canvas["mouth_teeth"] = np.where(teeth_mask[:, :, None], mouth_scaled, 0).astype(np.uint8)
parts_canvas["mouth_lip_open"] = np.where(lip_mask[:, :, None], mouth_scaled, 0).astype(np.uint8)

# Eyes: sky-blue/cerulean iris + sclera + highlights + starry + lashes + crease
for side, cx, cy, x0, x1 in [("R", 397, 180, 376, 420), ("L", 467, 180, 444, 488)]:
    y0, y1 = 158, 202
    sub_m = m[y0:y1, x0:x1]
    sub_f = fb_aligned[y0:y1, x0:x1]
    diff_e = np.abs(sub_m[:, :, :3].astype(int) - sub_f[:, :, :3].astype(int)).max(axis=2) > 14
    r, g, b = sub_m[:, :, 0].astype(int), sub_m[:, :, 1].astype(int), sub_m[:, :, 2].astype(int)

    # Sclera
    sclera_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sclera_im).ellipse((cx - 14, cy - 10, cx + 14, cy + 10), fill=(250, 250, 255, 255))
    parts_canvas[f"eye_{side}_sclera"] = np.array(sclera_im)

    # Sky-blue/cerulean iris
    iris_mask = diff_e & (b - r > 18) & (b > 110)
    iris_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(iris_im)
    idraw.ellipse((cx - 10, cy - 11, cx + 10, cy + 11), fill=(92, 152, 206, 255), outline=(42, 68, 108, 255), width=1)
    idraw.ellipse((cx - 7, cy - 5, cx + 7, cy + 7), fill=(138, 198, 238, 255))
    idraw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(36, 56, 94, 255))
    real_iris = new_canvas()
    real_iris[y0:y1, x0:x1, :3] = sub_m[:, :, :3]
    real_iris[y0:y1, x0:x1, 3] = np.where(iris_mask, 255, 0)
    parts_canvas[f"eye_{side}_iris"] = np.array(Image.alpha_composite(iris_im, Image.fromarray(real_iris)))

    # Highlights
    hm_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hm_im).ellipse((cx - 6, cy - 8, cx - 1, cy - 3), fill=(255, 255, 255, 245))
    parts_canvas[f"eye_{side}_highlight_main"] = np.array(hm_im)

    hs_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hs_im).ellipse((cx + 2, cy + 3, cx + 6, cy + 7), fill=(232, 246, 255, 225))
    parts_canvas[f"eye_{side}_highlight_sub"] = np.array(hs_im)

    # Starry
    st_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(st_im).polygon(
        [(cx, cy-6), (cx+2, cy-2), (cx+6, cy), (cx+2, cy+2), (cx, cy+6), (cx-2, cy+2), (cx-6, cy), (cx-2, cy-2)],
        fill=(255, 248, 200, 240),
    )
    parts_canvas[f"eye_{side}_starry"] = np.array(st_im)

    # Upper lashes
    lu_c = new_canvas()
    dark_e = diff_e & (r < 95) & (g < 85) & (b < 110)
    lu_mask = dark_e.copy()
    lu_mask[(cy - y0):, :] = False
    lu_mask[:max(0, (cy - 14) - y0), :] = False
    if lu_mask.sum() > 5:
        lu_c[y0:y1, x0:x1, :3] = sub_m[:, :, :3]
        lu_c[y0:y1, x0:x1, 3] = np.where(lu_mask, 255, 0)
    else:
        lu_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lu_im).arc((cx - 14, cy - 12, cx + 14, cy + 6), start=190, end=350, fill=(52, 42, 62, 255), width=3)
        lu_c = np.array(lu_im)
    parts_canvas[f"eye_{side}_lashes_upper"] = lu_c

    # Lower lashes
    ll_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ll_im).arc((cx - 11, cy + 4, cx + 11, cy + 13), start=15, end=165, fill=(75, 58, 72, 210), width=2)
    parts_canvas[f"eye_{side}_lashes_lower"] = np.array(ll_im)

    # Crease
    cr_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(cr_im).arc((cx - 12, cy - 17, cx + 12, cy - 9), start=195, end=345, fill=(105, 82, 88, 200), width=1)
    parts_canvas[f"eye_{side}_crease"] = np.array(cr_im)

# 12. Part table from character1.md §6 (46 slots, zIndex 0..45)
PART_TABLE = [
    ("back_hair", "hair", 0, 16, 14, [0.5, 0.25]),
    ("cat_tail", "accessory", 1, 8, 12, [0.85, 0.1]),
    ("back_bow", "accessory", 2, 10, 14, [0.5, 0.18]),
    ("arm_R", "body", 3, 10, 14, [0.85, 0.08]),
    ("arm_L", "body", 4, 10, 14, [0.15, 0.08]),
    ("skirt_back", "body", 5, 16, 16, [0.5, 0.05]),
    ("body_inner", "body", 6, 16, 36, [0.5, 0.28]),
    ("neck_shadow", "body", 7, 6, 4, [0.5, 0.2]),
    ("skirt_front", "body", 8, 16, 14, [0.5, 0.05]),
    ("bodice", "body", 9, 14, 12, [0.5, 0.5]),
    ("neck_choker", "accessory", 10, 6, 4, [0.5, 0.5]),
    ("face_base", "head", 11, 14, 14, [0.5, 0.88]),
    ("nose", "face", 12, 2, 2, [0.5, 0.5]),
    ("eye_R_sclera", "face", 13, 8, 4, [0.5, 0.5]),
    ("eye_L_sclera", "face", 14, 8, 4, [0.5, 0.5]),
    ("eye_R_iris", "face", 15, 6, 6, [0.5, 0.5]),
    ("eye_L_iris", "face", 16, 6, 6, [0.5, 0.5]),
    ("eye_R_highlight_sub", "face", 17, 4, 4, [0.5, 0.5]),
    ("eye_R_highlight_main", "face", 18, 4, 4, [0.5, 0.5]),
    ("eye_L_highlight_sub", "face", 19, 4, 4, [0.5, 0.5]),
    ("eye_L_highlight_main", "face", 20, 4, 4, [0.5, 0.5]),
    ("eye_R_starry", "face", 21, 4, 4, [0.5, 0.5]),
    ("eye_L_starry", "face", 22, 4, 4, [0.5, 0.5]),
    ("eye_R_lashes_lower", "face", 23, 6, 2, [0.5, 0.5]),
    ("eye_L_lashes_lower", "face", 24, 6, 2, [0.5, 0.5]),
    ("eye_R_lashes_upper", "face", 25, 8, 4, [0.5, 0.5]),
    ("eye_L_lashes_upper", "face", 26, 8, 4, [0.5, 0.5]),
    ("eye_R_crease", "face", 27, 6, 2, [0.5, 0.5]),
    ("eye_L_crease", "face", 28, 6, 2, [0.5, 0.5]),
    ("eye_R_closed", "face", 29, 8, 4, [0.5, 0.5]),
    ("eye_L_closed", "face", 30, 8, 4, [0.5, 0.5]),
    ("mouth_cavity", "face", 31, 8, 6, [0.5, 0.5]),
    ("mouth_tongue", "face", 32, 6, 4, [0.5, 0.5]),
    ("mouth_teeth", "face", 33, 6, 2, [0.5, 0.5]),
    ("mouth_lip_open", "face", 34, 8, 6, [0.5, 0.5]),
    ("mouth_pout", "face", 35, 8, 6, [0.5, 0.5]),
    ("mouth_closed", "face", 36, 8, 4, [0.5, 0.5]),
    ("brow_R", "face", 37, 8, 2, [0.5, 0.5]),
    ("brow_L", "face", 38, 8, 2, [0.5, 0.5]),
    ("hair_side_R", "hair", 39, 10, 14, [0.5, 0.08]),
    ("hair_side_L", "hair", 40, 10, 14, [0.5, 0.08]),
    ("hair_bangs", "hair", 41, 14, 12, [0.5, 0.15]),
    ("cat_ear_R", "accessory", 42, 6, 6, [0.7, 0.85]),
    ("cat_ear_L", "accessory", 43, 6, 6, [0.3, 0.85]),
    ("hair_bow_R", "accessory", 44, 6, 6, [0.7, 0.3]),
    ("hair_bow_L", "accessory", 45, 6, 6, [0.3, 0.3]),
]

manifest_parts = []
sanity = Image.new("RGBA", (W, H), (0, 0, 0, 0))

for pid, group, z, cols, rows, pivot in PART_TABLE:
    arr = parts_canvas[pid]
    ys, xs = np.where(arr[:, :, 3] > 5)
    assert len(xs) > 0, f"Empty part: {pid}"
    x0 = max(0, int(xs.min()) - PAD)
    y0 = max(0, int(ys.min()) - PAD)
    x1 = min(W, int(xs.max()) + 1 + PAD)
    y1 = min(H, int(ys.max()) + 1 + PAD)

    crop = Image.fromarray(arr[y0:y1, x0:x1])
    crop.save(os.path.join(OUT_PARTS, f"{pid}.png"))

    if pid not in ("eye_R_closed", "eye_L_closed", "eye_R_starry", "eye_L_starry",
                   "mouth_cavity", "mouth_tongue", "mouth_teeth", "mouth_lip_open", "mouth_pout"):
        sanity.paste(crop, (x0, y0), crop)

    manifest_parts.append({
        "id": pid,
        "group": group,
        "zIndex": z,
        "meshCols": cols,
        "meshRows": rows,
        "bounds": {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0},
        "pivot": pivot,
        "src": f"./model/parts/{pid}.png",
    })

rig = {
    "name": "Blue Rose Cafe (Cat Girl Maid)",
    "canvasWidth": W,
    "canvasHeight": H,
    "partCount": len(manifest_parts),
    "anchors": {
        "bodyPivot": [432, 448],
        "neckPivot": [432, 265],
        "headPivot": [432, 244],
    },
    "parts": manifest_parts,
}

# Waving arms (arm_R_wave from left half, arm_L_wave mirrored around x=432)
wave_r_full = mask_region(imgs["arms_wave"], 0, 0, 432, H)
wave_l_full = wave_r_full[:, ::-1, :].copy()

wave_meta = {}
for wid, warr in [("arm_R_wave", wave_r_full), ("arm_L_wave", wave_l_full)]:
    ys, xs = np.where(warr[:, :, 3] > 5)
    wx0 = max(0, int(xs.min()) - PAD)
    wy0 = max(0, int(ys.min()) - PAD)
    wx1 = min(W, int(xs.max()) + 1 + PAD)
    wy1 = min(H, int(ys.max()) + 1 + PAD)
    Image.fromarray(warr[wy0:wy1, wx0:wx1]).save(os.path.join(OUT_PARTS, f"{wid}.png"))
    wave_meta[wid] = {"bounds": {"x": wx0, "y": wy0, "w": wx1 - wx0, "h": wy1 - wy0}}

rig["waveArms"] = wave_meta

with open(os.path.join(OUT_MODEL, "rig.json"), "w") as f:
    json.dump(rig, f, indent=2)

sanity_path = os.path.join(INTERMEDIATE_DIR, "blue_rose_sanity_composite.png")
sanity.save(sanity_path)

# Contract assertions from character1.md §5
N = len(PART_TABLE)
assert len(manifest_parts) == N, f"Count mismatch: {len(manifest_parts)} != {N}"
z_set = [p["zIndex"] for p in manifest_parts]
assert z_set == list(range(N)), "zIndex gap or duplicate!"
for forbidden in ("cat_tail_R.png", "cat_tail_L.png", "back_bow_R.png", "neck_choker_R.png", "hair_bangs_R.png"):
    assert not os.path.exists(os.path.join(OUT_PARTS, forbidden)), f"Forbidden mirror twin: {forbidden}"

print(f"SUCCESS: Extracted {N} parts (zIndex 0..{N-1}), saved rig.json & {sanity_path}")

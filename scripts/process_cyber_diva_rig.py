import json
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 864, 1152
PAD = 8

TOOL_GEN = "../../../../../../user_uploaded_files/ttl=63d/tool_generated"
OUT_MODEL = "assets/cyber_diva_model"
OUT_PARTS = os.path.join(OUT_MODEL, "parts")
os.makedirs(OUT_PARTS, exist_ok=True)
INTERMEDIATE_DIR = "../../../../../../artifacts/file_generation/ttl=63d/intermediate"
os.makedirs(INTERMEDIATE_DIR, exist_ok=True)

SHEETS = {
    "master": f"{TOOL_GEN}/watermarked_img_1155418437003764201.png",
    "back_hair": f"{TOOL_GEN}/watermarked_img_6988931238109134623.png",
    "arms": f"{TOOL_GEN}/watermarked_img_227895889056313926.png",
    "arms_wave": f"{TOOL_GEN}/watermarked_img_8980457139332591590.png",
    "body_inner": f"{TOOL_GEN}/watermarked_img_8940281358610870046.png",
    "skirt_back": f"{TOOL_GEN}/watermarked_img_14135772650423860570.png",
    "skirt_front": f"{TOOL_GEN}/watermarked_img_12130801398949464032.png",
    "bodice": f"{TOOL_GEN}/watermarked_img_10443658914299043429.png",
    "accessories": f"{TOOL_GEN}/watermarked_img_137375311788128050.png",
    "face_base": f"{TOOL_GEN}/watermarked_img_14054239647220943938.png",
    "hair_side": f"{TOOL_GEN}/watermarked_img_11652385461833736403.png",
    "hair_bangs": f"{TOOL_GEN}/watermarked_img_18118180553640899202.png",
    "happy_face": f"{TOOL_GEN}/watermarked_img_17868657376979755690.png",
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


def bbox_of(arr, x0, y0, x1, y1):
    sub = arr[y0:y1, x0:x1, 3]
    ys, xs = np.where(sub > 20)
    return x0 + int(xs.min()), y0 + int(ys.min()), x0 + int(xs.max()) + 1, y0 + int(ys.max()) + 1


parts_canvas = {}

# 1. back_hair
parts_canvas["back_hair"] = imgs["back_hair"].copy()

# 2. arms (arm_R left half, arm_L right half)
parts_canvas["arm_R"] = mask_region(imgs["arms"], 0, 0, 432, H)
parts_canvas["arm_L"] = mask_region(imgs["arms"], 432, 0, W, H)

# 3. skirt_back & skirt_front
parts_canvas["skirt_back"] = imgs["skirt_back"].copy()
parts_canvas["skirt_front"] = imgs["skirt_front"].copy()

# 4. body_inner: extend neck +24px upward into jawline & trim outer arm stubs behind bodice/sleeves
body_im = Image.fromarray(imgs["body_inner"])
draw_b = ImageDraw.Draw(body_im)
neck_col = tuple(int(c) for c in imgs["body_inner"][258, 432, :3])
draw_b.polygon([(416, 260), (419, 224), (445, 224), (448, 260)], fill=neck_col + (255,))
body_im = Image.alpha_composite(body_im, Image.fromarray(imgs["body_inner"]))
bi_arr = np.array(body_im)
for y in range(265, 395):
    bi_arr[y, :372, 3] = 0
    bi_arr[y, 492:, 3] = 0
parts_canvas["body_inner"] = bi_arr

# 5. neck_shadow: soft crescent under chin
ns_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(ns_im).ellipse((406, 240, 458, 270), fill=(165, 122, 128, 105))
ns_im = ns_im.filter(ImageFilter.GaussianBlur(4))
parts_canvas["neck_shadow"] = np.array(ns_im)

# 6. bodice
parts_canvas["bodice"] = imgs["bodice"].copy()

# 7. accessories: hair_clip_R/L (y<172), ear_R/L (172<=y<275), neck_tie (y>=275)
acc = imgs["accessories"]
parts_canvas["hair_clip_R"] = mask_region(acc, 0, 60, 432, 172)
parts_canvas["hair_clip_L"] = mask_region(acc, 432, 60, W, 172)
parts_canvas["ear_R"] = mask_region(acc, 0, 172, 432, 275)
parts_canvas["ear_L"] = mask_region(acc, 432, 172, W, 275)
parts_canvas["neck_tie"] = mask_region(acc, 390, 275, 474, 545)

# 8. face_base, hair_side_R/L, hair_bangs
parts_canvas["face_base"] = imgs["face_base"].copy()
parts_canvas["hair_side_R"] = mask_region(imgs["hair_side"], 0, 0, 432, H)
parts_canvas["hair_side_L"] = mask_region(imgs["hair_side"], 432, 0, W, H)
parts_canvas["hair_bangs"] = imgs["hair_bangs"].copy()

# 9. Facial micro-layers (master eye centers: R=(401, 196), L=(463, 196), nose=(432, 216), mouth=(432, 235))
m = imgs["master"]
fb_aligned = parts_canvas["face_base"]

# Nose (subtle anime tick at 432, 216)
nose_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(nose_im).line([(432, 214), (431, 217)], fill=(145, 98, 98, 220), width=1)
parts_canvas["nose"] = np.array(nose_im)

# Mouth closed (clean continuous gentle anime smile at 432, 235)
mc_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(mc_im).arc((421, 229, 443, 237), start=18, end=162, fill=(122, 74, 78, 235), width=2)
parts_canvas["mouth_closed"] = np.array(mc_im)

# Mouth pout (small O/U shape centered at 432, 236)
pout_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(pout_im).ellipse((428, 233, 436, 240), fill=(225, 130, 145, 235), outline=(102, 58, 64, 245), width=1)
parts_canvas["mouth_pout"] = np.array(pout_im)

# Extract happy_face closed eyes, brows, and open mouth
hf = imgs["happy_face"]
h_er = bbox_of(hf, 30, 480, 400, 650)
h_el = bbox_of(hf, 464, 480, 834, 650)
h_eye_dist = ((h_el[0] + h_el[2]) / 2) - ((h_er[0] + h_er[2]) / 2)
h_scale = 62.0 / h_eye_dist  # master eye-to-eye distance ~62px (401 to 463)

parts_canvas["eye_R_closed"] = place_scaled_part(hf, h_er, 401, 195, h_scale)
parts_canvas["eye_L_closed"] = place_scaled_part(hf, h_el, 463, 195, h_scale)

h_br = bbox_of(hf, 30, 290, 400, 420)
h_bl = bbox_of(hf, 464, 290, 834, 420)
parts_canvas["brow_R"] = place_scaled_part(hf, h_br, 401, 173, h_scale * 0.92)
parts_canvas["brow_L"] = place_scaled_part(hf, h_bl, 463, 173, h_scale * 0.92)

h_mo = bbox_of(hf, 280, 780, 584, 1000)
mouth_scaled = place_scaled_part(hf, h_mo, 432, 237, h_scale * 0.85)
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

# Eyes: crisp anime sclera + gradient iris + highlights + starry + lashes + crease
for side, cx, cy in [("R", 401, 196), ("L", 463, 196)]:
    # Sclera (clean white eye opening)
    sclera_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sclera_im).ellipse((cx - 13, cy - 11, cx + 13, cy + 10), fill=(252, 253, 255, 255))
    parts_canvas[f"eye_{side}_sclera"] = np.array(sclera_im)

    # Crisp anime gradient iris (deep navy-teal top -> glowing cyan-aqua bottom)
    iris_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(iris_im)
    idraw.ellipse((cx - 9, cy - 10, cx + 9, cy + 10), fill=(26, 98, 134, 255), outline=(22, 66, 92, 255), width=1)
    idraw.ellipse((cx - 7, cy - 2, cx + 7, cy + 9), fill=(72, 188, 206, 255))
    idraw.ellipse((cx - 5, cy + 2, cx + 5, cy + 8), fill=(132, 232, 240, 255))
    idraw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(18, 62, 88, 255))
    parts_canvas[f"eye_{side}_iris"] = np.array(iris_im)

    # Highlights (crisp upper-right main dot + soft lower-left sub dot)
    hm_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hm_im).ellipse((cx + 2, cy - 7, cx + 6, cy - 3), fill=(255, 255, 255, 250))
    parts_canvas[f"eye_{side}_highlight_main"] = np.array(hm_im)

    hs_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hs_im).ellipse((cx - 5, cy + 3, cx - 2, cy + 6), fill=(235, 252, 255, 230))
    parts_canvas[f"eye_{side}_highlight_sub"] = np.array(hs_im)

    # Starry
    st_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(st_im).polygon(
        [(cx, cy-6), (cx+2, cy-2), (cx+6, cy), (cx+2, cy+2), (cx, cy+6), (cx-2, cy+2), (cx-6, cy), (cx-2, cy-2)],
        fill=(255, 248, 200, 240),
    )
    parts_canvas[f"eye_{side}_starry"] = np.array(st_im)

    # Upper lashes (clean symmetric thick dark-charcoal anime lash arch)
    lu_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lu_im).arc((cx - 14, cy - 13, cx + 14, cy + 6), start=192, end=348, fill=(40, 42, 54, 255), width=4)
    parts_canvas[f"eye_{side}_lashes_upper"] = np.array(lu_im)

    # Lower lashes (subtle delicate curve)
    ll_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ll_im).arc((cx - 9, cy + 4, cx + 9, cy + 11), start=20, end=160, fill=(95, 82, 92, 130), width=1)
    parts_canvas[f"eye_{side}_lashes_lower"] = np.array(ll_im)

    # Crease (subtle delicate eyelid fold)
    cr_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(cr_im).arc((cx - 11, cy - 18, cx + 11, cy - 11), start=198, end=342, fill=(135, 102, 106, 120), width=1)
    parts_canvas[f"eye_{side}_crease"] = np.array(cr_im)

def scale_part_anisotropic(arr, sx, sy, cx=432, cy=268, dy=35):
    ys, xs = np.where(arr[:, :, 3] > 2)
    if len(xs) == 0:
        return arr
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    crop = Image.fromarray(arr[y0:y1, x0:x1])
    nw = max(2, int(round(crop.width * sx)))
    nh = max(2, int(round(crop.height * sy)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    px = int(round(cx + (x0 - cx) * sx))
    py = int(round(cy + (y0 - cy) * sy + dy))
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(resized, (px, py), resized)
    return np.array(canvas)

HEAD_PARTS = {
    "face_base", "nose", "ear_R", "ear_L",
    "eye_R_sclera", "eye_L_sclera", "eye_R_iris", "eye_L_iris",
    "eye_R_highlight_sub", "eye_R_highlight_main", "eye_L_highlight_sub", "eye_L_highlight_main",
    "eye_R_starry", "eye_L_starry", "eye_R_lashes_lower", "eye_L_lashes_lower",
    "eye_R_lashes_upper", "eye_L_lashes_upper", "eye_R_crease", "eye_L_crease",
    "eye_R_closed", "eye_L_closed",
    "mouth_cavity", "mouth_tongue", "mouth_teeth", "mouth_lip_open", "mouth_pout", "mouth_closed",
    "brow_R", "brow_L", "hair_side_R", "hair_side_L", "hair_bangs", "hair_clip_R", "hair_clip_L",
}

for pid in list(parts_canvas.keys()):
    if pid in HEAD_PARTS:
        parts_canvas[pid] = scale_part_anisotropic(parts_canvas[pid], 0.84, 0.84, 432, 268, 35)
    elif pid == "back_hair":
        parts_canvas[pid] = scale_part_anisotropic(parts_canvas[pid], 0.85, 0.80, 432, 268, 35)
    else:
        parts_canvas[pid] = scale_part_anisotropic(parts_canvas[pid], 0.86, 0.80, 432, 268, 35)

# 10. Part table from character1.md §6 (44 slots, zIndex 0..43)
PART_TABLE = [
    ("back_hair", "hair", 0, 16, 14, [0.5, 0.25]),
    ("arm_R", "body", 1, 10, 14, [0.85, 0.08]),
    ("arm_L", "body", 2, 10, 14, [0.15, 0.08]),
    ("skirt_back", "body", 3, 16, 16, [0.5, 0.05]),
    ("body_inner", "body", 4, 16, 36, [0.5, 0.28]),
    ("neck_shadow", "body", 5, 6, 4, [0.5, 0.2]),
    ("skirt_front", "body", 6, 16, 14, [0.5, 0.05]),
    ("bodice", "body", 7, 14, 12, [0.5, 0.5]),
    ("neck_tie", "accessory", 8, 6, 12, [0.5, 0.08]),
    ("ear_R", "head", 9, 4, 4, [0.8, 0.5]),
    ("ear_L", "head", 10, 4, 4, [0.2, 0.5]),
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
    ("hair_clip_R", "accessory", 42, 6, 6, [0.5, 0.5]),
    ("hair_clip_L", "accessory", 43, 6, 6, [0.5, 0.5]),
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
    "name": "Cyber Diva (Virtual Idol)",
    "canvasWidth": W,
    "canvasHeight": H,
    "partCount": len(manifest_parts),
    "anchors": {
        "bodyPivot": [432, 465],
        "neckPivot": [432, 303],
        "headPivot": [432, 286],
    },
    "parts": manifest_parts,
}

# Waving arms (arm_R_wave from left half, arm_L_wave mirrored around x=432)
wave_r_full = scale_part_anisotropic(mask_region(imgs["arms_wave"], 0, 0, 432, H), 0.86, 0.80, 432, 268, 35)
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

sanity_path = os.path.join(INTERMEDIATE_DIR, "cyber_diva_sanity_composite.png")
sanity.save(sanity_path)

# Contract assertions from character1.md §5
N = len(PART_TABLE)
assert len(manifest_parts) == N, f"Count mismatch: {len(manifest_parts)} != {N}"
z_set = [p["zIndex"] for p in manifest_parts]
assert z_set == list(range(N)), "zIndex gap or duplicate!"
for forbidden in ("neck_tie_R.png", "neck_tie_L.png", "hair_bangs_R.png", "face_base_R.png"):
    assert not os.path.exists(os.path.join(OUT_PARTS, forbidden)), f"Forbidden mirror twin: {forbidden}"

print(f"SUCCESS: Extracted {N} parts (zIndex 0..{N-1}), saved rig.json & {sanity_path}")

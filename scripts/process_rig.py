import json
import os
import re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 864, 1152
PAD = 8

TOOL_GEN = "user_uploaded_files/ttl=63d/tool_generated"
OUT_MODEL = "artifacts/file_generation/ttl=63d/intermediate/model"
OUT_PARTS = os.path.join(OUT_MODEL, "parts")
os.makedirs(OUT_PARTS, exist_ok=True)

SHEETS = {
    "master": f"{TOOL_GEN}/watermarked_img_13262662615127419743.png",
    "back_hair": f"{TOOL_GEN}/watermarked_img_4543731366116692456.png",
    "arms": f"{TOOL_GEN}/watermarked_img_3091313658974628112.png",
    "arms_wave": f"{TOOL_GEN}/watermarked_img_8890602322077432428.png",
    "face_ears": f"{TOOL_GEN}/watermarked_img_2855182862156801132.png",
    "body_inner": f"{TOOL_GEN}/watermarked_img_6236688498717190572.png",
    "bodice": f"{TOOL_GEN}/watermarked_img_6212961025247499335.png",
    "bows": f"{TOOL_GEN}/watermarked_img_6492582496898825274.png",
    "skirt_front": f"{TOOL_GEN}/watermarked_img_348731357950236004.png",
    "skirt_back": f"{TOOL_GEN}/watermarked_img_11737866693682962032.png",
    "hair_bangs": f"{TOOL_GEN}/watermarked_img_16501704084688256812.png",
    "side_horns_ahoge": f"{TOOL_GEN}/watermarked_img_12729969261065789848.png",
    "happy_face": f"{TOOL_GEN}/watermarked_img_4037808432278964595.png",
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


# 1. Structural parts
parts_canvas = {}
parts_canvas["back_hair"] = imgs["back_hair"].copy()

# back_bow (y > 380) and neck_bow_bell (y <= 380)
parts_canvas["back_bow"] = mask_region(imgs["bows"], 0, 380, W, H)
parts_canvas["neck_bow_bell"] = mask_region(imgs["bows"], 0, 0, W, 380)

# arms: blend master shoulder caps (y=245..335) so puffed dark sleeves cover the bare shoulder skin completely
arms_fixed = imgs["arms"].copy()
# Left side of image (arm_R): x=315..378, y=248..330; Right side (arm_L): x=486..549, y=248..330
for x0, x1 in [(315, 378), (486, 549)]:
    m_patch = imgs["master"][248:335, x0:x1]
    # Keep dark sleeve pixels (not skin: r < 140) from master
    dark_sleeve = (m_patch[:,:,3] > 20) & (m_patch[:,:,0] < 145)
    for c in range(4):
        arms_fixed[248:335, x0:x1, c] = np.where(dark_sleeve, m_patch[:,:,c], arms_fixed[248:335, x0:x1, c])
parts_canvas["arm_R"] = mask_region(arms_fixed, 0, 0, 432, H)
parts_canvas["arm_L"] = mask_region(arms_fixed, 432, 0, W, H)

# skirt_back & skirt_front
parts_canvas["skirt_back"] = imgs["skirt_back"].copy()
parts_canvas["skirt_front"] = imgs["skirt_front"].copy()

# body_inner: extend neck +14px upward & bridge mid-torso behind bodice so no gap appears
body_im = Image.fromarray(imgs["body_inner"])
draw_b = ImageDraw.Draw(body_im)
# Skin tone sampled from neck
neck_col = tuple(int(c) for c in imgs["body_inner"][255, 432, :3])
# Extend neck upward to y=224
draw_b.polygon([(414, 248), (417, 224), (447, 224), (450, 248)], fill=neck_col + (255,))
# Bridge mid-torso behind bodice (y=328..398, x=382..482)
draw_b.polygon([(382, 330), (482, 330), (470, 398), (394, 398)], fill=neck_col + (255,))
# Composite original body_inner back on top so neck shading & tights stay crisp
body_im = Image.alpha_composite(body_im, Image.fromarray(imgs["body_inner"]))
bi_arr = np.array(body_im)
# Trim bare shoulder edges of body_inner (y=260..360) so they tuck inside bodice and never cover arm_R/L sleeves
for y in range(260, 360):
    bi_arr[y, :368, 3] = 0
    bi_arr[y, 496:, 3] = 0
parts_canvas["body_inner"] = bi_arr

# neck_shadow: soft crescent under chin
ns_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ns_draw = ImageDraw.Draw(ns_im)
ns_draw.ellipse((404, 228, 460, 258), fill=(165, 115, 125, 110))
ns_im = ns_im.filter(ImageFilter.GaussianBlur(4))
parts_canvas["neck_shadow"] = np.array(ns_im)

# bodice
parts_canvas["bodice"] = imgs["bodice"].copy()

# face_base & ears
fe = imgs["face_ears"]
parts_canvas["face_base"] = mask_region(fe, 372, 80, 492, 260)
parts_canvas["ear_R"] = mask_region(fe, 290, 80, 374, 260)
parts_canvas["ear_L"] = mask_region(fe, 490, 80, 574, 260)

# hair_side_R/L, horn_R/L, ahoge, hair_bangs
sha = imgs["side_horns_ahoge"]
parts_canvas["ahoge"] = mask_region(sha, 395, 30, 468, 86)
parts_canvas["horn_R"] = mask_region(sha, 290, 60, 432, 145)
parts_canvas["horn_L"] = mask_region(sha, 432, 60, 574, 145)
parts_canvas["hair_side_R"] = mask_region(sha, 240, 145, 432, 430)
parts_canvas["hair_side_L"] = mask_region(sha, 432, 145, 624, 430)
parts_canvas["hair_bangs"] = imgs["hair_bangs"].copy()

# 2. Facial micro-layers from master vs face_base + happy_face
m = imgs["master"]
f = imgs["face_ears"]

# Nose: crisp anime nose dot + subtle shadow at (431, 200..205)
nose_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
nd = ImageDraw.Draw(nose_im)
nd.line([(431, 199), (432, 205)], fill=(125, 72, 78, 235), width=2)
parts_canvas["nose"] = np.array(nose_im)

# Mouth closed: crisp 2px anime gentle smile line at (420..444, 220..225)
mc_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
mcd = ImageDraw.Draw(mc_im)
mcd.arc((420, 214, 444, 224), start=18, end=162, fill=(82, 42, 48, 255), width=2)
parts_canvas["mouth_closed"] = np.array(mc_im)

# Mouth pout (small O/U shape centered at 432, 223)
pout_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
pd = ImageDraw.Draw(pout_im)
pd.ellipse((427, 219, 437, 228), fill=(215, 110, 120, 230), outline=(70, 40, 45, 255), width=2)
parts_canvas["mouth_pout"] = np.array(pout_im)

# Downscale happy_face onto master face coordinates
# In happy_face: find eye_R center, eye_L center, mouth center
hf = imgs["happy_face"]
# happy_face eye_R is x=245..400, y=450..560; eye_L is x=465..620, y=450..560; mouth is x=370..495, y=575..690
def bbox_of(arr, x0, y0, x1, y1):
    sub = arr[y0:y1, x0:x1, 3]
    ys, xs = np.where(sub > 20)
    return x0 + int(xs.min()), y0 + int(ys.min()), x0 + int(xs.max()) + 1, y0 + int(ys.max()) + 1

h_er = bbox_of(hf, 240, 450, 405, 550)
h_el = bbox_of(hf, 460, 450, 625, 550)
h_eye_dist = ((h_el[0] + h_el[2]) / 2) - ((h_er[0] + h_er[2]) / 2)
scale = 60.0 / h_eye_dist  # match master 60px eye-to-eye distance

def place_scaled_part(src_arr, box, target_cx, target_cy, sc):
    crop = Image.fromarray(src_arr[box[1]:box[3], box[0]:box[2]])
    nw = max(2, int(round(crop.width * sc)))
    nh = max(2, int(round(crop.height * sc)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(resized, (int(round(target_cx - nw / 2)), int(round(target_cy - nh / 2))), resized)
    return np.array(canvas)

# Closed happy eyes
parts_canvas["eye_R_closed"] = place_scaled_part(hf, h_er, 401, 181, scale)
parts_canvas["eye_L_closed"] = place_scaled_part(hf, h_el, 463, 181, scale)

# Brows from happy_face (x=250..400, y=390..450 and x=465..615, y=390..450)
h_br = bbox_of(hf, 250, 390, 400, 450)
h_bl = bbox_of(hf, 465, 390, 615, 450)
parts_canvas["brow_R"] = place_scaled_part(hf, h_br, 401, 159, scale)
parts_canvas["brow_L"] = place_scaled_part(hf, h_bl, 463, 159, scale)

# Open mouth from happy_face -> separate cavity, tongue, teeth, lip_open
h_mo = bbox_of(hf, 360, 570, 505, 695)
mouth_scaled = place_scaled_part(hf, h_mo, 432, 224, scale * 0.95)
mr, mg, mb, ma = mouth_scaled[:,:,0].astype(int), mouth_scaled[:,:,1].astype(int), mouth_scaled[:,:,2].astype(int), mouth_scaled[:,:,3]

# Teeth: bright neutral/white (r>210, g>200, b>200)
teeth_mask = (ma > 30) & (mr > 205) & (mg > 195) & (mb > 195)
# Tongue: warm pink/coral (r>180, g>90, r-b > 40)
tongue_mask = (ma > 30) & (mr > 170) & (mr - mb > 35) & (~teeth_mask)
# Lip outline: dark border (r<115, g<85, b<85)
lip_mask = (ma > 30) & (mr < 115) & (mg < 85) & (mb < 85)
# Cavity: full interior union (fill dark maroon for stencil & backing)
cav_mask = ma > 30

parts_canvas["mouth_cavity"] = np.where(cav_mask[:,:,None], np.array([105, 38, 48, 255], dtype=np.uint8), 0).astype(np.uint8)
parts_canvas["mouth_cavity"][:,:,3] = np.where(cav_mask, ma, 0)

parts_canvas["mouth_tongue"] = np.where(tongue_mask[:,:,None], mouth_scaled, 0).astype(np.uint8)
parts_canvas["mouth_teeth"] = np.where(teeth_mask[:,:,None], mouth_scaled, 0).astype(np.uint8)
parts_canvas["mouth_lip_open"] = np.where(lip_mask[:,:,None], mouth_scaled, 0).astype(np.uint8)

# Eyes: extract sclera, iris, highlights, lashes, crease, starry for R and L
for side, cx, cy, x0, x1 in [("R", 401, 182, 380, 424), ("L", 463, 182, 440, 484)]:
    y0, y1 = 160, 202
    sub_m = m[y0:y1, x0:x1]
    sub_f = f[y0:y1, x0:x1]
    diff_e = np.abs(sub_m[:,:,:3].astype(int) - sub_f[:,:,:3].astype(int)).max(axis=2) > 16
    r, g, b = sub_m[:,:,0].astype(int), sub_m[:,:,1].astype(int), sub_m[:,:,2].astype(int)

    # Sclera: clean white oval fitting the eye opening
    sclera_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sclera_im)
    sd.ellipse((cx - 15, cy - 11, cx + 15, cy + 12), fill=(252, 248, 250, 255))
    parts_canvas[f"eye_{side}_sclera"] = np.array(sclera_im)

    # Iris: crimson/red pixels in the eye (r > b + 15, not dark lash)
    iris_c = new_canvas()
    iris_mask = diff_e & (r - b > 18) & (r > 65)
    # Also include dark pupil center inside iris bounds
    iris_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(iris_im)
    # Draw crisp anime crimson iris + pupil + lower bounce light so it's 100% clean even when looking around
    idraw.ellipse((cx - 9, cy - 11, cx + 9, cy + 11), fill=(178, 34, 62, 255), outline=(72, 18, 32, 255), width=1)
    idraw.ellipse((cx - 6, cy - 5, cx + 6, cy + 7), fill=(220, 62, 92, 255))
    idraw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(58, 14, 28, 255))
    # Overlay real iris pixels where present
    real_iris = new_canvas()
    real_iris[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
    real_iris[y0:y1, x0:x1, 3] = np.where(iris_mask, 255, 0)
    iris_combined = Image.alpha_composite(iris_im, Image.fromarray(real_iris))
    parts_canvas[f"eye_{side}_iris"] = np.array(iris_combined)

    # Highlights (main & sub)
    hm_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hm_im).ellipse((cx - 6, cy - 8, cx - 1, cy - 3), fill=(255, 255, 255, 245))
    parts_canvas[f"eye_{side}_highlight_main"] = np.array(hm_im)

    hs_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hs_im).ellipse((cx + 2, cy + 3, cx + 6, cy + 7), fill=(255, 235, 242, 225))
    parts_canvas[f"eye_{side}_highlight_sub"] = np.array(hs_im)

    # Starry overlay
    st_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    st_d = ImageDraw.Draw(st_im)
    st_d.polygon([(cx, cy-6), (cx+2, cy-2), (cx+6, cy), (cx+2, cy+2), (cx, cy+6), (cx-2, cy+2), (cx-6, cy), (cx-2, cy-2)], fill=(255, 245, 190, 240))
    parts_canvas[f"eye_{side}_starry"] = np.array(st_im)

    # Upper lashes: dark pixels in upper half (y <= cy - 1)
    lu_c = new_canvas()
    dark_e = diff_e & (r < 95) & (g < 80) & (b < 85)
    lu_mask = dark_e.copy()
    lu_mask[(cy - y0):, :] = False
    # Exclude crease (topmost thin line y < cy - 13)
    lu_mask[:max(0, (cy - 13) - y0), :] = False
    lu_c[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
    lu_c[y0:y1, x0:x1, 3] = np.where(lu_mask, 255, 0)
    parts_canvas[f"eye_{side}_lashes_upper"] = lu_c

    # Lower lashes: subtle dark/brown pixels at bottom edge (y >= cy + 8), with crisp fallback arc
    ll_c = new_canvas()
    ll_mask = diff_e.copy() & (r < 165)
    ll_mask[:max(0, (cy + 9) - y0), :] = False
    if ll_mask.sum() > 3:
        ll_c[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
        ll_c[y0:y1, x0:x1, 3] = np.where(ll_mask, 220, 0)
    else:
        ll_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ll_im).arc((cx - 11, cy + 4, cx + 11, cy + 13), start=15, end=165, fill=(75, 42, 48, 210), width=2)
        ll_c = np.array(ll_im)
    parts_canvas[f"eye_{side}_lashes_lower"] = ll_c

    # Crease: thin line above upper lash
    cr_c = new_canvas()
    cr_mask = diff_e.copy()
    cr_mask[max(0, (cy - 13) - y0):, :] = False
    cr_c[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
    cr_c[y0:y1, x0:x1, 3] = np.where(cr_mask, 220, 0)
    parts_canvas[f"eye_{side}_crease"] = cr_c

# 3. Part table from character0.md §6 (46 slots, zIndex 0..45)
PART_TABLE = [
    ("back_hair", "hair", 0, 16, 14, [0.5, 0.25]),
    ("back_bow", "accessory", 1, 10, 14, [0.5, 0.18]),
    ("arm_R", "body", 2, 10, 14, [0.85, 0.08]),
    ("arm_L", "body", 3, 10, 14, [0.15, 0.08]),
    ("skirt_back", "body", 4, 16, 16, [0.5, 0.05]),
    ("body_inner", "body", 5, 16, 36, [0.5, 0.28]),
    ("neck_shadow", "body", 6, 6, 4, [0.5, 0.2]),
    ("skirt_front", "body", 7, 16, 14, [0.5, 0.05]),
    ("bodice", "body", 8, 14, 12, [0.5, 0.5]),
    ("neck_bow_bell", "accessory", 9, 8, 8, [0.5, 0.15]),
    ("ear_R", "head", 10, 4, 4, [0.9, 0.4]),
    ("ear_L", "head", 11, 4, 4, [0.1, 0.4]),
    ("face_base", "head", 12, 14, 14, [0.5, 0.88]),
    ("nose", "face", 13, 2, 2, [0.5, 0.5]),
    ("eye_R_sclera", "face", 14, 8, 4, [0.5, 0.5]),
    ("eye_L_sclera", "face", 15, 8, 4, [0.5, 0.5]),
    ("eye_R_iris", "face", 16, 6, 6, [0.5, 0.5]),
    ("eye_L_iris", "face", 17, 6, 6, [0.5, 0.5]),
    ("eye_R_highlight_sub", "face", 18, 4, 4, [0.5, 0.5]),
    ("eye_R_highlight_main", "face", 19, 4, 4, [0.5, 0.5]),
    ("eye_L_highlight_sub", "face", 20, 4, 4, [0.5, 0.5]),
    ("eye_L_highlight_main", "face", 21, 4, 4, [0.5, 0.5]),
    ("eye_R_starry", "face", 22, 4, 4, [0.5, 0.5]),
    ("eye_L_starry", "face", 23, 4, 4, [0.5, 0.5]),
    ("eye_R_lashes_lower", "face", 24, 6, 2, [0.5, 0.5]),
    ("eye_L_lashes_lower", "face", 25, 6, 2, [0.5, 0.5]),
    ("eye_R_lashes_upper", "face", 26, 8, 4, [0.5, 0.5]),
    ("eye_L_lashes_upper", "face", 27, 8, 4, [0.5, 0.5]),
    ("eye_R_crease", "face", 28, 6, 2, [0.5, 0.5]),
    ("eye_L_crease", "face", 29, 6, 2, [0.5, 0.5]),
    ("eye_R_closed", "face", 30, 8, 4, [0.5, 0.5]),
    ("eye_L_closed", "face", 31, 8, 4, [0.5, 0.5]),
    ("mouth_cavity", "face", 32, 8, 6, [0.5, 0.5]),
    ("mouth_tongue", "face", 33, 6, 4, [0.5, 0.5]),
    ("mouth_teeth", "face", 34, 6, 2, [0.5, 0.5]),
    ("mouth_lip_open", "face", 35, 8, 6, [0.5, 0.5]),
    ("mouth_pout", "face", 36, 8, 6, [0.5, 0.5]),
    ("mouth_closed", "face", 37, 8, 4, [0.5, 0.5]),
    ("brow_R", "face", 38, 8, 2, [0.5, 0.5]),
    ("brow_L", "face", 39, 8, 2, [0.5, 0.5]),
    ("hair_side_R", "hair", 40, 10, 14, [0.5, 0.08]),
    ("hair_side_L", "hair", 41, 10, 14, [0.5, 0.08]),
    ("hair_bangs", "hair", 42, 14, 12, [0.5, 0.15]),
    ("horn_R", "accessory", 43, 6, 6, [0.85, 0.75]),
    ("horn_L", "accessory", 44, 6, 6, [0.15, 0.75]),
    ("ahoge", "hair", 45, 6, 6, [0.5, 0.92]),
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
    out_path = os.path.join(OUT_PARTS, f"{pid}.png")
    crop.save(out_path)

    # Composite into sanity PNG (skip closed/open/starry toggles so sanity shows neutral open-eye calm expression)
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
    "name": "Pink Demon (Barmaid of the Night)",
    "canvasWidth": W,
    "canvasHeight": H,
    "partCount": len(manifest_parts),
    "anchors": {
        "bodyPivot": [432, 460],
        "neckPivot": [432, 266],
        "headPivot": [432, 242],
    },
    "parts": manifest_parts,
}

# Extract Nano Banana waving arms (arm_R_wave from left half, arm_L_wave mirrored)
wave_arr = imgs["arms_wave"]
wave_r_full = mask_region(wave_arr, 0, 0, 432, H)
# Blend master shoulder cap onto wave_r_full if needed
for c in range(4):
    m_patch = imgs["master"][248:335, 315:378]
    dark_sl = (m_patch[:,:,3] > 20) & (m_patch[:,:,0] < 145)
    wave_r_full[248:335, 315:378, c] = np.where(dark_sl, m_patch[:,:,c], wave_r_full[248:335, 315:378, c])

wave_l_full = wave_r_full[:, ::-1, :].copy()  # mirror around x=432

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

sanity_path = "artifacts/file_generation/ttl=63d/intermediate/sanity_composite.png"
sanity.save(sanity_path)

# Contract assertions from character0.md §5
N = len(PART_TABLE)
assert len(manifest_parts) == N, f"Count mismatch: {len(manifest_parts)} != {N}"
z_set = [p["zIndex"] for p in manifest_parts]
assert z_set == list(range(N)), "zIndex gap or duplicate!"
for forbidden in ("back_bow_R.png", "neck_bow_bell_R.png", "ahoge_R.png", "hair_bangs_R.png"):
    assert not os.path.exists(os.path.join(OUT_PARTS, forbidden)), f"Forbidden mirror twin: {forbidden}"

print(f"SUCCESS: Extracted {N} parts (zIndex 0..{N-1}), saved rig.json & sanity_composite.png")

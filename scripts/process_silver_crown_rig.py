import json
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 864, 1152
PAD = 8

TOOL_GEN = "user_uploaded_files/ttl=63d/tool_generated"
OUT_MODEL = "artifacts/file_generation/ttl=63d/intermediate/silver_crown_model"
OUT_PARTS = os.path.join(OUT_MODEL, "parts")
os.makedirs(OUT_PARTS, exist_ok=True)

SHEETS = {
    "master": f"{TOOL_GEN}/watermarked_img_17857166391554353347.png",
    "back_hair": f"{TOOL_GEN}/watermarked_img_6982197469295932614.png",
    "bows_choker": f"{TOOL_GEN}/watermarked_img_7518324814690253641.png",
    "arms": f"{TOOL_GEN}/watermarked_img_7074897942509654427.png",
    "arms_wave": f"{TOOL_GEN}/watermarked_img_14481020228951753834.png",
    "skirt_back": f"{TOOL_GEN}/watermarked_img_3430830872030110361.png",
    "body_inner": f"{TOOL_GEN}/watermarked_img_15931205057479928694.png",
    "skirt_front": f"{TOOL_GEN}/watermarked_img_17980106694122420467.png",
    "bodice": f"{TOOL_GEN}/watermarked_img_1648898767991653044.png",
    "face_ears": f"{TOOL_GEN}/watermarked_img_15164412410573371061.png",
    "face_base_clean": f"{TOOL_GEN}/watermarked_img_1522581115870842312.png",
    "ears_only": f"{TOOL_GEN}/watermarked_img_2659471926757572191.png",
    "mouth_nose_soft": f"{TOOL_GEN}/watermarked_img_9360862774920174511.png",
    "hair_bangs": f"{TOOL_GEN}/watermarked_img_13921003877305210111.png",
    "side_accessories": f"{TOOL_GEN}/watermarked_img_11843965497994027563.png",
    "happy_face": f"{TOOL_GEN}/watermarked_img_7162611757958553699.png",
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


def place_scaled_part(src_arr, box, target_cx, target_cy, sc):
    crop = Image.fromarray(src_arr[box[1]:box[3], box[0]:box[2]])
    nw = max(2, int(round(crop.width * sc)))
    nh = max(2, int(round(crop.height * sc)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(resized, (int(round(target_cx - nw / 2)), int(round(target_cy - nh / 2))), resized)
    return np.array(canvas)

def mask_region(arr, x0, y0, x1, y1):
    out = new_canvas()
    out[y0:y1, x0:x1] = arr[y0:y1, x0:x1]
    return out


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


parts_canvas = {}

# 1. back_hair
parts_canvas["back_hair"] = imgs["back_hair"].copy()

# 2. back_bow (y > 380) & neck_choker_pendant (y <= 380)
parts_canvas["back_bow"] = mask_region(imgs["bows_choker"], 0, 380, W, H)
parts_canvas["neck_choker_pendant"] = mask_region(imgs["bows_choker"], 0, 0, W, 380)

# 3. arms (arm_R left half, arm_L right half)
parts_canvas["arm_R"] = mask_region(imgs["arms"], 0, 0, 432, H)
parts_canvas["arm_L"] = mask_region(imgs["arms"], 432, 0, W, H)

# 4. skirt_back & skirt_front
parts_canvas["skirt_back"] = imgs["skirt_back"].copy()
parts_canvas["skirt_front"] = imgs["skirt_front"].copy()

# 5. body_inner: extend neck +18px upward into jawline & replace dark torso leotard with skin tone so nothing peeks around white bodice
body_im = Image.fromarray(imgs["body_inner"])
draw_b = ImageDraw.Draw(body_im)
neck_col = tuple(int(c) for c in imgs["body_inner"][260, 432, :3])
draw_b.polygon([(414, 256), (417, 226), (447, 226), (450, 256)], fill=neck_col + (255,))
body_im = Image.alpha_composite(body_im, Image.fromarray(imgs["body_inner"]))
bi_arr = np.array(body_im)
# Replace dark leotard pixels in torso (y=320..525) with white/skin underlayer so nothing peeks behind white bodice
upper_torso = (np.arange(H)[:, None] >= 320) & (np.arange(H)[:, None] < 430) & (bi_arr[:, :, 3] > 20) & (bi_arr[:, :, 0] < 120)
bi_arr[upper_torso, 0] = 242
bi_arr[upper_torso, 1] = 242
bi_arr[upper_torso, 2] = 248
lower_waist = (np.arange(H)[:, None] >= 430) & (np.arange(H)[:, None] <= 530) & (bi_arr[:, :, 3] > 20)
bi_arr[lower_waist, 0] = 236
bi_arr[lower_waist, 1] = 238
bi_arr[lower_waist, 2] = 246
# Trim upper-arm & waist side edges below shoulder line (y=335..420)
for y in range(335, 420):
    bi_arr[y, :368, 3] = 0
    bi_arr[y, 496:, 3] = 0
for y in range(420, 525):
    bi_arr[y, :392, 3] = 0
    bi_arr[y, 472:, 3] = 0
parts_canvas["body_inner"] = bi_arr

# 6. neck_shadow: soft crescent under chin
ns_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(ns_im).ellipse((404, 232, 460, 264), fill=(155, 118, 130, 110))
ns_im = ns_im.filter(ImageFilter.GaussianBlur(4))
parts_canvas["neck_shadow"] = np.array(ns_im)

# 7. bodice: align scale to master (0.81 around center 432, 415 -> 432, 408)
parts_canvas["bodice"] = transform_canvas(imgs["bodice"], 0.91, 432, 418, 432, 418)

# 8. face_base & ears (zero overlap: clean Nano Banana 3 face_base + isolated ears_only)
fe = imgs["face_ears"]
parts_canvas["face_base"] = imgs["face_base_clean"].copy()
ea = imgs["ears_only"]
ear_r = place_scaled_part(ea, (226, 400, 300, 606), 381, 212, 0.31)
ear_l = place_scaled_part(ea, (564, 397, 638, 603), 483, 212, 0.31)
# Add skin-tone inner bridge behind face_base (zIndex 10-11 < 12) so head turns never expose an ear-face gap
skin_col = tuple(int(c) for c in imgs["face_base_clean"][195, 432, :3]) + (255,)
er_im = Image.fromarray(ear_r)
ImageDraw.Draw(er_im).polygon([(378, 186), (395, 186), (395, 214), (382, 214)], fill=skin_col)
er_im = Image.alpha_composite(er_im, Image.fromarray(ear_r))
el_im = Image.fromarray(ear_l)
ImageDraw.Draw(el_im).polygon([(469, 186), (486, 186), (482, 214), (469, 214)], fill=skin_col)
el_im = Image.alpha_composite(el_im, Image.fromarray(ear_l))
parts_canvas["ear_R"] = np.array(er_im)
parts_canvas["ear_L"] = np.array(el_im)

# 9. side_accessories -> align to master using rose_bow landmark (582, 301) -> (514, 175) at scale 0.46
sa_aligned = transform_canvas(imgs["side_accessories"], 0.46, 582, 301, 514, 175)

# Extract crown† (y < 126, x < 448)
crown_mask = (np.arange(H)[:, None] < 126) & (np.arange(W)[None, :] < 448)
crown_arr = np.where(crown_mask[:, :, None], sa_aligned, 0).astype(np.uint8)
# Place un-mirrored crown on LEFT top of the head (matching master sheet)
cy_c0, cy_c1 = 48, 128
cx_c0, cx_c1 = 355, 452
crown_crop = Image.fromarray(crown_arr[cy_c0:cy_c1, cx_c0:cx_c1])
crown_crop = crown_crop.resize((int(crown_crop.width * 1.14), int(crown_crop.height * 1.14)), Image.Resampling.LANCZOS)
crown_placed = Image.new("RGBA", (W, H), (0, 0, 0, 0))
crown_placed.paste(crown_crop, (336, 26), crown_crop)
parts_canvas["crown"] = np.array(crown_placed)

# Extract hair_rose_bow_L† (single-sided on viewer's right: x=482..546, y=110..242)
parts_canvas["hair_rose_bow_L"] = mask_region(sa_aligned, 482, 110, 546, 242)

# Remaining side locks (exclude crown only; DO NOT punch hole behind rose_bow so hair_side_L stays continuous!)
side_rem = sa_aligned.copy()
side_rem[crown_mask] = 0
# Also fill/blend hair_side_R & hair_side_L continuously with back_hair behind the cheeks
hsr = mask_region(side_rem, 240, 88, 432, 435)
# Shift hair_side_R +5px right so it hugs the cheek contour smoothly with zero seam
hsr_shifted = new_canvas()
hsr_shifted[:, 5:] = hsr[:, :-5]
parts_canvas["hair_side_R"] = hsr_shifted
parts_canvas["hair_side_L"] = mask_region(side_rem, 432, 88, 624, 435)

# 10. hair_bangs
parts_canvas["hair_bangs"] = imgs["hair_bangs"].copy()

# 11. Facial micro-layers
m = imgs["master"]

# Nose & mouth_closed from Nano Banana 3 soft rose-brown lineart
mn = imgs["mouth_nose_soft"]
parts_canvas["nose"] = place_scaled_part(mn, (425, 586, 433, 600), 432, 212, 0.38)
parts_canvas["mouth_closed"] = place_scaled_part(mn, (395, 642, 469, 656), 432, 229, 0.32)

# Mouth pout (small O/U shape centered at 432, 231)
pout_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(pout_im).ellipse((427, 227, 437, 236), fill=(215, 110, 128, 230), outline=(72, 42, 48, 255), width=2)
parts_canvas["mouth_pout"] = np.array(pout_im)

# Downscale happy_face onto master face coordinates
hf = imgs["happy_face"]
def bbox_of(arr, x0, y0, x1, y1):
    sub = arr[y0:y1, x0:x1, 3]
    ys, xs = np.where(sub > 20)
    return x0 + int(xs.min()), y0 + int(ys.min()), x0 + int(xs.max()) + 1, y0 + int(ys.max()) + 1

h_er = bbox_of(hf, 100, 410, 360, 600)
h_el = bbox_of(hf, 500, 410, 760, 600)
h_eye_dist = ((h_el[0] + h_el[2]) / 2) - ((h_er[0] + h_er[2]) / 2)
scale = 62.0 / h_eye_dist  # match master 62px eye-to-eye distance



parts_canvas["eye_R_closed"] = place_scaled_part(hf, h_er, 401, 194, scale)
parts_canvas["eye_L_closed"] = place_scaled_part(hf, h_el, 463, 194, scale)

h_br = bbox_of(hf, 100, 370, 360, 440)
h_bl = bbox_of(hf, 500, 370, 760, 440)
parts_canvas["brow_R"] = place_scaled_part(hf, h_br, 401, 173, scale)
parts_canvas["brow_L"] = place_scaled_part(hf, h_bl, 463, 173, scale)

h_mo = bbox_of(hf, 330, 740, 535, 870)
mouth_scaled = place_scaled_part(hf, h_mo, 432, 232, scale * 0.88)
mr, mg, mb, ma = mouth_scaled[:,:,0].astype(int), mouth_scaled[:,:,1].astype(int), mouth_scaled[:,:,2].astype(int), mouth_scaled[:,:,3]
teeth_mask = (ma > 30) & (mr > 205) & (mg > 195) & (mb > 195)
tongue_mask = (ma > 30) & (mr > 170) & (mr - mb > 35) & (~teeth_mask)
lip_mask = (ma > 30) & (mr < 115) & (mg < 85) & (mb < 85)
cav_mask = ma > 30

parts_canvas["mouth_cavity"] = np.where(cav_mask[:,:,None], np.array([105, 38, 48, 255], dtype=np.uint8), 0).astype(np.uint8)
parts_canvas["mouth_cavity"][:,:,3] = np.where(cav_mask, ma, 0)
parts_canvas["mouth_tongue"] = np.where(tongue_mask[:,:,None], mouth_scaled, 0).astype(np.uint8)
parts_canvas["mouth_teeth"] = np.where(teeth_mask[:,:,None], mouth_scaled, 0).astype(np.uint8)
parts_canvas["mouth_lip_open"] = np.where(lip_mask[:,:,None], mouth_scaled, 0).astype(np.uint8)

# Eyes: magenta / ruby-pink iris + sclera + highlights + starry + lashes + crease
for side, cx, cy, x0, x1 in [("R", 401, 194, 380, 424), ("L", 463, 194, 440, 484)]:
    y0, y1 = 172, 214
    sub_m = m[y0:y1, x0:x1]
    sub_f = fe[y0:y1, x0:x1]
    diff_e = np.abs(sub_m[:,:,:3].astype(int) - sub_f[:,:,:3].astype(int)).max(axis=2) > 16
    r, g, b = sub_m[:,:,0].astype(int), sub_m[:,:,1].astype(int), sub_m[:,:,2].astype(int)

    # Sclera
    sclera_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sclera_im).ellipse((cx - 14, cy - 9, cx + 14, cy + 9), fill=(252, 248, 252, 255))
    parts_canvas[f"eye_{side}_sclera"] = np.array(sclera_im)

    # Magenta/ruby-pink iris
    iris_mask = diff_e & (r - g > 20) & (r > 100)
    iris_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(iris_im)
    idraw.ellipse((cx - 9, cy - 11, cx + 9, cy + 11), fill=(176, 38, 98, 255), outline=(68, 18, 44, 255), width=1)
    idraw.ellipse((cx - 6, cy - 5, cx + 6, cy + 7), fill=(224, 68, 138, 255))
    idraw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(58, 14, 38, 255))
    real_iris = new_canvas()
    real_iris[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
    real_iris[y0:y1, x0:x1, 3] = np.where(iris_mask, 255, 0)
    parts_canvas[f"eye_{side}_iris"] = np.array(Image.alpha_composite(iris_im, Image.fromarray(real_iris)))

    # Highlights
    hm_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hm_im).ellipse((cx - 6, cy - 8, cx - 1, cy - 3), fill=(255, 255, 255, 245))
    parts_canvas[f"eye_{side}_highlight_main"] = np.array(hm_im)

    hs_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hs_im).ellipse((cx + 2, cy + 3, cx + 6, cy + 7), fill=(255, 232, 246, 225))
    parts_canvas[f"eye_{side}_highlight_sub"] = np.array(hs_im)

    # Starry
    st_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(st_im).polygon(
        [(cx, cy-6), (cx+2, cy-2), (cx+6, cy), (cx+2, cy+2), (cx, cy+6), (cx-2, cy+2), (cx-6, cy), (cx-2, cy-2)],
        fill=(255, 245, 195, 240),
    )
    parts_canvas[f"eye_{side}_starry"] = np.array(st_im)

    # Upper lashes
    lu_c = new_canvas()
    dark_e = diff_e & (r < 95) & (g < 80) & (b < 95)
    lu_mask = dark_e.copy()
    lu_mask[(cy - y0):, :] = False
    lu_mask[:max(0, (cy - 13) - y0), :] = False
    lu_c[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
    lu_c[y0:y1, x0:x1, 3] = np.where(lu_mask, 255, 0)
    parts_canvas[f"eye_{side}_lashes_upper"] = lu_c

    # Lower lashes
    ll_c = new_canvas()
    ll_mask = diff_e.copy() & (r < 165)
    ll_mask[:max(0, (cy + 9) - y0), :] = False
    if ll_mask.sum() > 3:
        ll_c[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
        ll_c[y0:y1, x0:x1, 3] = np.where(ll_mask, 220, 0)
    else:
        ll_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ll_im).arc((cx - 11, cy + 4, cx + 11, cy + 13), start=15, end=165, fill=(75, 42, 54, 210), width=2)
        ll_c = np.array(ll_im)
    parts_canvas[f"eye_{side}_lashes_lower"] = ll_c

    # Crease
    cr_c = new_canvas()
    cr_mask = diff_e.copy()
    cr_mask[max(0, (cy - 13) - y0):, :] = False
    if cr_mask.sum() > 2:
        cr_c[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
        cr_c[y0:y1, x0:x1, 3] = np.where(cr_mask, 220, 0)
    else:
        cr_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(cr_im).arc((cx - 12, cy - 16, cx + 12, cy - 8), start=195, end=345, fill=(105, 72, 85, 200), width=1)
        cr_c = np.array(cr_im)
    parts_canvas["eye_{}_crease".format(side)] = cr_c

# 12. Part table from character0.md §6 (45 slots, zIndex 0..44)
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
    ("neck_choker_pendant", "accessory", 9, 8, 8, [0.5, 0.15]),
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
    ("hair_rose_bow_L", "accessory", 43, 6, 6, [0.5, 0.35]),
    ("crown", "accessory", 44, 8, 6, [0.5, 0.8]),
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
    "name": "Silver Crown (Royalty of the Night)",
    "canvasWidth": W,
    "canvasHeight": H,
    "partCount": len(manifest_parts),
    "anchors": {
        "bodyPivot": [432, 470],
        "neckPivot": [432, 275],
        "headPivot": [432, 250],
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

sanity_path = "artifacts/file_generation/ttl=63d/intermediate/silver_crown_sanity_composite.png"
sanity.save(sanity_path)

# Contract assertions from character0.md §5
N = len(PART_TABLE)
assert len(manifest_parts) == N, f"Count mismatch: {len(manifest_parts)} != {N}"
z_set = [p["zIndex"] for p in manifest_parts]
assert z_set == list(range(N)), "zIndex gap or duplicate!"
for forbidden in ("back_bow_R.png", "neck_choker_pendant_R.png", "hair_rose_bow_R.png", "crown_R.png", "hair_bangs_R.png"):
    assert not os.path.exists(os.path.join(OUT_PARTS, forbidden)), f"Forbidden mirror twin: {forbidden}"

print(f"SUCCESS: Extracted {N} parts (zIndex 0..{N-1}), saved rig.json & silver_crown_sanity_composite.png")

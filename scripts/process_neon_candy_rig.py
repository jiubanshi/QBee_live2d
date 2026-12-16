import json
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 864, 1152
PAD = 8

TOOL_GEN = "/working_dir/c_c6ea3e535d1c52f8/user_uploaded_files/ttl=63d/tool_generated"
OUT_MODEL = "assets/neon_candy_model"
OUT_PARTS = os.path.join(OUT_MODEL, "parts")
os.makedirs(OUT_PARTS, exist_ok=True)
INTERMEDIATE_DIR = "/working_dir/c_c6ea3e535d1c52f8/artifacts/file_generation/ttl=63d/intermediate"
os.makedirs(INTERMEDIATE_DIR, exist_ok=True)

SHEETS = {
    "master": f"{TOOL_GEN}/watermarked_img_15527741861258615991.png",
    "back_hair": f"{TOOL_GEN}/watermarked_img_17973305827630645302.png",
    "arms": f"{TOOL_GEN}/watermarked_img_4573150649603896116.png",
    "arms_wave": f"{TOOL_GEN}/watermarked_img_1043495976385705337.png",
    "body_inner": f"{TOOL_GEN}/watermarked_img_14289992604194186891.png",
    "back_jacket": f"{TOOL_GEN}/watermarked_img_10356422533490586318.png",
    "face_base": f"{TOOL_GEN}/watermarked_img_2747298281349791542.png",
    "ears": f"{TOOL_GEN}/watermarked_img_16182967188754805458.png",
    "bangs_sg": f"{TOOL_GEN}/watermarked_img_17978791108677639618.png",
    "hair_side": f"{TOOL_GEN}/watermarked_img_17149654579033737763.png",
    "happy_face": f"{TOOL_GEN}/watermarked_img_4509746258619700915.png",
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


parts_canvas = {}

# 1. back_hair (y >= 112) & bun_top (y < 120)
bh = imgs["back_hair"].copy()
parts_canvas["back_hair"] = mask_region(bh, 0, 112, W, H)
parts_canvas["bun_top"] = mask_region(bh, 0, 0, W, 120)

# 2. back_jacket (y >= 305, trimmed outer sleeve cuffs) & neck_choker (y < 305)
bj = imgs["back_jacket"].copy()
parts_canvas["neck_choker"] = mask_region(bj, 390, 260, 474, 305)
bj_body = mask_region(bj, 240, 305, 624, 530)
# Composite outer shoulder/collar pixels from master (x < 355 or x > 509, y=310..445) so zero gap
m_arr = imgs["master"]
m_collar = new_canvas()
m_collar[310:445, 240:356] = m_arr[310:445, 240:356]
m_collar[310:445, 508:624] = m_arr[310:445, 508:624]
mcr, mcg, mcb, mca = m_collar[:,:,0].astype(int), m_collar[:,:,1].astype(int), m_collar[:,:,2].astype(int), m_collar[:,:,3]
mc_skin = (mca > 10) & (mcr > 125) & (mcr - mcb > 28) & (mcg > 70)
m_collar[mc_skin, 3] = 0
bj_body = np.array(Image.alpha_composite(Image.fromarray(bj_body), Image.fromarray(m_collar)))
for y in range(410, 530):
    bj_body[y, :325, 3] = 0
    bj_body[y, 539:, 3] = 0
parts_canvas["back_jacket"] = bj_body

# 3. arms (arm_R left half, arm_L right half)
parts_canvas["arm_R"] = mask_region(imgs["arms"], 0, 0, 432, H)
parts_canvas["arm_L"] = mask_region(imgs["arms"], 432, 0, W, H)

# 4. body_inner: extend neck +24px upward into jawline
body_im = Image.fromarray(imgs["body_inner"])
draw_b = ImageDraw.Draw(body_im)
neck_col = tuple(int(c) for c in imgs["body_inner"][275, 432, :3])
draw_b.polygon([(416, 272), (419, 232), (445, 232), (448, 272)], fill=neck_col + (255,))
body_im = Image.alpha_composite(body_im, Image.fromarray(imgs["body_inner"]))
parts_canvas["body_inner"] = np.array(body_im)

# 5. neck_shadow: soft crescent under chin
ns_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(ns_im).ellipse((405, 242, 459, 272), fill=(95, 50, 38, 125))
ns_im = ns_im.filter(ImageFilter.GaussianBlur(4))
parts_canvas["neck_shadow"] = np.array(ns_im)

# 6. bodice: ONLY the black glossy latex bodysuit & pants (zero tan skin, zero rectangular cut!)
bi_src = imgs["body_inner"]
br_i, bg_i, bb_i, ba_i = bi_src[:,:,0].astype(int), bi_src[:,:,1].astype(int), bi_src[:,:,2].astype(int), bi_src[:,:,3]
ys_i, xs_i = np.mgrid[0:H, 0:W]
is_skin_bi = (br_i > 125) & (br_i - bb_i > 28) & (bg_i > 70)
# Keep black/dark-grey/specular-white latex fabric from halter straps (y>=282) down to above boots (y<985)
is_latex = (ba_i > 15) & (ys_i >= 282) & (ys_i < 985) & (~is_skin_bi)
parts_canvas["bodice"] = np.where(is_latex[:, :, None], bi_src, 0).astype(np.uint8)

# 7. face_base & ears (with caramel-tan skin inner bridge)
fb = imgs["face_base"].copy()
parts_canvas["face_base"] = fb
ea = imgs["ears"]
ear_r = mask_region(ea, 0, 0, 432, H)
ear_l = mask_region(ea, 432, 0, W, H)
skin_col = tuple(int(c) for c in fb[195, 432, :3]) + (255,)
er_im = Image.fromarray(ear_r)
ImageDraw.Draw(er_im).polygon([(378, 198), (392, 198), (392, 228), (381, 228)], fill=skin_col)
er_im = Image.alpha_composite(er_im, Image.fromarray(ear_r))
el_im = Image.fromarray(ear_l)
ImageDraw.Draw(el_im).polygon([(472, 198), (486, 198), (483, 228), (472, 228)], fill=skin_col)
el_im = Image.alpha_composite(el_im, Image.fromarray(ear_l))
parts_canvas["ear_R"] = np.array(er_im)
parts_canvas["ear_L"] = np.array(el_im)

# 8. hair_side_R (left blue) & hair_side_L (right pink)
parts_canvas["hair_side_R"] = mask_region(imgs["hair_side"], 0, 0, 432, H)
parts_canvas["hair_side_L"] = mask_region(imgs["hair_side"], 432, 0, W, H)

# 9. hair_bangs & sunglasses†
bs = imgs["bangs_sg"]
br, bg, bb, ba = bs[:,:,0].astype(int), bs[:,:,1].astype(int), bs[:,:,2].astype(int), bs[:,:,3]
ys_grid, xs_grid = np.mgrid[0:H, 0:W]
in_sg_box = (ys_grid >= 112) & (ys_grid <= 165) & (xs_grid >= 364) & (xs_grid <= 499)
is_blue_hair = (bb - br > 22) & (bb > 110)
is_pink_hair = (br - bb > 15) & (br > 170) & (bg < 195)
sg_mask = (ba > 20) & in_sg_box & (~is_blue_hair) & (~is_pink_hair)
parts_canvas["sunglasses"] = np.where(sg_mask[:, :, None], bs, 0).astype(np.uint8)

bangs_clean = bs.copy()
bangs_clean[166:, 390:474, 3] = 0
parts_canvas["hair_bangs"] = bangs_clean

# 10. Facial micro-layers extracted directly from master (preserving exact likeness!)
m = imgs["master"]

# Nose from master (424..439, 208..224)
nose_arr = new_canvas()
n_sub = m[208:224, 424:439]
nf_sub = fb[208:224, 424:439]
n_diff = np.abs(n_sub[:,:,:3].astype(int) - nf_sub[:,:,:3].astype(int)).max(axis=2) > 16
nose_arr[208:224, 424:439, :3] = n_sub[:,:,:3]
nose_arr[208:224, 424:439, 3] = np.where(n_diff, 255, 0)
if n_diff.sum() < 5:
    nose_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(nose_im).line([(432, 212), (430, 218), (433, 219)], fill=(88, 46, 36, 220), width=2)
    nose_arr = np.array(nose_im)
parts_canvas["nose"] = nose_arr

# Mouth closed (purple lipstick!) directly from master (416..447, 226..249)
mc_arr = new_canvas()
mc_sub = m[226:249, 416:447]
fb_sub = fb[226:249, 416:447]
mc_diff = np.abs(mc_sub[:,:,:3].astype(int) - fb_sub[:,:,:3].astype(int)).max(axis=2) > 16
mc_arr[226:249, 416:447, :3] = mc_sub[:,:,:3]
mc_arr[226:249, 416:447, 3] = np.where(mc_diff, 255, 0)
parts_canvas["mouth_closed"] = mc_arr

# Mouth pout (purple lipstick O/U shape)
pout_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(pout_im).ellipse((426, 232, 438, 242), fill=(142, 48, 168, 240), outline=(58, 18, 72, 255), width=2)
parts_canvas["mouth_pout"] = np.array(pout_im)

# Happy face extraction -> scale to match master 63px eye-to-eye distance
hf = imgs["happy_face"]
hr, hg, hb, ha = hf[:,:,0].astype(int), hf[:,:,1].astype(int), hf[:,:,2].astype(int), hf[:,:,3]
is_skin = (ha > 10) & (hr > 140) & (hg > 85) & (hg < 175) & (hb > 55) & (hb < 145) & (hr - hb > 32)
hf_clean = hf.copy()
hf_clean[is_skin, 3] = 0

h_er = (50, 410, 325, 550)
h_el = (537, 410, 809, 551)
h_eye_dist = ((h_el[0] + h_el[2]) / 2) - ((h_er[0] + h_er[2]) / 2)
scale = 63.0 / h_eye_dist

parts_canvas["eye_R_closed"] = place_scaled_part(hf_clean, h_er, 400, 190, scale)
parts_canvas["eye_L_closed"] = place_scaled_part(hf_clean, h_el, 463, 190, scale)

h_br = (70, 339, 343, 409)
h_bl = (520, 339, 789, 409)
parts_canvas["brow_R"] = place_scaled_part(hf_clean, h_br, 400, 173, scale)
parts_canvas["brow_L"] = place_scaled_part(hf_clean, h_bl, 463, 173, scale)

h_mo = (285, 720, 578, 959)
mouth_scaled = place_scaled_part(hf_clean, h_mo, 432, 238, scale * 0.85)
mr, mg, mb, ma = mouth_scaled[:,:,0].astype(int), mouth_scaled[:,:,1].astype(int), mouth_scaled[:,:,2].astype(int), mouth_scaled[:,:,3]
teeth_mask = (ma > 30) & (mr > 205) & (mg > 195) & (mb > 195)
tongue_mask = (ma > 30) & (mr > 165) & (mr - mb > 30) & (~teeth_mask)
lip_mask = (ma > 30) & (~teeth_mask) & (~tongue_mask) & ((mr < 115) | (mb > mg + 20))
cav_mask = ma > 30

parts_canvas["mouth_cavity"] = np.where(cav_mask[:,:,None], np.array([92, 32, 46, 255], dtype=np.uint8), 0).astype(np.uint8)
parts_canvas["mouth_cavity"][:,:,3] = np.where(cav_mask, ma, 0)
parts_canvas["mouth_tongue"] = np.where(tongue_mask[:,:,None], mouth_scaled, 0).astype(np.uint8)
parts_canvas["mouth_teeth"] = np.where(teeth_mask[:,:,None], mouth_scaled, 0).astype(np.uint8)
parts_canvas["mouth_lip_open"] = np.where(lip_mask[:,:,None], mouth_scaled, 0).astype(np.uint8)

# Eyes extracted directly from master (almond golden-yellow iris, winged black eyeliner, vivid purple eyeshadow!)
for side, cx, cy, x0, x1 in [("R", 400, 190, 378, 428), ("L", 463, 190, 435, 485)]:
    y0, y1 = 173, 212
    sub_m = m[y0:y1, x0:x1]
    sub_f = fb[y0:y1, x0:x1]
    diff_e = np.abs(sub_m[:,:,:3].astype(int) - sub_f[:,:,:3].astype(int)).max(axis=2) > 18
    r, g, b = sub_m[:,:,0].astype(int), sub_m[:,:,1].astype(int), sub_m[:,:,2].astype(int)

    # Sclera (almond-shaped eye white)
    sclera_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sclera_im).ellipse((cx - 14, cy - 7, cx + 14, cy + 7), fill=(252, 249, 246, 255))
    parts_canvas[f"eye_{side}_sclera"] = np.array(sclera_im)

    # Golden-yellow iris directly from master
    is_iris = diff_e & (r > 135) & (g > 95) & (r - b > 35)
    is_pupil = diff_e & (np.arange(y0, y1)[:, None] >= cy - 4) & (np.arange(y0, y1)[:, None] <= cy + 4) & (np.abs(np.arange(x0, x1)[None, :] - cx) <= 4) & (r < 90)
    iris_c = new_canvas()
    iris_c[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
    iris_c[y0:y1, x0:x1, 3] = np.where(is_iris | is_pupil, 255, 0)
    # Fallback base behind extracted iris so no pinholes
    iris_base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(iris_base).ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(210, 148, 32, 255))
    parts_canvas[f"eye_{side}_iris"] = np.array(Image.alpha_composite(iris_base, Image.fromarray(iris_c)))

    # Highlights
    hm_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hm_im).ellipse((cx - 4, cy - 5, cx - 1, cy - 2), fill=(255, 255, 255, 248))
    parts_canvas[f"eye_{side}_highlight_main"] = np.array(hm_im)

    hs_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hs_im).ellipse((cx + 2, cy + 2, cx + 4, cy + 4), fill=(255, 245, 210, 230))
    parts_canvas[f"eye_{side}_highlight_sub"] = np.array(hs_im)

    # Starry
    st_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(st_im).polygon(
        [(cx, cy-5), (cx+2, cy-2), (cx+5, cy), (cx+2, cy+2), (cx, cy+5), (cx-2, cy+2), (cx-5, cy), (cx-2, cy-2)],
        fill=(255, 248, 175, 245),
    )
    parts_canvas[f"eye_{side}_starry"] = np.array(st_im)

    # Upper lashes + winged eyeliner + purple eyeshadow directly from master
    is_purple = diff_e & (b > g + 12) & (r + g + b < 460)
    is_dark = diff_e & (r < 120) & (g < 95)
    lu_mask = (is_dark | is_purple) & (~is_pupil)
    lu_mask[(cy + 4 - y0):, :] = False
    lu_c = new_canvas()
    lu_c[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
    lu_c[y0:y1, x0:x1, 3] = np.where(lu_mask, 255, 0)
    parts_canvas[f"eye_{side}_lashes_upper"] = lu_c

    # Lower lashes directly from master (y >= cy + 4)
    ll_mask = is_dark.copy()
    ll_mask[:(cy + 4 - y0), :] = False
    ll_c = new_canvas()
    if ll_mask.sum() > 3:
        ll_c[y0:y1, x0:x1, :3] = sub_m[:,:,:3]
        ll_c[y0:y1, x0:x1, 3] = np.where(ll_mask, 235, 0)
    else:
        ll_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ll_im).arc((cx - 11, cy + 2, cx + 11, cy + 9), start=15, end=165, fill=(45, 22, 32, 230), width=2)
        ll_c = np.array(ll_im)
    parts_canvas[f"eye_{side}_lashes_lower"] = ll_c

    # Crease
    cr_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(cr_im).arc((cx - 12, cy - 12, cx + 12, cy - 5), start=195, end=345, fill=(85, 42, 68, 200), width=1)
    parts_canvas[f"eye_{side}_crease"] = np.array(cr_im)

# 11. Part table (43 slots, zIndex 0..42)
PART_TABLE = [
    ("back_hair", "hair", 0, 16, 14, [0.5, 0.25]),
    ("back_jacket", "accessory", 1, 12, 12, [0.5, 0.25]),
    ("arm_R", "body", 2, 10, 14, [0.85, 0.08]),
    ("arm_L", "body", 3, 10, 14, [0.15, 0.08]),
    ("body_inner", "body", 4, 16, 36, [0.5, 0.28]),
    ("neck_shadow", "body", 5, 6, 4, [0.5, 0.2]),
    ("bodice", "body", 6, 14, 12, [0.5, 0.5]),
    ("neck_choker", "accessory", 7, 8, 4, [0.5, 0.5]),
    ("ear_R", "head", 8, 4, 4, [0.9, 0.4]),
    ("ear_L", "head", 9, 4, 4, [0.1, 0.4]),
    ("face_base", "head", 10, 14, 14, [0.5, 0.88]),
    ("nose", "face", 11, 2, 2, [0.5, 0.5]),
    ("eye_R_sclera", "face", 12, 8, 4, [0.5, 0.5]),
    ("eye_L_sclera", "face", 13, 8, 4, [0.5, 0.5]),
    ("eye_R_iris", "face", 14, 6, 6, [0.5, 0.5]),
    ("eye_L_iris", "face", 15, 6, 6, [0.5, 0.5]),
    ("eye_R_highlight_sub", "face", 16, 4, 4, [0.5, 0.5]),
    ("eye_R_highlight_main", "face", 17, 4, 4, [0.5, 0.5]),
    ("eye_L_highlight_sub", "face", 18, 4, 4, [0.5, 0.5]),
    ("eye_L_highlight_main", "face", 19, 4, 4, [0.5, 0.5]),
    ("eye_R_starry", "face", 20, 4, 4, [0.5, 0.5]),
    ("eye_L_starry", "face", 21, 4, 4, [0.5, 0.5]),
    ("eye_R_lashes_lower", "face", 22, 6, 2, [0.5, 0.5]),
    ("eye_L_lashes_lower", "face", 23, 6, 2, [0.5, 0.5]),
    ("eye_R_lashes_upper", "face", 24, 8, 4, [0.5, 0.5]),
    ("eye_L_lashes_upper", "face", 25, 8, 4, [0.5, 0.5]),
    ("eye_R_crease", "face", 26, 6, 2, [0.5, 0.5]),
    ("eye_L_crease", "face", 27, 6, 2, [0.5, 0.5]),
    ("eye_R_closed", "face", 28, 8, 4, [0.5, 0.5]),
    ("eye_L_closed", "face", 29, 8, 4, [0.5, 0.5]),
    ("mouth_cavity", "face", 30, 8, 6, [0.5, 0.5]),
    ("mouth_tongue", "face", 31, 6, 4, [0.5, 0.5]),
    ("mouth_teeth", "face", 32, 6, 2, [0.5, 0.5]),
    ("mouth_lip_open", "face", 33, 8, 6, [0.5, 0.5]),
    ("mouth_pout", "face", 34, 8, 6, [0.5, 0.5]),
    ("mouth_closed", "face", 35, 8, 4, [0.5, 0.5]),
    ("brow_R", "face", 36, 8, 2, [0.5, 0.5]),
    ("brow_L", "face", 37, 8, 2, [0.5, 0.5]),
    ("hair_side_R", "hair", 38, 10, 14, [0.5, 0.08]),
    ("hair_side_L", "hair", 39, 10, 14, [0.5, 0.08]),
    ("hair_bangs", "hair", 40, 14, 12, [0.5, 0.15]),
    ("bun_top", "hair", 41, 8, 6, [0.5, 0.85]),
    ("sunglasses", "accessory", 42, 8, 6, [0.5, 0.5]),
]

# Adjust head-to-body ratio (~7.3 heads tall, sleek statuesque proportions)
def scale_canvas_around(arr, scale, ax=432, ay=266):
    ys, xs = np.where(arr[:, :, 3] > 2)
    if len(xs) == 0:
        return arr
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    crop = Image.fromarray(arr[y0:y1, x0:x1])
    nw = max(2, int(round(crop.width * scale)))
    nh = max(2, int(round(crop.height * scale)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    px = int(round(ax - (ax - x0) * scale))
    py = int(round(ay - (ay - y0) * scale))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(resized, (px, py), resized)
    return np.array(out)

HEAD_SCALE = 0.86
HEAD_IDS = {
    "back_hair", "bun_top", "sunglasses", "hair_bangs", "hair_side_R", "hair_side_L",
    "ear_R", "ear_L", "face_base", "nose", "brow_R", "brow_L",
    "eye_R_sclera", "eye_L_sclera", "eye_R_iris", "eye_L_iris",
    "eye_R_highlight_sub", "eye_R_highlight_main", "eye_L_highlight_sub", "eye_L_highlight_main",
    "eye_R_starry", "eye_L_starry", "eye_R_lashes_lower", "eye_L_lashes_lower",
    "eye_R_lashes_upper", "eye_L_lashes_upper", "eye_R_crease", "eye_L_crease",
    "eye_R_closed", "eye_L_closed", "mouth_cavity", "mouth_tongue", "mouth_teeth",
    "mouth_lip_open", "mouth_pout", "mouth_closed",
}
for hid in HEAD_IDS:
    parts_canvas[hid] = scale_canvas_around(parts_canvas[hid], HEAD_SCALE, 432, 266)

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
        "file": f"parts/{pid}.png",
        "src": f"./model/parts/{pid}.png",
    })

rig = {
    "name": "Neon Candy (霓虹甜心)",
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

# Waving arms (arm_R_wave from left half of arms_wave, arm_L_wave mirrored around x=432)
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

with open(os.path.join(OUT_MODEL, "rig.json"), "w", encoding="utf-8") as f:
    json.dump(rig, f, indent=2, ensure_ascii=False)

sanity_path = f"{INTERMEDIATE_DIR}/neon_candy_sanity_composite.png"
sanity.save(sanity_path)

N = len(PART_TABLE)
assert len(manifest_parts) == N, f"Count mismatch: {len(manifest_parts)} != {N}"
z_set = [p["zIndex"] for p in manifest_parts]
assert z_set == list(range(N)), "zIndex gap or duplicate!"
for forbidden in ("sunglasses_R.png", "sunglasses_L.png", "hair_bangs_R.png", "bun_top_R.png", "neck_choker_R.png"):
    assert not os.path.exists(os.path.join(OUT_PARTS, forbidden)), f"Forbidden mirror twin: {forbidden}"

print(f"SUCCESS: Extracted {N} parts (zIndex 0..{N-1}), saved rig.json & {sanity_path}")

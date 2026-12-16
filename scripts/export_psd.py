import json
import os
import struct
import numpy as np
from PIL import Image

MODEL_DIR = "artifacts/file_generation/ttl=63d/intermediate/model"
SANITY_PNG = "artifacts/file_generation/ttl=63d/intermediate/sanity_composite.png"
OUT_PSD = "artifacts/file_generation/ttl=63d/output/pink_demon_rig.psd"

with open(os.path.join(MODEL_DIR, "rig.json")) as f:
    rig = json.load(f)

W = rig["canvasWidth"]   # 864
H = rig["canvasHeight"]  # 1152
parts = sorted(rig["parts"], key=lambda p: p["zIndex"])  # bottom-to-top 0..45

HIDDEN_BY_DEFAULT = {
    "eye_R_closed", "eye_L_closed",
    "eye_R_starry", "eye_L_starry",
    "mouth_cavity", "mouth_tongue", "mouth_teeth",
    "mouth_lip_open", "mouth_pout",
}


def pack_pascal_str_4(name: str) -> bytes:
    b = name.encode("ascii", errors="replace")[:255]
    raw = bytes([len(b)]) + b
    pad = (4 - (len(raw) % 4)) % 4
    return raw + b"\x00" * pad


def pack_luni_block(name: str) -> bytes:
    u16 = name.encode("utf-16-be")
    char_count = len(name)
    data = struct.pack(">I", char_count) + u16
    if len(data) % 2 != 0:
        data += b"\x00"
    # Pad extra data to 4 bytes
    while len(data) % 4 != 0:
        data += b"\x00"
    return b"8BIMluni" + struct.pack(">I", len(data)) + data


layer_records = bytearray()
channel_image_data = bytearray()

# Layer count (int16)
layer_records.extend(struct.pack(">h", len(parts)))

for p in parts:
    pid = p["id"]
    b = p["bounds"]
    x0, y0, w, h = b["x"], b["y"], b["w"], b["h"]
    x1, y1 = x0 + w, y0 + h

    im = Image.open(os.path.join(MODEL_DIR, "parts", f"{pid}.png")).convert("RGBA")
    assert im.size == (w, h), f"{pid} size mismatch {im.size} != {(w, h)}"
    arr = np.array(im, dtype=np.uint8)  # (h, w, 4): R, G, B, A

    # Channel order for PSD: -1 (A), 0 (R), 1 (G), 2 (B)
    ch_arrays = [
        (-1, arr[:, :, 3]),
        (0, arr[:, :, 0]),
        (1, arr[:, :, 1]),
        (2, arr[:, :, 2]),
    ]

    # Bounding box: top, left, bottom, right
    layer_records.extend(struct.pack(">iiii", y0, x0, y1, x1))
    # Number of channels
    layer_records.extend(struct.pack(">H", 4))

    for ch_id, ch_data in ch_arrays:
        raw_bytes = ch_data.tobytes()
        # 2 bytes compression (0 = raw) + pixel data
        ch_len = 2 + len(raw_bytes)
        layer_records.extend(struct.pack(">hI", ch_id, ch_len))
        channel_image_data.extend(struct.pack(">H", 0))
        channel_image_data.extend(raw_bytes)

    # Blend mode signature '8BIM', key 'norm', opacity 255, clipping 0, flags, filler 0
    flags = 0x02 if pid in HIDDEN_BY_DEFAULT else 0x00  # bit 1 = visible(0)/hidden(1)
    layer_records.extend(b"8BIMnorm")
    layer_records.extend(struct.pack(">BBBB", 255, 0, flags, 0))

    # Extra data field
    extra = bytearray()
    extra.extend(struct.pack(">I", 0))  # Layer mask data length = 0
    extra.extend(struct.pack(">I", 0))  # Blending ranges length = 0
    extra.extend(pack_pascal_str_4(pid))
    extra.extend(pack_luni_block(pid))

    layer_records.extend(struct.pack(">I", len(extra)))
    layer_records.extend(extra)

# Layer info section: length (rounded up to even) + layer_records + channel_image_data
layer_info = bytes(layer_records) + bytes(channel_image_data)
if len(layer_info) % 2 != 0:
    layer_info += b"\x00"

layer_and_mask = bytearray()
layer_and_mask.extend(struct.pack(">I", len(layer_info)))
layer_and_mask.extend(layer_info)
# Global layer mask info length = 0
layer_and_mask.extend(struct.pack(">I", 0))

# Merged composite image data (RGBA planar, compression=0)
comp_im = Image.open(SANITY_PNG).convert("RGBA")
assert comp_im.size == (W, H)
comp_arr = np.array(comp_im, dtype=np.uint8)
# Flatten against white for RGB? No, keep straight RGBA planar channels (R, G, B, A)
merged_data = bytearray()
merged_data.extend(struct.pack(">H", 0))  # compression = 0 (raw)
for c in (0, 1, 2, 3):
    merged_data.extend(comp_arr[:, :, c].tobytes())

with open(OUT_PSD, "wb") as out:
    # 1. File Header (26 bytes): 8BPS, version=1, 6 reserved zeros, channels=4, H, W, depth=8, mode=3(RGB)
    out.write(b"8BPS")
    out.write(struct.pack(">H", 1))
    out.write(b"\x00" * 6)
    out.write(struct.pack(">HIIHH", 4, H, W, 8, 3))

    # 2. Color Mode Data Section (4 bytes length = 0)
    out.write(struct.pack(">I", 0))

    # 3. Image Resources Section (4 bytes length = 0)
    out.write(struct.pack(">I", 0))

    # 4. Layer and Mask Information Section
    out.write(struct.pack(">I", len(layer_and_mask)))
    out.write(layer_and_mask)

    # 5. Image Data Section
    out.write(merged_data)

print(f"Wrote {OUT_PSD} ({os.path.getsize(OUT_PSD) / (1024*1024):.2f} MB), {len(parts)} layers ({W}x{H} RGBA)")

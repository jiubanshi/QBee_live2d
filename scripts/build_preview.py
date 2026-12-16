import base64
import json
import os

import argparse
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
parser = argparse.ArgumentParser()
parser.add_argument("--char", choices=["pink_demon", "silver_crown", "blue_rose", "cyber_diva", "neon_candy", "all"], default="all")
args, _ = parser.parse_known_args()

CHAR_CONFIGS = {
    "pink_demon": {
        "model_dir": "assets/model",
        "out_html": "dist/pink_demon_rig_preview.html",
        "title": "Pink Demon — Live2D虚拟陪伴",
        "card_title": "Pink Demon — 暗夜女仆",
        "card_desc": "46 图层 · 独立呆毛 &amp; 恶魔角物理 · WebGL2 Stencil",
    },
    "silver_crown": {
        "model_dir": "assets/silver_crown_model",
        "out_html": "dist/silver_crown_rig_preview.html",
        "title": "Silver Crown — Live2D虚拟陪伴",
        "card_title": "Silver Crown — 暗夜皇室",
        "card_desc": "45 图层 · 皇家皇冠 &amp; 单侧玫瑰发饰 (†禁镜像) · WebGL2 Stencil",
    },
    "blue_rose": {
        "model_dir": "assets/blue_rose_model",
        "out_html": "dist/blue_rose_rig_preview.html",
        "title": "Blue Rose Cafe — Live2D虚拟陪伴",
        "card_title": "Blue Rose Cafe — 蓝玫瑰猫耳女仆",
        "card_desc": "46 图层 · 灵动猫耳 &amp; 猫尾物理 (†禁镜像) · WebGL2 Stencil",
    },
    "cyber_diva": {
        "model_dir": "assets/cyber_diva_model",
        "out_html": "dist/cyber_diva_rig_preview.html",
        "title": "Cyber Diva — Live2D虚拟陪伴",
        "card_title": "Cyber Diva — 虚拟歌姬",
        "card_desc": "44 图层 · 超长青绿双马尾 &amp; 领带耳机物理 · WebGL2 Stencil",
    },
    "neon_candy": {
        "model_dir": "assets/neon_candy_model",
        "out_html": "dist/neon_candy_rig_preview.html",
        "title": "Neon Candy — Live2D虚拟陪伴",
        "card_title": "Neon Candy — 霓虹甜心",
        "card_desc": "45 图层 · 蓝粉双色发 &amp; 墨镜弹簧物理 (†禁镜像) · WebGL2 Stencil",
    },
}

targets = list(CHAR_CONFIGS.keys()) if args.char == "all" else [args.char]
with open("assets/hand_grab_cursor.png", "rb") as hg_f:
    hand_grab_b64 = base64.b64encode(hg_f.read()).decode("ascii")

import io
def png_file_to_webp_data_uri(fpath, quality=85):
    try:
        from PIL import Image
        buf = io.BytesIO()
        Image.open(fpath).convert("RGBA").save(buf, format="WEBP", quality=quality, method=4)
        return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        with open(fpath, "rb") as pf:
            return "data:image/png;base64," + base64.b64encode(pf.read()).decode("ascii")

def load_rig_bundle(model_dir):
    with open(os.path.join(model_dir, "rig.json")) as f:
        r = json.load(f)
    for p in r["parts"]:
        png_path = os.path.join(model_dir, "parts", f"{p['id']}.png")
        with open(png_path, "rb") as pf:
            b64 = base64.b64encode(pf.read()).decode("ascii")
        p["dataUri"] = f"data:image/png;base64,{b64}"
    for wid, wmeta in r.get("waveArms", {}).items():
        png_path = os.path.join(model_dir, "parts", f"{wid}.png")
        with open(png_path, "rb") as pf:
            b64 = base64.b64encode(pf.read()).decode("ascii")
        wmeta["dataUri"] = f"data:image/png;base64,{b64}"
    r["fistArms"] = {}
    for side in ("L", "R"):
        fpath = os.path.join(model_dir, "parts", f"arm_{side}_fist.png")
        if os.path.exists(fpath):
            r["fistArms"][f"arm_{side}_fist"] = {"dataUri": png_file_to_webp_data_uri(fpath, quality=85)}
    return r

def load_runtime_bundle():
    modules = [
        "runtime/math_deformers.js",
        "runtime/verlet_physics.js",
        "runtime/rig_skeleton.js",
        "runtime/character_motion.js",
        "runtime/stencil_compositor.js",
    ]
    chunks = []
    for m in modules:
        with open(m, "r", encoding="utf-8") as mf:
            chunks.append(f"// === {m} ===\n" + mf.read())
    return "\n".join(chunks)

RUNTIME_BUNDLE = load_runtime_bundle()

all_rigs = {
    "silver_crown": load_rig_bundle("assets/silver_crown_model"),
    "pink_demon": load_rig_bundle("assets/model"),
    "blue_rose": load_rig_bundle("assets/blue_rose_model"),
    "cyber_diva": load_rig_bundle("assets/cyber_diva_model"),
    "neon_candy": load_rig_bundle("assets/neon_candy_model"),
}
char_rigs_json_str = json.dumps(all_rigs, separators=(",", ":"))

for char_key in targets:
    cfg = CHAR_CONFIGS[char_key]
    if args.char == "all" and char_key != "pink_demon":
        os.makedirs(os.path.dirname(cfg["out_html"]), exist_ok=True)
        stub = f'<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta http-equiv="refresh" content="0; url=pink_demon_rig_preview.html?char={char_key}"><script>location.replace("pink_demon_rig_preview.html?char={char_key}");</script><title>{cfg["title"]}</title></head><body></body></html>'
        with open(cfg["out_html"], "w", encoding="utf-8") as f:
            f.write(stub)
        print(f"Wrote {cfg['out_html']} (redirect -> pink_demon_rig_preview.html?char={char_key})")
        continue
    MODEL_DIR = cfg["model_dir"]
    OUT_HTML = cfg["out_html"]
    os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
    default_char_key = char_key
    with open("assets/stage_bgs.json") as bf:
        stage_bgs_str = bf.read()
    with open("assets/chibi_sprites.json") as cf:
        chibi_sprites_str = cf.read()

    html = f"""<!DOCTYPE html>
    <html lang="zh-CN">
    <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{cfg['title']}</title>
    <style>
      :root {{
        --bg: #121016;
        --stage-bg: radial-gradient(circle at 42% 38%, #261c2a 0%, #121016 72%);
        --panel: rgba(24, 20, 30, 0.94);
        --topbar: rgba(18, 15, 24, 0.96);
        --border: rgba(224, 144, 158, 0.24);
        --pink: #e0909e;
        --pink-bright: #f5b8c4;
        --crimson: #d43d59;
        --text: #f4eef1;
        --muted: #a698a2;
        --card-bg: rgba(255, 255, 255, 0.04);
      }}
      body.theme-sakura {{
        --bg: #261822;
        --stage-bg: radial-gradient(circle at 42% 38%, #47283b 0%, #22141e 75%);
        --panel: rgba(46, 28, 40, 0.92);
        --topbar: rgba(38, 22, 33, 0.96);
        --border: rgba(255, 182, 203, 0.32);
        --pink: #ff9ebb;
        --pink-bright: #ffd0df;
        --crimson: #e85582;
        --text: #fff5f8;
        --muted: #d4b2c0;
      }}
      body.theme-midnight {{
        --bg: #0c1220;
        --stage-bg: radial-gradient(circle at 42% 38%, #182542 0%, #0b101d 75%);
        --panel: rgba(15, 22, 38, 0.94);
        --topbar: rgba(11, 17, 30, 0.96);
        --border: rgba(125, 175, 255, 0.24);
        --pink: #8ab4f8;
        --pink-bright: #c2d9ff;
        --crimson: #4f7df3;
        --text: #eef3ff;
        --muted: #93a5c6;
      }}
      * {{ box-sizing: border-box; margin: 0; padding: 0; }}
      html, body {{
        width: 100%; height: 100%; overflow: hidden;
        background: var(--bg);
        color: var(--text);
        font-family: Inter, "PingFang SC", "Microsoft YaHei", -apple-system, sans-serif;
        font-size: 13px;
      }}
      .shell {{
        display: flex;
        flex-direction: column;
        width: 100%; height: 100%;
      }}
      /* Top Toolbar */
      .topbar {{
        min-height: 48px;
        height: auto;
        background: var(--topbar);
        border-bottom: 1px solid var(--border);
        padding: 6px 14px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 8px 10px;
        z-index: 20;
      }}
      .brand {{
        display: flex; align-items: center; gap: 9px; white-space: nowrap;
      }}
      .dot {{
        width: 8px; height: 8px; border-radius: 50%;
        background: #5eead4; box-shadow: 0 0 8px #5eead4;
      }}
      .brand-title {{ font-weight: 700; font-size: 13.5px; color: var(--pink-bright); }}
      .brand-sub {{ font-size: 11px; color: var(--muted); }}
      .top-actions {{
        display: flex; align-items: center; gap: 6px; overflow: visible; flex-wrap: wrap; justify-content: flex-end;
      }}
      .top-btn.icon-btn {{
        width: 32px; height: 32px; padding: 0; font-size: 16px;
        display: inline-flex; align-items: center; justify-content: center; border-radius: 9px;
      }}
      .top-btn {{
        background: var(--card-bg);
        border: 1px solid var(--border);
        color: var(--text);
        padding: 5px 10px;
        border-radius: 7px;
        cursor: pointer;
        font-size: 12px;
        font-weight: 500;
        white-space: nowrap;
        transition: all 0.15s;
      }}
      .top-btn:hover {{ border-color: var(--pink); background: rgba(224,144,158,0.14); }}
      .top-btn.active {{ background: var(--crimson); border-color: var(--crimson); color: #fff; }}
      .stage-spotlight {{
        position: absolute;
        inset: 0;
        pointer-events: none;
        z-index: 4;
        opacity: 1;
        transition: opacity 0.25s ease;
        background: radial-gradient(360px circle at var(--sx, 50%) var(--sy, 42%), rgba(245, 184, 196, 0.16), rgba(140, 120, 220, 0.06) 45%, transparent 72%);
      }}
      .stage-spotlight.off {{
        opacity: 0;
      }}
      .spot-toggle {{
        pointer-events: auto;
        display: inline-flex;
        align-items: center;
        gap: 4px;
        background: var(--panel);
        border: 1px solid var(--border);
        border-radius: 999px;
        padding: 4px 10px;
        font-size: 11.5px;
        font-weight: 600;
        color: var(--text);
        backdrop-filter: blur(8px);
        cursor: pointer !important;
        user-select: none;
        transition: border-color 0.2s, background 0.2s, color 0.2s;
      }}
      .spot-toggle.active {{
        border-color: var(--pink);
        color: var(--pink-bright);
      }}
      .float-pop {{
        position: absolute;
        pointer-events: none;
        font-size: 13px;
        font-weight: 700;
        color: var(--pink-bright);
        text-shadow: 0 2px 8px rgba(0,0,0,0.65);
        z-index: 35;
        animation: floatPopUp 0.95s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }}
      @keyframes floatPopUp {{
        0% {{ opacity: 0; transform: translate(-50%, 4px) scale(0.8); }}
        18% {{ opacity: 1; transform: translate(-50%, -8px) scale(1.08); }}
        100% {{ opacity: 0; transform: translate(-50%, -44px) scale(0.95); }}
      }}
      .affinity-badge {{
        pointer-events: auto;
        display: inline-flex;
        align-items: center;
        gap: 5px;
        background: var(--panel);
        border: 1px solid var(--border);
        border-radius: 999px;
        padding: 4px 11px;
        font-size: 11.5px;
        font-weight: 600;
        color: var(--pink-bright);
        backdrop-filter: blur(8px);
        cursor: pointer !important;
        user-select: none;
        transition: transform 0.22s cubic-bezier(0.34, 1.56, 0.64, 1), border-color 0.2s, box-shadow 0.2s;
      }}
      .affinity-badge:hover {{
        border-color: var(--pink);
        box-shadow: 0 4px 14px rgba(224, 144, 158, 0.22);
      }}
      .affinity-badge.pulse {{
        transform: scale(1.16);
        border-color: var(--pink-bright);
      }}
      .char-speech-bubble {{
        position: absolute;
        top: 15%;
        left: 58%;
        max-width: 220px;
        background: var(--panel);
        border: 1px solid var(--border);
        color: var(--text);
        font-size: 12.5px;
        line-height: 1.45;
        padding: 9px 13px;
        border-radius: 14px 14px 14px 4px;
        box-shadow: 0 10px 26px rgba(0,0,0,0.45);
        backdrop-filter: blur(10px);
        pointer-events: none;
        opacity: 0;
        transform: translateY(8px) scale(0.95);
        transition: opacity 0.22s ease, transform 0.25s cubic-bezier(0.22, 1, 0.36, 1);
        z-index: 25;
      }}
      .char-speech-bubble.show {{
        opacity: 1;
        transform: translateY(0) scale(1);
      }}
      @media (max-width: 640px) {{
        .char-speech-bubble {{ left: 50%; transform: translate(-50%, 8px) scale(0.95); top: 10%; }}
        .char-speech-bubble.show {{ transform: translate(-50%, 0) scale(1); }}
      }}
      .prompt-menu-wrap {{
        position: relative;
        display: inline-flex;
        align-items: center;
      }}
      .prompt-hover-tip {{
        position: absolute;
        top: calc(100% + 8px);
        right: 0;
        background: var(--panel);
        border: 1px solid var(--border);
        color: var(--pink-bright);
        font-size: 11px;
        padding: 4px 8px;
        border-radius: 6px;
        white-space: nowrap;
        pointer-events: none;
        opacity: 0;
        transform: translateY(-2px);
        transition: opacity 0.15s ease, transform 0.15s ease;
        box-shadow: 0 6px 16px rgba(0,0,0,0.45);
        z-index: 60;
      }}
      .prompt-hover-tip.show {{
        opacity: 1;
        transform: translateY(0);
      }}
      .prompt-dropdown {{
        position: absolute;
        top: calc(100% + 8px);
        right: 0;
        min-width: 220px;
        background: var(--panel);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 6px;
        display: none;
        flex-direction: column;
        gap: 4px;
        box-shadow: 0 10px 28px rgba(0,0,0,0.55);
        backdrop-filter: blur(10px);
        z-index: 65;
      }}
      .prompt-dropdown.open {{
        display: flex;
      }}
      .prompt-item-btn {{
        appearance: none;
        background: transparent;
        border: none;
        border-radius: 7px;
        color: var(--text);
        font-family: inherit;
        font-size: 12px;
        font-weight: 500;
        text-align: left;
        padding: 8px 10px;
        cursor: pointer !important;
        user-select: none;
        white-space: nowrap;
        transition: background 0.15s, color 0.15s;
      }}
      .prompt-item-btn:hover {{
        background: rgba(224, 144, 158, 0.16);
        color: var(--pink-bright);
      }}
      .prompt-item-btn:active {{
        background: rgba(212, 61, 89, 0.28);
      }}

      /* Main Workspace: Left Stage + Right Menu */
      .workspace {{
        flex: 1;
        display: grid;
        grid-template-columns: 1fr 320px;
        min-height: 0;
        transition: grid-template-columns 0.2s ease;
      }}
      .workspace.menu-hidden {{
        grid-template-columns: 1fr 0px;
      }}
      @media (max-width: 820px) {{
        .workspace {{ grid-template-columns: 1fr; grid-template-rows: 1fr 320px; }}
        .workspace.menu-hidden {{ grid-template-rows: 1fr 0px; }}
      }}
      .stage-wrap {{
        position: relative;
        width: 100%; height: 100%;
        background: var(--stage-bg);
        overflow: hidden;
        display: flex; align-items: center; justify-content: center;
      }}
      .stage-wrap.stage-sakura {{
        background: radial-gradient(circle at 50% 42%, #4e293d 0%, #23131f 75%);
      }}
      .stage-wrap.stage-studio {{
        background: linear-gradient(180deg, #1b1d24 0%, #0f1014 100%);
      }}
      .stage-wrap.stage-chroma {{
        background: #00b140;
      }}
      .stage-ground-overlay {{
        position: absolute;
        left: 0; right: 0; bottom: 0;
        height: 30%;
        pointer-events: none;
        z-index: 1;
        opacity: 0;
        transition: opacity 0.35s ease, background 0.35s ease;
      }}
      .stage-ground-overlay.active {{ opacity: 1; }}
      .stage-contact-shadow {{
        position: absolute;
        left: 50%;
        bottom: 4.5%;
        width: 240px;
        height: 44px;
        transform: translateX(-50%);
        border-radius: 50%;
        background: radial-gradient(ellipse at center, rgba(0,0,0,0.58) 0%, rgba(0,0,0,0.26) 46%, transparent 74%);
        filter: blur(5px);
        pointer-events: none;
        z-index: 1;
        opacity: 0;
        transition: opacity 0.3s ease;
      }}
      .stage-contact-shadow.active {{ opacity: 1; }}
      .stage-ambient-rim {{
        position: absolute;
        inset: 0;
        pointer-events: none;
        z-index: 3;
        opacity: 0;
        transition: opacity 0.35s ease, background 0.35s ease;
      }}
      .stage-ambient-rim.active {{ opacity: 1; }}
      canvas#glCanvas {{
        width: 100%; height: 100%;
        display: block; cursor: default; touch-action: none;
      }}
      .topbar, .topbar *, .panel, .panel *, .stage-hud, .stage-hud *, .modal, .modal *, .show-menu-fab {{
        cursor: default !important;
      }}
      #handCursor {{
        position: fixed;
        left: 0; top: 0;
        width: 40px; height: 40px;
        pointer-events: none;
        z-index: 9999;
        opacity: 0;
        transform: translate(-12px, -8px);
        transition: opacity 0.14s ease;
        filter: drop-shadow(0 3px 8px rgba(0,0,0,0.45));
        will-change: transform, left, top;
      }}
      #handCursor.visible {{ opacity: 1; }}
      #handCursor .hand-svg {{
        width: 100%; height: 100%;
        transform-origin: 52% 78%;
        animation: handFloatWave 1.05s ease-in-out infinite;
      }}
      #handCursor.is-skirt .hand-svg {{
        animation: handPinchBob 0.55s ease-in-out infinite;
      }}
      #handCursor.is-active .hand-svg {{
        animation: handPatTap 0.24s ease-in-out infinite;
      }}
      #handCursor .hand-grab-img {{
        display: none;
        width: 46px; height: 46px;
        object-fit: contain;
        transform-origin: 22% 35%;
        animation: handGrabTug 0.30s ease-in-out infinite;
      }}
      #handCursor.is-grabbing .hand-svg {{ display: none; }}
      #handCursor.is-grabbing .hand-grab-img {{ display: block; }}
      @keyframes handGrabTug {{
        0%, 100% {{ transform: translate(-2px, -2px) rotate(-8deg) scale(1.0); }}
        50% {{ transform: translate(1px, 2px) rotate(6deg) scale(0.92); }}
      }}

      @keyframes handFloatWave {{
        0%, 100% {{ transform: translateY(0px) rotate(-10deg) scale(1); }}
        50% {{ transform: translateY(-4px) rotate(9deg) scale(1.07); }}
      }}
      @keyframes handPinchBob {{
        0%, 100% {{ transform: translateY(0px) rotate(-6deg) scale(1.04); }}
        50% {{ transform: translateY(2px) rotate(6deg) scale(0.94); }}
      }}
      @keyframes handPatTap {{
        0%, 100% {{ transform: translateY(0px) rotate(-8deg) scale(0.95); }}
        50% {{ transform: translateY(5px) rotate(4deg) scale(0.86); }}
      }}

      .stage-hud {{
        position: absolute; top: 12px; left: 14px;
        display: flex; gap: 6px; align-items: center;
        pointer-events: none;
      }}
      .mode-pills {{
        pointer-events: auto;
        display: flex; gap: 3px;
        background: var(--panel);
        border: 1px solid var(--border);
        border-radius: 9px; padding: 3px;
      }}
      .pill {{
        border: none; background: transparent; color: var(--muted);
        padding: 4px 9px; border-radius: 6px; cursor: pointer;
        font-size: 11.5px; font-weight: 500; transition: all 0.15s;
      }}
      .pill.active {{ background: var(--crimson); color: #fff; }}

      .show-menu-fab {{
        position: absolute; top: 12px; right: 14px;
        display: none;
        background: var(--panel); border: 1px solid var(--border);
        color: var(--pink-bright); padding: 6px 12px; border-radius: 8px;
        cursor: pointer; font-size: 12px; font-weight: 600; z-index: 15;
      }}
      .workspace.menu-hidden .show-menu-fab {{ display: block; }}

      /* Right Menu */
      .panel {{
        background: var(--panel);
        border-left: 1px solid var(--border);
        padding: 13px;
        overflow-y: auto;
        -webkit-overflow-scrolling: touch;
        display: flex;
        flex-direction: column;
        gap: 13px;
        min-width: 0;
        min-height: 0;
      }}
      .workspace.menu-hidden .panel {{
        padding: 0; border-left: none; overflow: hidden;
      }}
      .card {{
        background: var(--card-bg);
        border: 1px solid rgba(255,255,255,0.07);
        border-radius: 10px;
        padding: 10px;
        flex-shrink: 0;
      }}
      .sec-title {{
        font-size: 11px; font-weight: 700;
        letter-spacing: 0.06em; color: var(--pink);
        margin-bottom: 8px;
        display: flex; justify-content: space-between; align-items: center;
      }}
      .expr-grid-5 {{
        display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px;
      }}
      .expr-grid-5 .btn:last-child {{
        grid-column: span 2;
      }}
      .expr-grid {{
        display: grid; grid-template-columns: 1fr 1fr; gap: 6px;
      }}
      .btn {{
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(255,255,255,0.1);
        color: var(--text);
        padding: 7px 8px; border-radius: 8px;
        cursor: pointer; font-size: 12px; font-weight: 500;
        transition: all 0.15s; text-align: center;
      }}
      .btn:hover {{ border-color: var(--pink); background: rgba(224,144,158,0.12); }}
      .btn.active {{ background: rgba(212,61,89,0.32); border-color: var(--crimson); color: #fff; }}
      .toggle-row {{
        display: flex; justify-content: space-between; align-items: center;
        padding: 4px 0; font-size: 12px; color: var(--text);
      }}
      .toggle-row input {{ accent-color: var(--crimson); width: 15px; height: 15px; cursor: pointer; }}

      /* Voice & Face Capture */
      .file-label {{
        display: block; width: 100%; text-align: center;
        background: rgba(224,144,158,0.12); border: 1px dashed var(--border);
        color: var(--pink-bright); padding: 7px; border-radius: 8px;
        cursor: pointer; font-size: 11.5px; margin-bottom: 7px;
      }}
      .file-label:hover {{ background: rgba(224,144,158,0.2); }}
      .meter-bar {{
        height: 6px; width: 100%; background: rgba(255,255,255,0.08);
        border-radius: 4px; overflow: hidden; margin-top: 6px;
      }}
      .meter-fill {{
        height: 100%; width: 0%; background: linear-gradient(90deg, var(--pink), var(--crimson));
        transition: width 0.05s linear;
      }}
      .cam-preview {{
        width: 100%; height: 92px; border-radius: 8px;
        background: #0c0a10; border: 1px solid rgba(255,255,255,0.08);
        object-fit: cover; margin-top: 7px; display: none;
      }}
      .cam-preview.active {{ display: block; }}
      .status-mini {{
        font-size: 11px; color: var(--muted); margin-top: 5px;
        white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
      }}

      /* Modal & Toast */
      .modal-backdrop {{
        position: fixed; inset: 0; background: rgba(0,0,0,0.62);
        display: none; align-items: center; justify-content: center; z-index: 50;
      }}
      .modal-backdrop.open {{ display: flex; }}
      .modal {{
        width: 340px; max-width: 92vw;
        background: var(--panel); border: 1px solid var(--border);
        border-radius: 14px; padding: 16px;
        box-shadow: 0 20px 50px rgba(0,0,0,0.5);
      }}
      .modal-head {{
        display: flex; justify-content: space-between; align-items: center;
        margin-bottom: 12px; font-weight: 700; color: var(--pink-bright);
      }}
      .toast {{
        position: fixed; bottom: 18px; left: 50%; transform: translateX(-50%);
        background: var(--topbar); border: 1px solid var(--pink);
        color: var(--pink-bright); padding: 8px 16px; border-radius: 20px;
        font-size: 12px; z-index: 60; opacity: 0; pointer-events: none;
        transition: opacity 0.2s;
      }}
      .toast.show {{ opacity: 1; }}

      /* === 8 Motion Effects Studio UI === */
      #ambientGlow {{
        position: fixed; inset: -15%; pointer-events: none; z-index: 0;
        background: radial-gradient(circle at 35% 45%, var(--amb-1, rgba(224,144,158,0.22)), transparent 52%),
                    radial-gradient(circle at 72% 60%, var(--amb-2, rgba(130,90,220,0.18)), transparent 55%);
        filter: blur(42px);
        transition: background 0.7s ease, opacity 0.5s ease;
      }}
      .shell {{ position: relative; z-index: 1; }}

      /* 1. Fluid Highlight */
      .mode-pills {{ position: relative; }}
      .fluid-pill {{
        position: absolute; border-radius: 16px; pointer-events: none; z-index: 0;
        background: linear-gradient(135deg, rgba(224,144,158,0.38), rgba(200,72,96,0.34));
        border: 1px solid rgba(255,190,205,0.55);
        box-shadow: 0 4px 16px rgba(224,144,158,0.28);
        transition: left 0.42s cubic-bezier(0.34, 1.56, 0.64, 1),
                    top 0.42s cubic-bezier(0.34, 1.56, 0.64, 1),
                    width 0.42s cubic-bezier(0.34, 1.56, 0.64, 1),
                    height 0.42s cubic-bezier(0.34, 1.56, 0.64, 1),
                    transform 0.24s ease-out;
      }}
      .fluid-pill.stretching {{ transform: scaleX(1.16) scaleY(0.92); }}
      .mode-pills .pill {{ position: relative; z-index: 1; }}

      /* 2. Card Spotlight + 3. Staggered Reveal */
      .card, .modal {{
        position: relative; overflow: hidden;
      }}
      .card::before, .modal::before {{
        content: ""; position: absolute; inset: 0; pointer-events: none; z-index: 0;
        background: radial-gradient(260px circle at var(--mx, -200px) var(--my, -200px), rgba(255,192,208,0.18), transparent 72%);
        opacity: 0; transition: opacity 0.25s ease;
      }}
      .card:hover::before, .modal:hover::before {{ opacity: 1; }}
      .card > *, .modal > * {{ position: relative; z-index: 1; }}

      .stagger-item {{
        opacity: 0; transform: translateY(18px) scale(0.98);
        transition: opacity 0.55s cubic-bezier(0.22, 1, 0.36, 1),
                    transform 0.55s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.25s ease;
        transition-delay: var(--stagger-delay, 0ms);
      }}
      .stagger-item.in-view {{
        opacity: 1; transform: translateY(0) scale(1);
      }}


      /* 5. Magnetic Buttons */
      .top-btn, .btn, .pill {{
        transition: transform 0.32s cubic-bezier(0.34, 1.56, 0.64, 1), background 0.2s, border-color 0.2s, color 0.2s;
        will-change: transform;
      }}


      /* Character Clickable Card Grid */
      .char-card-grid {{
        display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px;
      }}
      .char-card {{
        text-align: left; padding: 13px; border-radius: 12px; cursor: pointer;
        background: rgba(255,255,255,0.04); border: 1px solid var(--border);
        transition: transform 0.25s cubic-bezier(0.34, 1.56, 0.64, 1), border-color 0.2s, background 0.2s, box-shadow 0.25s;
      }}
      .char-card:hover {{
        transform: translateY(-2px); border-color: var(--pink); background: rgba(224,144,158,0.10);
      }}
      .char-card.active {{
        border-color: var(--pink-bright); background: rgba(224,144,158,0.18);
        box-shadow: 0 8px 24px rgba(224,144,158,0.24);
      }}



      /* === Sci-Fi & Otaku Cyber-HUD UI Upgrade === */
      .topbar {{
        backdrop-filter: blur(14px);
        box-shadow: 0 2px 20px rgba(56, 220, 255, 0.14), inset 0 -1px 0 rgba(236, 72, 153, 0.28);
        background-image: linear-gradient(90deg, rgba(56,220,255,0.05) 0%, transparent 45%, rgba(236,72,153,0.06) 100%);
      }}
      .brand-title {{
        text-shadow: 0 0 10px rgba(103, 232, 249, 0.45);
        letter-spacing: 0.04em;
      }}
      .dot {{
        background: #38dcff;
        box-shadow: 0 0 10px #38dcff, 0 0 20px rgba(236,72,153,0.65);
      }}
      .top-btn, .btn {{
        clip-path: polygon(7px 0, 100% 0, 100% calc(100% - 7px), calc(100% - 7px) 100%, 0 100%, 0 7px);
        border-radius: 3px !important;
        backdrop-filter: blur(8px);
      }}
      .top-btn:hover, .btn:hover {{
        box-shadow: 0 0 12px rgba(56, 220, 255, 0.25), inset 0 0 8px rgba(236, 72, 153, 0.16);
      }}
      .top-btn.active, .btn.active, .pill.active {{
        background: linear-gradient(135deg, rgba(56, 220, 255, 0.28), rgba(236, 72, 153, 0.46)) !important;
        border-color: var(--pink) !important;
        box-shadow: 0 0 14px rgba(56, 220, 255, 0.30);
        text-shadow: 0 0 6px rgba(255,255,255,0.45);
      }}
      .panel {{
        backdrop-filter: blur(16px);
        background-image:
          linear-gradient(rgba(56, 220, 255, 0.03) 1px, transparent 1px),
          linear-gradient(90deg, rgba(56, 220, 255, 0.03) 1px, transparent 1px);
        background-size: 22px 22px;
        box-shadow: -4px 0 24px rgba(0, 0, 0, 0.45);
      }}
      .card {{
        background: linear-gradient(160deg, rgba(255,255,255,0.055) 0%, rgba(56,220,255,0.025) 100%);
        border: 1px solid var(--border);
        border-left: 2.5px solid var(--pink);
        clip-path: polygon(0 0, calc(100% - 10px) 0, 100% 10px, 100% 100%, 10px 100%, 0 calc(100% - 10px));
        border-radius: 4px !important;
        box-shadow: inset 0 0 14px rgba(56, 220, 255, 0.04);
      }}
      .sec-title {{
        text-transform: uppercase;
        letter-spacing: 0.09em;
        text-shadow: 0 0 8px rgba(103, 232, 249, 0.35);
      }}
      .sec-title::before {{
        content: '◈ ';
        color: var(--pink-bright);
        margin-right: 4px;
      }}
      .mode-pills, .spot-toggle, .affinity-badge, .modal {{
        backdrop-filter: blur(14px);
        box-shadow: 0 0 18px rgba(56, 220, 255, 0.16);
      }}
      .stage-wrap::before {{
        content: '';
        position: absolute;
        inset: 10px;
        pointer-events: none;
        z-index: 4;
        border: 1px solid rgba(56, 220, 255, 0.14);
        clip-path: polygon(
          0 0, 42px 0, 42px 2px, 2px 2px, 2px 42px, 0 42px,
          0 calc(100% - 42px), 2px calc(100% - 42px), 2px calc(100% - 2px), 42px calc(100% - 2px), 42px 100%, 0 100%,
          100% 100%, calc(100% - 42px) 100%, calc(100% - 42px) calc(100% - 2px), calc(100% - 2px) calc(100% - 2px), calc(100% - 2px) calc(100% - 42px), 100% calc(100% - 42px),
          100% 42px, calc(100% - 2px) 42px, calc(100% - 2px) 2px, calc(100% - 42px) 2px, calc(100% - 42px) 0, 100% 0
        );
      }}
      .stage-wrap::after {{
        content: '';
        position: absolute;
        inset: 0;
        pointer-events: none;
        z-index: 3;
        opacity: 0.045;
        background: repeating-linear-gradient(0deg, rgba(160,240,255,0.6) 0px, rgba(160,240,255,0.6) 1px, transparent 1px, transparent 4px);
      }}
    </style>
    </head>
    <body>
    <div id="handCursor" aria-hidden="true">
      <svg class="hand-svg" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M22 33V16.5C22 14.5 23.6 13 25.5 13C27.4 13 29 14.5 29 16.5V29" fill="#FFF3EE" stroke="#3D2630" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M29 28V12.5C29 10.5 30.6 9 32.5 9C34.4 9 36 10.5 36 12.5V28.5" fill="#FFF3EE" stroke="#3D2630" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M36 28.5V15C36 13 37.6 11.5 39.5 11.5C41.4 11.5 43 13 43 15V31" fill="#FFF3EE" stroke="#3D2630" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M43 30.5V20.5C43 18.6 44.5 17 46.5 17C48.4 17 50 18.6 50 20.5V37.5C50 47.5 42.8 55 32.8 55C24.5 55 18.5 50 15.2 42.5L11.2 33.8C10.3 31.8 11.2 29.4 13.2 28.6C15.1 27.8 17.3 28.7 18.2 30.6L22 37.5V33Z" fill="#FFF3EE" stroke="#3D2630" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        <ellipse cx="33" cy="41.5" rx="6.5" ry="4.5" fill="#FFB3C6" fill-opacity="0.55"/>
      </svg>
      <img class="hand-grab-img" src="data:image/png;base64,{hand_grab_b64}" alt="" />
    </div>
    <div id="ambientGlow"></div>
    <div class="shell">
      <!-- Top Bar -->
      <header class="topbar">
        <div class="brand">
          <div class="dot"></div>
          <div>
            <div class="brand-title" id="brandTitle">{cfg['card_title']}</div>
            <div class="brand-sub" id="statusText">WebGL2 · 骨骼与物理 v2 · 46/46</div>
          </div>
        </div>
        <div class="top-actions">
          <button class="top-btn icon-btn" id="btnCharSelect" title="角色选择" aria-label="角色选择">🎭</button>
          <button class="top-btn icon-btn" id="btnChibiStudio" title="后台小人（施工中）" aria-label="后台小人（施工中）">🤖</button>
          <button class="top-btn icon-btn" id="btnSnapshot" title="快照" aria-label="快照">📸</button>
          <button class="top-btn icon-btn" id="btnStage" title="角色舞台" aria-label="角色舞台">🌌</button>
          <button class="top-btn icon-btn" id="btnFx" title="氛围特效" aria-label="氛围特效">✨</button>
          <button class="top-btn icon-btn active" id="btnSfx" title="互动音效" aria-label="互动音效">🔊</button>
          <button class="top-btn icon-btn" id="btnTalk" title="随机台词" aria-label="随机台词">💬</button>
          <button class="top-btn icon-btn" id="btnDuo" title="双人模式" aria-label="双人模式">👯</button>
          <button class="top-btn icon-btn" id="btnLang" title="切换语言" aria-label="切换语言">🌐</button>
          <button class="top-btn icon-btn" id="btnTheme" title="切换主题" aria-label="切换主题">🎨</button>
          <button class="top-btn" id="btnToggleMenu" title="隐藏菜单" aria-label="隐藏/显示菜单" style="display:inline-flex;align-items:center;justify-content:center;padding:5px 9px;">
            <svg id="iconEyeOpen" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            <svg id="iconEyeClosed" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:none;"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><path d="M14.12 14.12a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
          </button>
          <div class="prompt-menu-wrap" id="promptMenuWrap">
            <button class="top-btn icon-btn" id="btnPromptCopy" aria-label="复制提示词" aria-expanded="false">📋</button>
            <div class="prompt-hover-tip" id="promptHoverTip">复制提示词</div>
            <div class="prompt-dropdown" id="promptDropdown" role="menu">
              <button type="button" class="prompt-item-btn" id="btnPromptClone" role="menuitem">提示词 1：GitHub 克隆创建新角色</button>
              <button type="button" class="prompt-item-btn" id="btnPromptZip" role="menuitem">提示词 2：压缩文件夹添加新角色</button>
            </div>
          </div>
        </div>
      </header>

      <div class="workspace" id="workspace">
        <!-- Left: Character Stage -->
        <div class="stage-wrap" id="stageWrap">
          <div class="stage-ground-overlay" id="stageGroundOverlay"></div>
          <div class="stage-contact-shadow" id="stageContactShadow"></div>
          <div class="stage-ambient-rim" id="stageAmbientRim"></div>
          <div class="stage-spotlight" id="stageSpotlight"></div>
          <canvas id="glCanvas"></canvas>
          <canvas id="fxCanvas" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:12;"></canvas>
          <div class="char-speech-bubble" id="charSpeechBubble"></div>
          <div class="stage-hud">
            <div class="mode-pills">
              <button class="pill active" id="modeTrack" data-i18n="modeTrack">鼠标追踪</button>
              <button class="pill" id="modeIdle" data-i18n="modeIdle">自动待机</button>
              <button class="pill" id="modeManual" data-i18n="modeManual">手动姿态</button>
            </div>
            <button type="button" class="affinity-badge" id="affinityBadge" title="互动好感度">💖 <span id="affinityVal">0</span></button>
            <button type="button" class="spot-toggle active" id="btnSpotToggle" title="舞台聚光灯">🔦</button>
            <button type="button" class="spot-toggle" id="btnBreezeToggle" title="微风吹拂物理">🍃</button>
          </div>
          <!-- Floating Chibi Dock -->
          <div id="chibiDock" style="display:none;position:absolute;bottom:14px;left:14px;width:150px;background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:8px;z-index:30;text-align:center;box-shadow:0 8px 24px rgba(0,0,0,0.45);backdrop-filter:blur(8px);">
            <canvas id="chibiDockCanvas" width="132" height="132" style="width:132px;height:132px;display:block;margin:0 auto;"></canvas>
            <div id="chibiDockBubble" style="font-size:11px;color:var(--pink-bright);margin-top:4px;max-height:36px;overflow:hidden;">Ready</div>
          </div>
        </div>

        <!-- Right: Menu Bar -->
        <aside class="panel" id="rightPanel">
          <!-- 1. Top: 5 Expression Buttons -->
          <div class="card">
            <div class="sec-title"><span data-i18n="secExpr">表情切换</span></div>
            <div class="expr-grid-5">
              <button class="btn active" data-expr="happy" data-i18n="exprHappy">😊 开心</button>
              <button class="btn" data-expr="shy" data-i18n="exprShy">😳 害羞</button>
              <button class="btn" data-expr="angry" data-i18n="exprAngry">😠 生气</button>
              <button class="btn" data-expr="tired" data-i18n="exprTired">😴 疲惫</button>
              <button class="btn" data-expr="starry" data-i18n="exprStarry">🤩 星芒惊喜</button>
            </div>
          </div>

          <!-- 2. Preserved Interactive Features: Arm Wave & Outfit Modification -->
          <div class="card">
            <div class="sec-title"><span data-i18n="secWave">手臂挥动</span></div>
            <div class="expr-grid">
              <button class="btn" id="btnWaveR" data-i18n="waveR">右手挥手</button>
              <button class="btn" id="btnWaveBoth" data-i18n="waveBoth">双手欢呼</button>
            </div>
          </div>

          <div class="card">
            <div class="sec-title"><span data-i18n="secOutfit">服饰修改</span></div>
            <div class="expr-grid" style="margin-bottom:8px;">
              <button class="btn active" data-outfit="classic" data-i18n="outClassic">经典炭黑</button>
              <button class="btn" data-outfit="crimson" data-i18n="outCrimson">绯红天鹅绒</button>
              <button class="btn" data-outfit="navy" data-i18n="outNavy">午夜深蓝</button>
              <button class="btn" data-outfit="ivory" data-i18n="outIvory">象牙粉玫瑰</button>
            </div>
            <label class="toggle-row">
              <span data-i18n="togSkirt">裙摆</span>
              <input type="checkbox" id="chkSkirtFront" checked />
            </label>
            <label class="toggle-row">
              <span data-i18n="togNeckBow">显示领结</span>
              <input type="checkbox" id="chkNeckBow" checked />
            </label>
            <label class="toggle-row">
              <span data-i18n="togBackBow">显示背部饰品</span>
              <input type="checkbox" id="chkBackBow" checked />
            </label>
            <label class="toggle-row">
              <span data-i18n="togHorns">头部饰品</span>
              <input type="checkbox" id="chkHorns" checked />
            </label>
          </div>

          <div class="card">
            <div class="sec-title"><span data-i18n="secMotion">动作与物理</span></div>
            <label class="toggle-row" for="slPhys">
              <span data-i18n="motionAmount">摆动幅度</span><output id="valPhys">1.25</output>
            </label>
            <input type="range" id="slPhys" aria-label="摆动幅度" min="0" max="2.5" step="0.05" value="1.25" style="width:100%;accent-color:var(--pink);" />
            <label class="toggle-row">
              <span data-i18n="naturalBlink">自然眨眼</span>
              <input type="checkbox" id="chkAutoBlink" checked />
            </label>
          </div>

          <!-- 3. Above Face Capture: Voice Function -->
          <div class="card">
            <div class="sec-title">
              <span data-i18n="secVoice">语音功能</span>
              <span style="font-size:10px;color:var(--muted);" id="voiceBadge">Ready</span>
            </div>
            <label class="file-label" for="voiceFileInput" data-i18n="uploadVoice">上传语音模型 / 音频 (.wav/.mp3/.onnx)</label>
            <input type="file" id="voiceFileInput" accept=".wav,.mp3,.ogg,.m4a,.onnx,.pth,.json" style="display:none;" />
            <div style="display:flex;gap:5px;margin-bottom:7px;">
              <input type="text" id="ttsInput" placeholder="输入文字转语音..." style="flex:1;min-width:0;background:rgba(255,255,255,0.06);border:1px solid var(--border);border-radius:7px;padding:6px 8px;color:var(--text);font-size:12px;" />
              <button class="btn" id="btnTtsSpeak" data-i18n="ttsSpeak" style="white-space:nowrap;">朗读</button>
            </div>
            <div class="expr-grid">
              <button class="btn" id="btnMicSync" data-i18n="micSync">麦克风口型</button>
              <button class="btn" id="btnVoiceDemo" data-i18n="voiceDemo">语音演示</button>
            </div>
            <div class="meter-bar"><div class="meter-fill" id="voiceMeter"></div></div>
            <div class="status-mini" id="voiceStatus" data-i18n="voiceHint">等待上传语音模型或开启麦克风</div>
          </div>

        </aside>
      </div>
    </div>

    <!-- Hidden Backend-Only Controls (Head & Body Pose, Face & Micro-Rig, Arm Swing, Anime Conventions & Debug) -->
    <div id="backendControls" style="display:none;" aria-hidden="true">
      <input type="range" id="slAngleX" min="-20" max="20" step="0.5" value="0" /><span id="valAngleX">0.0°</span>
      <input type="range" id="slAngleY" min="-15" max="15" step="0.5" value="0" /><span id="valAngleY">0.0°</span>
      <input type="range" id="slAngleZ" min="-12" max="12" step="0.5" value="0" /><span id="valAngleZ">0.0°</span>
      <input type="range" id="slBodyZ" min="-10" max="10" step="0.5" value="0" /><span id="valBodyZ">0.0°</span>
      <input type="range" id="slEyeOpen" min="0" max="1.1" step="0.02" value="1" /><span id="valEyeOpen">1.00</span>
      <input type="range" id="slEyeSmile" min="0" max="1" step="0.02" value="0" /><span id="valEyeSmile">0.00</span>
      <input type="range" id="slMouthOpen" min="0" max="1" step="0.02" value="0.36" /><span id="valMouthOpen">0.00</span>
      <input type="range" id="slMouthForm" min="-1" max="1" step="0.02" value="0.2" /><span id="valMouthForm">0.20</span>
      <input type="range" id="slCheek" min="0" max="1" step="0.02" value="0" /><span id="valCheek">0.00</span>
      <input type="range" id="slArmR" min="-45" max="45" step="1" value="0" /><span id="valArmR">0.0°</span>
      <input type="range" id="slArmL" min="-45" max="45" step="1" value="0" /><span id="valArmL">0.0°</span>
      <input type="checkbox" id="chkTransBrows" checked />
      <input type="checkbox" id="chkTransLashes" checked />
      <input type="checkbox" id="chkBangShadow" checked />
      <input type="checkbox" id="chkStarry" />
      <input type="checkbox" id="chkWireframe" />
      <button id="btnReset">Reset</button>
    </div>

    <!-- Character Selection Modal -->
    <div class="modal-backdrop" id="charModal">
      <div class="modal" style="width:520px;max-width:95vw;">
        <div class="modal-head">
          <span data-i18n="charSelectTitle">角色选择</span>
          <button class="top-btn" id="btnCloseModal">✕</button>
        </div>
        <div id="charGrid" class="char-card-grid">
          <button class="btn char-card" data-char="silver_crown">
            <div style="font-weight:700;color:var(--pink-bright);">👑 Silver Crown</div>
            <div style="font-size:11px;color:var(--muted);margin-top:4px;">47 图层 · 暗夜皇室 · 皇冠 &amp; 玫瑰发饰</div>
          </button>
          <button class="btn char-card" data-char="pink_demon">
            <div style="font-weight:700;color:var(--pink-bright);">😈 Pink Demon</div>
            <div style="font-size:11px;color:var(--muted);margin-top:4px;">48 图层 · 暗夜女仆 · 呆毛 &amp; 恶魔角</div>
          </button>
          <button class="btn char-card" data-char="blue_rose">
            <div style="font-weight:700;color:var(--pink-bright);">🐱 Blue Rose Cafe</div>
            <div style="font-size:11px;color:var(--muted);margin-top:4px;">48 图层 · 蓝玫瑰猫耳女仆 · 猫耳 &amp; 猫尾</div>
          </button>
          <button class="btn char-card" data-char="cyber_diva">
            <div style="font-weight:700;color:var(--pink-bright);">🎧 Cyber Diva</div>
            <div style="font-size:11px;color:var(--muted);margin-top:4px;">46 图层 · 虚拟歌姬 · 双马尾 &amp; 领带耳机</div>
          </button>
          <button class="btn char-card" data-char="neon_candy">
            <div style="font-weight:700;color:var(--pink-bright);">🍭 Neon Candy</div>
            <div style="font-size:11px;color:var(--muted);margin-top:4px;">45 图层 · 霓虹甜心 · 蓝粉双色发 &amp; 墨镜</div>
          </button>
        </div>
      </div>
    </div>


    <!-- Duo Mode Dual-Character Selection Modal -->
    <div class="modal-backdrop" id="duoModal">
      <div class="modal" style="width:540px;max-width:95vw;max-height:90vh;overflow-y:auto;">
        <div class="modal-head">
          <span>👯 双人模式 · 选择两位不同角色</span>
          <button class="top-btn" id="btnCloseDuoModal">✕</button>
        </div>
        <div style="font-size:11.5px;color:var(--pink);font-weight:700;margin-bottom:6px;">左侧角色 (Left)</div>
        <div class="char-card-grid" id="duoGridL" style="margin-bottom:12px;">
          <button class="btn char-card" data-duo-l="silver_crown">👑 Silver Crown</button>
          <button class="btn char-card" data-duo-l="pink_demon">😈 Pink Demon</button>
          <button class="btn char-card" data-duo-l="blue_rose">🐱 Blue Rose Cafe</button>
          <button class="btn char-card" data-duo-l="cyber_diva">🎧 Cyber Diva</button>
          <button class="btn char-card" data-duo-l="neon_candy">🍭 Neon Candy</button>
        </div>
        <div style="font-size:11.5px;color:var(--pink);font-weight:700;margin-bottom:6px;">右侧角色 (Right)</div>
        <div class="char-card-grid" id="duoGridR" style="margin-bottom:14px;">
          <button class="btn char-card" data-duo-r="silver_crown">👑 Silver Crown</button>
          <button class="btn char-card" data-duo-r="pink_demon">😈 Pink Demon</button>
          <button class="btn char-card" data-duo-r="blue_rose">🐱 Blue Rose Cafe</button>
          <button class="btn char-card" data-duo-r="cyber_diva">🎧 Cyber Diva</button>
          <button class="btn char-card" data-duo-r="neon_candy">🍭 Neon Candy</button>
        </div>
        <div style="display:flex;gap:8px;">
          <button class="btn active" id="btnDuoConfirm" style="flex:1;">开启 / 应用双人同台</button>
          <button class="btn" id="btnDuoOff" style="flex:1;">退出双人模式</button>
        </div>
      </div>
    </div>

    <!-- Stage Background Modal -->
    <div class="modal-backdrop" id="stageModal">
      <div class="modal" style="width:420px;max-width:94vw;">
        <div class="modal-head">
          <span data-i18n="stageModalTitle">角色舞台背景</span>
          <button class="top-btn" id="btnCloseStageModal">✕</button>
        </div>
        <div class="expr-grid" id="stageGrid" style="margin-bottom:10px;">
          <button class="btn" data-stage="bedroom" data-i18n="stBedroom">粉色卧室</button>
          <button class="btn" data-stage="wilderness" data-i18n="stWilderness">旷野</button>
          <button class="btn active" data-stage="city" data-i18n="stCity">城市</button>
          <button class="btn" data-stage="scifi_otaku" data-i18n="stScifiOtaku">科幻御宅室</button>
          <button class="btn" data-stage="underwater" data-i18n="stUnderwater">海底世界</button>
          <button class="btn" data-stage="wasteland" data-i18n="stWasteland">末日废土</button>
          <button class="btn" data-stage="chroma" data-i18n="stChroma" style="grid-column:span 2;">绿幕抠像 (#00B140)</button>
        </div>
        <label class="file-label" for="bgFileInput" data-i18n="uploadBg">上传自定义背景图 (.png/.jpg/.webp)</label>
        <input type="file" id="bgFileInput" accept="image/*" style="display:none;" />
      </div>
    </div>

    <!-- 后台小人 (MTAG Talking Chibi Studio) Modal -->
    <div class="modal-backdrop" id="chibiModal">
      <div class="modal" style="width:680px;max-width:95vw;max-height:90vh;overflow-y:auto;">
        <div class="modal-head">
          <span data-i18n="chibiTitle">后台小人（施工中） — 说话小人生成器 (MTAG)</span>
          <button class="top-btn" id="btnCloseChibiModal">✕</button>
        </div>
        <div style="display:grid;grid-template-columns:250px 1fr;gap:12px;">
          <!-- Left: Chibi Preview + Chat -->
          <div style="display:flex;flex-direction:column;gap:8px;">
            <div class="card" style="text-align:center;padding:8px;">
              <canvas id="chibiCanvas" width="220" height="220" style="width:220px;height:220px;display:block;margin:0 auto;background:radial-gradient(circle,rgba(255,255,255,0.06),transparent);border-radius:10px;"></canvas>
              <div class="expr-grid" style="margin-top:6px;margin-bottom:6px;">
                <button class="btn active" data-chibi="pink">Pink Demon Q版</button>
                <button class="btn" data-chibi="silver">Silver Crown Q版</button>
              </div>
              <div class="expr-grid" style="margin-bottom:6px;">
                <button class="btn" id="btnToggleChibiDock" data-i18n="dockChibi" style="border-color:var(--pink);">启用后台小人（施工中）</button>
                <button class="btn" id="btnChibiBlink">眨眼</button>
              </div>

            </div>
            <div class="card">
              <div class="sec-title"><span data-i18n="chibiChatTitle">小人对话 (语音驱动)</span></div>
              <div id="chibiReplyBox" style="min-height:42px;max-height:74px;overflow-y:auto;font-size:11.5px;color:var(--pink-bright);background:rgba(0,0,0,0.22);padding:6px 8px;border-radius:7px;margin-bottom:6px;">点击发送即可让 Q版小人用语音模型对话~</div>
              <div style="display:flex;gap:5px;">
                <input type="text" id="chibiChatInput" placeholder="和小人对话..." style="flex:1;min-width:0;background:rgba(255,255,255,0.06);border:1px solid var(--border);border-radius:7px;padding:6px 8px;color:var(--text);font-size:12px;" />
                <button class="btn" id="btnChibiSend" data-i18n="chibiSend" style="white-space:nowrap;">发送</button>
              </div>
            </div>
          </div>

          <!-- Right: Model Config + MTAG Motion & Lip-Sync Params -->
          <div style="display:flex;flex-direction:column;gap:8px;max-height:460px;overflow-y:auto;padding-right:2px;">
            <div class="card">
              <div class="sec-title"><span data-i18n="chibiModelTitle">对话模型接口 (API / 本地模型)</span></div>
              <div class="expr-grid" style="margin-bottom:7px;">
                <button class="btn active" id="btnModelApi">API 接口</button>
                <button class="btn" id="btnModelLocal">本地模型</button>
              </div>
              <div id="apiConfigBox">
                <input type="text" id="apiEndpoint" placeholder="API URL (e.g. https://api.openai.com/v1/chat/completions)" style="width:100%;margin-bottom:5px;background:rgba(255,255,255,0.05);border:1px solid var(--border);border-radius:6px;padding:5px 7px;color:var(--text);font-size:11.5px;" />
                <div style="display:flex;gap:5px;">
                  <input type="password" id="apiKeyInput" placeholder="API Key (sk-...)" style="flex:1;background:rgba(255,255,255,0.05);border:1px solid var(--border);border-radius:6px;padding:5px 7px;color:var(--text);font-size:11.5px;" />
                  <input type="text" id="apiModelName" value="gpt-4o-mini" style="width:105px;background:rgba(255,255,255,0.05);border:1px solid var(--border);border-radius:6px;padding:5px 7px;color:var(--text);font-size:11.5px;" />
                </div>
              </div>
              <div id="localConfigBox" style="display:none;">
                <label class="file-label" for="localModelFile" style="margin-bottom:5px;">上传本地模型文件 (.gguf / .onnx / .bin / .json)</label>
                <input type="file" id="localModelFile" accept=".gguf,.onnx,.bin,.json,.safetensors" style="display:none;" />
                <input type="text" id="localEndpoint" placeholder="本地推理地址 (如 Ollama / vLLM, 留空则使用内置角色对话)" style="width:100%;background:rgba(255,255,255,0.05);border:1px solid var(--border);border-radius:6px;padding:5px 7px;color:var(--text);font-size:11.5px;" />
                <div class="status-mini" id="localModelStatus">未加载本地权重，支持随时上传</div>
              </div>
            </div>

            <div class="card">
              <div class="sec-title"><span>附加动效</span></div>
              <label class="toggle-row"><span>说话弹跳 (Squash &amp; Stretch)</span><input type="checkbox" id="mtagBounce" checked /></label>
              <div style="display:flex;gap:8px;font-size:11px;color:var(--muted);margin-bottom:5px;">
                <label style="flex:1;">强度 <input type="number" id="mtagBounceAmp" value="0.03" step="0.01" min="0" max="0.2" style="width:52px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
                <label style="flex:1;">频率(Hz) <input type="number" id="mtagBounceFreq" value="3" step="0.5" min="0.5" max="12" style="width:48px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
              </div>
              <label class="toggle-row"><span>说话摇摆 (Rotate)</span><input type="checkbox" id="mtagRotate" /></label>
              <div style="display:flex;gap:8px;font-size:11px;color:var(--muted);margin-bottom:5px;">
                <label style="flex:1;">轴点 <select id="mtagRotatePivot" style="background:#1c1824;color:var(--text);border:1px solid var(--border);border-radius:4px;"><option value="bottom">底部</option><option value="center">中心</option></select></label>
                <label style="flex:1;">强度 <input type="number" id="mtagRotateAmp" value="1" step="0.5" min="0" max="10" style="width:48px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
              </div>
              <label class="toggle-row"><span>说话放大 (Zoom)</span><input type="checkbox" id="mtagZoom" /></label>
              <div style="display:flex;gap:8px;font-size:11px;color:var(--muted);">
                <label style="flex:1;">比例 <input type="number" id="mtagZoomScale" value="1.05" step="0.01" min="1" max="1.3" style="width:52px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
                <label style="flex:1;">频率(Hz) <input type="number" id="mtagZoomFreq" value="3" step="0.5" min="0.5" max="10" style="width:48px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
              </div>
            </div>

            <div class="card">
              <div class="sec-title"><span>口型参数 &amp; 眨眼</span></div>
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;font-size:11px;color:var(--muted);">
                <label>振幅阈值 <input type="number" id="mtagThresh" value="0.025" step="0.005" style="width:54px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
                <label>切换频率(Hz) <input type="number" id="mtagAltFreq" value="4.5" step="0.5" style="width:48px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
                <label>张嘴响应(ms) <input type="number" id="mtagAttack" value="20" step="10" min="0" max="300" style="width:48px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
                <label>闭嘴保持(ms) <input type="number" id="mtagRelease" value="120" step="10" min="0" max="500" style="width:48px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
                <label>眨眼下限(s) <input type="number" id="mtagBlinkMin" value="2" step="0.5" style="width:48px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
                <label>眨眼上限(s) <input type="number" id="mtagBlinkMax" value="5" step="0.5" style="width:48px;background:rgba(255,255,255,0.06);border:1px solid var(--border);color:var(--text);border-radius:4px;padding:2px 4px;" /></label>
              </div>
              <label class="toggle-row" style="margin-top:4px;"><span>交替变化 (张嘴/闭嘴循环)</span><input type="checkbox" id="mtagAlternate" checked /></label>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="toast" id="toast"></div>

    <script>
    const CHAR_RIGS = {char_rigs_json_str};
    const _urlChar = new URLSearchParams(window.location.search).get('char');
    let currentCharId = (_urlChar && CHAR_RIGS[_urlChar]) ? _urlChar : '{default_char_key}';
    let RIG_DATA = CHAR_RIGS[currentCharId];
    const STAGE_BGS = {stage_bgs_str};
    const CHIBI_SPRITES = {chibi_sprites_str};

    // --- i18n Dictionary ---
    const I18N = {{
      zh: {{
        secMotion: '动作与物理', motionAmount: '摆动幅度', naturalBlink: '自然眨眼',
        charSelect: '角色选择', snapshot: '快照', stage: '角色舞台', duoMode: '双人模式',
        langSwitch: '切换语言', hideMenu: '隐藏菜单', showMenu: '显示菜单', themeSwitch: '切换主题', chibiBtn: '后台小人（施工中）', chibiTitle: '后台小人（施工中） — 说话小人生成器 (MTAG)', dockChibi: '启用后台小人（施工中）', chibiChatTitle: '小人对话 (语音驱动)', chibiSend: '发送', chibiModelTitle: '对话模型接口 (API / 本地模型)',
        modeTrack: '鼠标追踪', modeIdle: '自动待机', modeManual: '手动姿态',
        secExpr: '表情切换', exprHappy: '😊 开心', exprShy: '😳 害羞', exprAngry: '😠 生气', exprTired: '😴 疲惫', exprStarry: '🤩 星芒惊喜',
        secWave: '手臂挥动', waveR: '右手挥手', waveBoth: '双手欢呼',
        secOutfit: '服饰修改', outClassic: '经典炭黑', outCrimson: '绯红天鹅绒', outNavy: '午夜深蓝', outIvory: '象牙粉玫瑰',
        togSkirt: '裙摆', togNeckBow: '显示领结', togBackBow: '显示背部饰品', togHorns: '头部饰品',
        secVoice: '语音功能', uploadVoice: '上传语音模型 / 音频 (.wav/.mp3/.onnx)', micSync: '麦克风口型', voiceDemo: '语音演示',
        voiceHint: '等待上传语音模型或开启麦克风',
        charSelectTitle: '角色选择', mainCharLabel: '当前主角色', duoPartnerLabel: '双人模式搭档选择', toggleDuoNow: '开启 / 关闭双人同台',
        stageModalTitle: '角色舞台背景', stDefault: '暗夜默认', stBedroom: '粉色卧室', stWilderness: '旷野', stCity: '城市', stUnderwater: '海底世界', stWasteland: '末日废土', stChroma: '绿幕抠像 (#00B140)', uploadBg: '上传自定义背景图 (.png/.jpg/.webp)', ttsSpeak: '朗读',
      }},
      en: {{
        secMotion: 'Motion & Physics', motionAmount: 'Sway amount', naturalBlink: 'Natural blinking',
        charSelect: 'Character', snapshot: 'Snapshot', stage: 'Stage', duoMode: 'Duo Mode',
        langSwitch: 'Language', hideMenu: 'Hide Menu', showMenu: 'Show Menu', themeSwitch: 'Theme', chibiBtn: 'Chibi Bot', chibiTitle: 'Background Chibi — Talking Avatar (MTAG)', dockChibi: 'Enable Chibi', chibiChatTitle: 'Chibi Chat (Voice)', chibiSend: 'Send', chibiModelTitle: 'Dialogue Model (API / Local)',
        modeTrack: 'Mouse Track', modeIdle: 'Auto Idle', modeManual: 'Manual',
        secExpr: 'Expressions', exprHappy: '😊 Happy', exprShy: '😳 Shy', exprAngry: '😠 Angry', exprTired: '😴 Tired', exprStarry: '🤩 Starry Surprise',
        secWave: 'Arm Waving', waveR: 'Wave Right', waveBoth: 'Cheer Both',
        secOutfit: 'Outfit Modification', outClassic: 'Classic Charcoal', outCrimson: 'Crimson Velvet', outNavy: 'Midnight Navy', outIvory: 'Ivory Rose',
        togSkirt: 'Show Front Skirt', togNeckBow: 'Show Neck Bell', togBackBow: 'Show Back Bow', togHorns: 'Show Demon Horns',
        secVoice: 'Voice & Lip-Sync', uploadVoice: 'Upload Voice Model / Audio (.wav/.mp3/.onnx)', micSync: 'Mic Lip-Sync', voiceDemo: 'Voice Demo',
        voiceHint: 'Upload a voice model or enable mic',
        charSelectTitle: 'Character & Duo Partner', mainCharLabel: 'Primary Character', duoPartnerLabel: 'Duo Mode Partner', toggleDuoNow: 'Toggle Duo Mode',
        stageModalTitle: 'Stage Background', stDefault: 'Night Default', stBedroom: 'Pink Bedroom', stWilderness: 'Wilderness', stCity: 'City', stUnderwater: 'Underwater', stWasteland: 'Wasteland', stChroma: 'Chroma Green', uploadBg: 'Upload Custom Background (.png/.jpg)', ttsSpeak: 'Speak',
      }}
    }};

    function applyLang(lang) {{
      state.lang = lang;
      const dict = I18N[lang];
      document.querySelectorAll('[data-i18n]').forEach(el => {{
        const k = el.getAttribute('data-i18n');
        if (dict[k]) el.textContent = dict[k];
      }});
    }}

    function showToast(msg) {{
      const t = document.getElementById('toast');
      t.textContent = msg;
      t.classList.add('show');
      clearTimeout(showToast._tid);
      showToast._tid = setTimeout(() => t.classList.remove('show'), 2200);
    }}

    // --- 1. Modular Open-Source Runtime (B-Spline / Catmull-Rom / Verlet / Skeleton / Stencil) ---
    __RUNTIME_MODULES__

    // --- 2. Verlet Position-Based Physics Engine ---
    function createPhysics() {{ return {{
      hairFront: new VerletStrand([
        {{ length: 0.75, reaction: 1.5, damping: 2.5, stiffness: 42, scale: 18 }},
        {{ length: 0.95, reaction: 1.75, damping: 2.3, stiffness: 34, scale: 26 }},
        {{ length: 1.15, reaction: 2.0, damping: 2.1, stiffness: 28, scale: 32 }},
      ]),
      hairSideR: new VerletStrand([
        {{ length: 0.95, reaction: 1.55, damping: 2.6, stiffness: 38, scale: 20 }},
        {{ length: 1.15, reaction: 1.80, damping: 2.4, stiffness: 30, scale: 28 }},
        {{ length: 1.35, reaction: 2.05, damping: 2.2, stiffness: 24, scale: 35 }},
      ]),
      hairSideL: new VerletStrand([
        {{ length: 0.98, reaction: 1.52, damping: 2.7, stiffness: 36, scale: 20 }},
        {{ length: 1.18, reaction: 1.78, damping: 2.5, stiffness: 28, scale: 28 }},
        {{ length: 1.38, reaction: 2.02, damping: 2.3, stiffness: 23, scale: 35 }},
      ]),
      catTail: new VerletStrand([
        {{ length: 0.90, reaction: 1.55, damping: 2.5, stiffness: 30, scale: 20 }},
        {{ length: 1.25, reaction: 1.95, damping: 2.2, stiffness: 20, scale: 30 }},
      ]),
      hairBack: new VerletStrand([
        {{ length: 1.05, reaction: 1.50, damping: 2.5, stiffness: 32, scale: 22 }},
        {{ length: 1.25, reaction: 1.75, damping: 2.3, stiffness: 24, scale: 34 }},
        {{ length: 1.45, reaction: 2.00, damping: 2.1, stiffness: 18, scale: 44 }},
      ]),
      ahoge: new VerletStrand([
        {{ length: 0.65, reaction: 2.2, damping: 2.2, stiffness: 50, scale: 32 }},
        {{ length: 0.85, reaction: 2.55, damping: 2.0, stiffness: 40, scale: 38 }},
      ]),
      hornEar: new VerletStrand([{{ length: 0.8, reaction: 1.15, damping: 4.0, stiffness: 82, scale: 12 }}]),
      eyeJellyX: new VerletStrand([{{ length: 0.6, reaction: 1.45, damping: 4.4, stiffness: 95, scale: 4.0 }}]),
      eyeJellyY: new VerletStrand([{{ length: 0.6, reaction: 1.45, damping: 4.4, stiffness: 95, scale: 3.5 }}]),
      lashWiggle: new VerletStrand([{{ length: 0.5, reaction: 1.35, damping: 4.8, stiffness: 120, scale: 3.6 }}]),
      skirt: new VerletStrand([
        {{ length: 1.05, reaction: 1.55, damping: 2.4, stiffness: 25, scale: 20 }},
        {{ length: 1.35, reaction: 1.80, damping: 2.2, stiffness: 22, scale: 24 }},
      ]),
      ribbon: new VerletStrand([
        {{ length: 0.9, reaction: 1.55, damping: 2.4, stiffness: 36, scale: 18 }},
        {{ length: 1.15, reaction: 1.75, damping: 2.3, stiffness: 28, scale: 22 }},
      ]),
      armR: new VerletStrand([{{ length: 1.0, reaction: 1.45, damping: 3.2, stiffness: 44, scale: 20 }}]),
      armL: new VerletStrand([{{ length: 1.0, reaction: 1.45, damping: 3.2, stiffness: 44, scale: 20 }}]),
    }}; }}

    function createSkirtPull() {{ return {{
      active: false,
      targetX: 0, targetY: 0,
      pullX: 0, pullY: 0,
      velX: 0, velY: 0,
      grabU: 0.5, grabV: 0.72,
      holdLevel: 0,
    }}; }}

    let physics = createPhysics();
    let skirtPull = createSkirtPull();
    let motionHistory = {{}};
    const blinkController = new BlinkController();

    // --- 3. State ---
    const state = {{
      lang: 'zh',
      themeIdx: 0,
      stageIdx: 0,
      duoMode: false, duoPartner: 'silver', duoCharL: '{default_char_key}', duoCharR: ('{default_char_key}' === 'cyber_diva' ? 'blue_rose' : 'cyber_diva'), stageId: 'city', customBgUrl: null, ttsActive: false,
      breezeOn: false,
      mode: 'track',
      expr: 'happy',
      AngleX: 0, AngleY: 0, AngleZ: 0, BodyAngleZ: 0,
      GazeX: 0, GazeY: 0,
      EyeOpen: 1, EyeSmile: 0.2,
      MouthOpen: 0.36, MouthForm: 0.65,
      CheekPuff: 0, StarryEyes: 0, BlushAmt: 0, AngryAmt: 0, TiredAmt: 0,
      PhysStrength: 1.25,
      transBrows: true, transLashes: true, bangShadow: true,
      autoBlink: true, wireframe: false,
      waveMode: 'none',
      ArmR: 0, ArmL: 0,
      outfit: 'classic',
      showSkirtFront: true, showNeckBow: true, showBackBow: true, showHorns: true,
      targetX: 0, targetY: 0,
      zoom: 1.0, panX: 0, panY: 0,
      voiceDemoActive: false,
      micActive: false,
      voiceMouthOverride: 0,
    }};

    const EXPR_PRESETS = {{
      happy:  {{ EyeOpen: 1.0,  EyeSmile: 0.35, MouthOpen: 0.36, MouthForm: 0.65, CheekPuff: 0.0,  StarryEyes: 0 }},
      shy:    {{ EyeOpen: 0.82, EyeSmile: 0.45, MouthOpen: 0.0,  MouthForm: 0.35, CheekPuff: 0.0,  StarryEyes: 0 }},
      angry:  {{ EyeOpen: 0.78, EyeSmile: 0.0,  MouthOpen: 0.0,  MouthForm: -0.96, CheekPuff: 0.92, StarryEyes: 0 }},
      tired:  {{ EyeOpen: 0.0,  EyeSmile: 0.0,  MouthOpen: 0.0,  MouthForm: -0.15, CheekPuff: 0.0, StarryEyes: 0 }},
      starry: {{ EyeOpen: 1.08, EyeSmile: 0.75, MouthOpen: 0.85, MouthForm: 0.9,  CheekPuff: 0.0,  StarryEyes: 1 }},
    }};

    // --- 4. WebGL2 Renderer ---
    const canvas = document.getElementById('glCanvas');
    const gl = canvas.getContext('webgl2', {{
      alpha: true, antialias: true, stencil: true, premultipliedAlpha: true, preserveDrawingBuffer: true
    }});

    const VS_SRC = `#version 300 es
    in vec2 a_pos;
    in vec2 a_uv;
    uniform vec2 u_res;
    uniform vec2 u_canvasSize;
    uniform float u_zoom;
    uniform vec2 u_pan;
    out vec2 v_uv;
    void main() {{
      v_uv = a_uv;
      float aspectCanvas = u_res.x / u_res.y;
      float aspectModel = u_canvasSize.x / u_canvasSize.y;
      float scale = (aspectCanvas > aspectModel)
        ? (u_res.y * 0.94 / u_canvasSize.y)
        : (u_res.x * 0.94 / u_canvasSize.x);
      scale *= u_zoom;
      vec2 centered = (a_pos - u_canvasSize * 0.5) * scale + u_pan;
      vec2 clip = vec2(centered.x / (u_res.x * 0.5), -centered.y / (u_res.y * 0.5));
      gl_Position = vec4(clip, 0.0, 1.0);
    }}`;

    const FS_SRC = `#version 300 es
    precision mediump float;
    in vec2 v_uv;
    uniform sampler2D u_tex;
    uniform float u_alpha;
    uniform int u_mode;
    uniform vec3 u_tint;
    out vec4 outColor;
    void main() {{
      vec4 c = texture(u_tex, v_uv);
      if (u_mode == 1) {{
        if (c.a < 0.08) discard;
        outColor = vec4(0.0);
        return;
      }}
      if (u_mode == 3) {{
        float a = c.a * u_alpha;
        outColor = vec4(u_tint * a, a);
        return;
      }}
      if (u_mode == 2) {{
        float a = c.a * u_alpha;
        vec3 tinted = mix(c.rgb, c.rgb * u_tint * 1.45, 0.72);
        outColor = vec4(clamp(tinted, 0.0, 1.0) * a, a);
        return;
      }}
      if (u_mode == 4) {{
        float a = c.a * u_alpha;
        vec2 dL = (v_uv - vec2(0.285, 0.705)) / vec2(0.155, 0.092);
        vec2 dR = (v_uv - vec2(0.715, 0.705)) / vec2(0.155, 0.092);
        float bL = exp(-dot(dL, dL) * 2.0);
        float bR = exp(-dot(dR, dR) * 2.0);
        float bMask = clamp(bL + bR, 0.0, 1.0);
        float hatch = smoothstep(0.45, 0.95, sin(v_uv.x * 110.0 + v_uv.y * 55.0)) * smoothstep(0.42, 0.85, bMask);
        float b = bMask * u_tint.x * 0.15;
        vec3 col = mix(c.rgb, vec3(1.0, 0.26, 0.36), b);
        col = mix(col, vec3(0.96, 0.30, 0.38), hatch * u_tint.x * 0.14);
        outColor = vec4(col * a, a);
        return;
      }}
      if (u_mode == 5) {{
        float diag = v_uv.x * 0.55 + (1.0 - v_uv.y) * 0.45;
        float ph = u_tint.y;
        float w1 = (1.0 - smoothstep(0.34, 0.38, diag));
        float w2 = smoothstep(0.34, 0.38, diag) * (1.0 - smoothstep(0.61, 0.65, diag));
        float w3 = smoothstep(0.61, 0.65, diag);
        float a1 = smoothstep(0.03, 0.15, ph) * (1.0 - smoothstep(0.80, 0.94, ph));
        float a2 = smoothstep(0.28, 0.40, ph) * (1.0 - smoothstep(0.82, 0.96, ph));
        float a3 = smoothstep(0.53, 0.65, ph) * (1.0 - smoothstep(0.84, 0.98, ph));
        float seq = clamp(w1 * a1 + w2 * a2 + w3 * a3, 0.0, 1.0);
        float a = c.a * u_alpha * seq;
        outColor = vec4(c.rgb * a, a);
        return;
      }}
      float a = c.a * u_alpha;
      outColor = vec4(c.rgb * a, a);
    }}`;

    function compileShader(type, src) {{
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return s;
    }}

    const prog = gl.createProgram();
    gl.attachShader(prog, compileShader(gl.VERTEX_SHADER, VS_SRC));
    gl.attachShader(prog, compileShader(gl.FRAGMENT_SHADER, FS_SRC));
    gl.linkProgram(prog);
    gl.useProgram(prog);

    const loc = {{
      a_pos: gl.getAttribLocation(prog, 'a_pos'),
      a_uv: gl.getAttribLocation(prog, 'a_uv'),
      u_res: gl.getUniformLocation(prog, 'u_res'),
      u_canvasSize: gl.getUniformLocation(prog, 'u_canvasSize'),
      u_zoom: gl.getUniformLocation(prog, 'u_zoom'),
      u_pan: gl.getUniformLocation(prog, 'u_pan'),
      u_tex: gl.getUniformLocation(prog, 'u_tex'),
      u_alpha: gl.getUniformLocation(prog, 'u_alpha'),
      u_mode: gl.getUniformLocation(prog, 'u_mode'),
      u_tint: gl.getUniformLocation(prog, 'u_tint'),
    }};

    let partMap = {{}};
    let partList = [];
    let gpuParts = [];
    let waveTextures = {{}};
    const rigGpuCache = {{}};

    function initPartGPU(p) {{
      const cols = p.meshCols, rows = p.meshRows;
      const vCount = (cols + 1) * (rows + 1);
      const posArr = new Float32Array(vCount * 2);
      const uvArr = new Float32Array(vCount * 2);
      const idx = [];
      for (let r = 0; r <= rows; r++) {{
        const v = r / rows;
        for (let c = 0; c <= cols; c++) {{
          const u = c / cols;
          const i = (r * (cols + 1) + c) * 2;
          uvArr[i] = u; uvArr[i + 1] = v;
          posArr[i] = p.bounds.x + u * p.bounds.w;
          posArr[i + 1] = p.bounds.y + v * p.bounds.h;
        }}
      }}
      for (let r = 0; r < rows; r++) {{
        for (let c = 0; c < cols; c++) {{
          const i0 = r * (cols + 1) + c, i1 = i0 + 1, i2 = i0 + cols + 1, i3 = i2 + 1;
          idx.push(i0, i1, i2, i1, i3, i2);
        }}
      }}
      const posBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
      gl.bufferData(gl.ARRAY_BUFFER, posArr, gl.DYNAMIC_DRAW);
      const uvBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, uvBuf);
      gl.bufferData(gl.ARRAY_BUFFER, uvArr, gl.STATIC_DRAW);
      const idxBuf = gl.createBuffer();
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(idx), gl.STATIC_DRAW);
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      const img = new Image();
      img.onload = () => {{
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      }};
      img.src = p.dataUri;
      return {{ ...p, posArr, posBuf, uvBuf, idxBuf, idxCount: idx.length, tex }};
    }}

    let ANCHOR_BODY = RIG_DATA.anchors.bodyPivot;
    let ANCHOR_NECK = RIG_DATA.anchors.neckPivot;
    let ANCHOR_HEAD = RIG_DATA.anchors.headPivot;

    function buildGpuCacheFor(cid) {{
      if (rigGpuCache[cid]) return rigGpuCache[cid];
      const rd = CHAR_RIGS[cid];
      const pList = [...rd.parts].sort((a, b) => a.zIndex - b.zIndex);
      const pMap = {{}};
      const gParts = pList.map(p => {{
        const gp = initPartGPU(p);
        pMap[p.id] = gp;
        return gp;
      }});
      const wTex = {{}};
      if (rd.waveArms) {{
        for (const [wid, wm] of Object.entries(rd.waveArms)) {{
          const wtex = gl.createTexture();
          gl.bindTexture(gl.TEXTURE_2D, wtex);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
          const wimg = new Image();
          wimg.onload = () => {{
            gl.bindTexture(gl.TEXTURE_2D, wtex);
            gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, wimg);
          }};
          wimg.src = wm.dataUri;
          wTex[wid] = {{ tex: wtex, bounds: wm.bounds }};
        }}
      }}
      if (rd.fistArms) {{
        for (const [fid, fm] of Object.entries(rd.fistArms)) {{
          const ftex = gl.createTexture();
          gl.bindTexture(gl.TEXTURE_2D, ftex);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
          const fimg = new Image();
          fimg.onload = () => {{ gl.bindTexture(gl.TEXTURE_2D, ftex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, fimg); }};
          fimg.src = fm.dataUri;
          wTex[fid] = {{ tex: ftex }};
        }}
      }}
      rigGpuCache[cid] = {{ rd, pList, pMap, gParts, wTex,
        physics: createPhysics(), skirtPull: createSkirtPull(), history: {{}} }};
      return rigGpuCache[cid];
    }}

    function switchCharacter(cid) {{
      if (!CHAR_RIGS[cid]) {{
        showToast(state.lang === 'zh' ? '当前轻量预览版仅内置 Pink Demon，请下载完整版体验全部角色' : 'Lite preview includes Pink Demon only; download full version for all 4 characters');
        return false;
      }}
      currentCharId = cid;
      const c = buildGpuCacheFor(cid);
      RIG_DATA = c.rd;
      physics = c.physics; skirtPull = c.skirtPull; motionHistory = c.history;
      partList = c.pList;
      partMap = c.pMap;
      gpuParts = c.gParts;
      waveTextures = c.wTex;
      ANCHOR_BODY = RIG_DATA.anchors.bodyPivot;
      ANCHOR_NECK = RIG_DATA.anchors.neckPivot;
      ANCHOR_HEAD = RIG_DATA.anchors.headPivot;
      document.querySelectorAll('[data-char]').forEach(b => {{
        b.classList.toggle('active', b.getAttribute('data-char') === cid);
      }});
      const CHAR_TITLES = {{
        silver_crown: ['Silver Crown — Live2D虚拟陪伴', 'Silver Crown — 暗夜皇室'],
        pink_demon: ['Pink Demon — Live2D虚拟陪伴', 'Pink Demon — 暗夜女仆'],
        blue_rose: ['Blue Rose Cafe — Live2D虚拟陪伴', 'Blue Rose Cafe — 蓝玫瑰猫耳女仆'],
        cyber_diva: ['Cyber Diva — Live2D虚拟陪伴', 'Cyber Diva — 虚拟歌姬'],
        neon_candy: ['Neon Candy — Live2D虚拟陪伴', 'Neon Candy — 霓虹甜心'],
      }};
      const [docTitle, cardTitle] = CHAR_TITLES[cid] || CHAR_TITLES.pink_demon;
      document.title = docTitle;
      const bt = document.getElementById('brandTitle');
      if (bt) bt.textContent = cardTitle;
      return true;
    }}
    switchCharacter(currentCharId);
    let lastAnimT = 0, lastAnimDt = 0.016;
    function withCharacterContext(cid, fn) {{
      const c = buildGpuCacheFor(cid);
      const prevId = currentCharId, prevRd = RIG_DATA, prevPl = partList, prevPm = partMap, prevGp = gpuParts, prevWt = waveTextures, prevAB = ANCHOR_BODY, prevAN = ANCHOR_NECK, prevAH = ANCHOR_HEAD;
      const prevPhysics = physics, prevSkirt = skirtPull, prevHistory = motionHistory;
      physics = c.physics; skirtPull = c.skirtPull; motionHistory = c.history;
      currentCharId = cid; RIG_DATA = c.rd; partList = c.pList; partMap = c.pMap; gpuParts = c.gParts; waveTextures = c.wTex;
      ANCHOR_BODY = RIG_DATA.anchors.bodyPivot; ANCHOR_NECK = RIG_DATA.anchors.neckPivot; ANCHOR_HEAD = RIG_DATA.anchors.headPivot;
      try {{ fn(); }} finally {{
        physics = prevPhysics; skirtPull = prevSkirt; motionHistory = prevHistory;
        currentCharId = prevId; RIG_DATA = prevRd; partList = prevPl; partMap = prevPm; gpuParts = prevGp; waveTextures = prevWt;
        ANCHOR_BODY = prevAB; ANCHOR_NECK = prevAN; ANCHOR_HEAD = prevAH;
      }}
    }}

    // --- 5. Unified Body -> Neck -> Head FK ---

    let liveBounce = 0, liveHipSway = 0, skeletonFrame = null;
    function evalTorsoPoint(x, y, breath) {{ return skeletonFrame.torso(x, y); }}
    function evalNeckPoint(x, y) {{ return skeletonFrame.neck(x, y); }}
    function applyHeadTransform(x, y, craniumAnchor, parallaxX = 1, parallaxY = parallaxX) {{
      return skeletonFrame.head(x, y, parallaxX, parallaxY);
    }}

    const CHAR_PHYS_MULT = {{
      silver_crown: {{ hair: 1.12, skirt: 1.16, ribbon: 1.20, ear: 0.96, bounce: 0.98, eyeJelly: 0.96 }},
      pink_demon:   {{ hair: 1.22, skirt: 1.25, ribbon: 1.16, ear: 1.22, bounce: 1.14, eyeJelly: 1.00 }},
      blue_rose:    {{ hair: 1.16, skirt: 1.22, ribbon: 1.24, ear: 1.42, bounce: 1.10, eyeJelly: 1.02 }},
      cyber_diva:   {{ hair: 1.20, skirt: 1.24, ribbon: 1.28, ear: 1.14, bounce: 1.20, eyeJelly: 1.08 }},
      neon_candy:   {{ hair: 1.18, skirt: 1.10, ribbon: 1.16, ear: 1.12, bounce: 1.16, eyeJelly: 1.06 }},
    }};

    function deformAllParts(t, dt) {{
      const cpm = {{ ...CHAR_PHYS_MULT.pink_demon, ...CHAR_PHYS_MULT[currentCharId], ...RIG_DATA.autoRig?.physicsMultipliers }};
      const profile = RIG_DATA.autoRig?.motionProfile || {{ tempo: 1, sway: 1 }};
      const localT = t * profile.tempo;
      if (t - (motionHistory.time ?? t) > 0.3) {{
        Object.values(physics).forEach(chain => chain.reset());
        Object.keys(motionHistory).forEach(key => delete motionHistory[key]);
      }}
      motionHistory.time = t;
      physics.eyeJellyX.links.forEach(link => {{ link.scale = 4.0 * cpm.eyeJelly; }});
      physics.eyeJellyY.links.forEach(link => {{ link.scale = 3.5 * cpm.eyeJelly; }});
      const energy = state.expr === 'tired' ? 0.28 : (state.expr === 'starry' || state.expr === 'happy' ? 1.28 : (state.expr === 'angry' ? 1.28 : (state.expr === 'shy' ? 0.78 : 0.95)));
      const breathFreq = state.expr === 'angry' ? 4.6 : (state.expr === 'tired' ? 1.35 : 2.35);
      const breath = Math.sin(localT * breathFreq) * (state.expr === 'angry' ? 1.45 : 1.0);
      liveBounce = (Math.sin(t * 2.8) * 2.2 + Math.sin(t * 5.6) * 0.7) * energy * cpm.bounce;
      liveHipSway = Math.sin(t * 1.45) * (state.expr === 'shy' ? 2.6 : 4.2) * energy;
      const ps = state.PhysStrength;
      liveHipSway *= profile.sway;
      skeletonFrame = RigSkeleton.createFrame(ANCHOR_BODY, ANCHOR_NECK, ANCHOR_HEAD,
        state, liveHipSway, liveBounce, breath);

      const derivative = (key, scale) => {{
        const previous = motionHistory[key] ?? state[key];
        motionHistory[key] = state[key];
        return Math.max(-24, Math.min(24, (state[key] - previous) / Math.max(dt, 0.001) * scale));
      }};
      const accX = derivative('AngleX', 0.08), accY = derivative('AngleY', 0.08);
      const gAccX = derivative('GazeX', 0.15), gAccY = derivative('GazeY', 0.15);

      const angryHuff = state.expr === 'angry' ? Math.sin(t * 10.0) * 0.55 : 0;
      const breeze = state.breezeOn ? Math.sin(t * 1.5) * 3.2 + Math.cos(t * 3.1) * 1.3 + 2.6 : 0;
      const wind = Math.sin(t * 1.7) * 0.55 + Math.sin(t * 3.1 + 0.8) * 0.28 + angryHuff + breeze;
      const waveEnergy = state.waveMode !== 'none' ? Math.sin(t * 5.1) * 0.45 : 0;
      const bodyDrive = -state.BodyAngleZ * 0.55 - accX * 0.55 + wind + waveEnergy * 0.5;

      physics.hairFront.step(dt, (-state.AngleZ * 0.90 - accX * 1.25 - accY * 0.40 + wind * 1.10 + waveEnergy * 0.55) * cpm.hair);
      physics.hairSideR.step(dt, (-state.AngleZ * 0.85 - accX * 1.05 + wind * 1.00 + waveEnergy * 0.35) * cpm.hair);
      physics.hairSideL.step(dt, (-state.AngleZ * 0.85 - accX * 1.05 + wind * 0.92 - waveEnergy * 0.30) * cpm.hair);
      physics.hairBack.step(dt, (bodyDrive * 1.15 - accX * 0.65 + wind * 0.85) * cpm.hair);
      physics.catTail.step(dt, (bodyDrive * 1.10 + Math.sin(t * (state.expr === 'happy' ? 3.2 : 1.8)) * 0.42) * cpm.ear);
      physics.ahoge.step(dt, (-state.AngleZ * 1.05 - accX * 1.45 - accY * 0.75 + wind * 2.2 + waveEnergy * 0.9) * cpm.hair);
      physics.hornEar.step(dt, (-accX * 0.45 + (state.expr === 'shy' || state.expr === 'happy' ? Math.sin(t * 4.5) * 0.35 : 0)) * cpm.ear);
      physics.eyeJellyX.step(dt, gAccX + accX * 0.35);
      physics.eyeJellyY.step(dt, gAccY + accY * 0.35);
      physics.lashWiggle.step(dt, (1 - state.EyeOpen) * 1.8);
      const sb = RIG_DATA.skirtBones || {{ pullAmplitude: 1.18, elasticity: 1.25 }};
      const spK = 155 * sb.elasticity, spD = 13.5;
      const tgtX = skirtPull.active ? skirtPull.targetX : 0;
      const tgtY = skirtPull.active ? skirtPull.targetY : 0;
      const grabSteps = Math.max(1, Math.ceil(dt * 240)), grabDt = dt / grabSteps;
      for (let i = 0; i < grabSteps; i++) {{
        skirtPull.velX += ((tgtX - skirtPull.pullX) * spK - skirtPull.velX * spD) * grabDt;
        skirtPull.velY += ((tgtY - skirtPull.pullY) * spK - skirtPull.velY * spD) * grabDt;
        skirtPull.pullX += skirtPull.velX * grabDt;
        skirtPull.pullY += skirtPull.velY * grabDt;
      }}
      const holdTarget = skirtPull.active ? 1.0 : 0.0;
      const holdSpeed = skirtPull.active ? 10.0 : 3.6;
      skirtPull.holdLevel += (holdTarget - skirtPull.holdLevel) * motionBlend(holdSpeed, dt);
      const grabBoost = skirtPull.active ? 1.35 : 1.0;
      physics.skirt.step(dt, (bodyDrive * 1.25 * grabBoost + skirtPull.velX * 0.10) * cpm.skirt);
      physics.ribbon.step(dt, (bodyDrive * 1.15 - accX * 0.5) * cpm.ribbon);
      physics.armR.step(dt, -state.ArmR * 0.12 + bodyDrive * 0.8);
      physics.armL.step(dt, state.ArmL * 0.12 + bodyDrive * 0.8);

      const craniumAnchor = skeletonFrame.headPivot;
      const cpCheek = Array.from({{ length: 16 }}, (_, idx) => {{
        const i = idx % 4, j = Math.floor(idx / 4);
        const sideSign = i <= 1 ? -1 : 1;
        const outerX = (i === 0 || i === 3) ? (j === 2 ? 11.5 : (j === 3 ? 7.5 : 0)) : (j === 2 ? 2.6 : 0);
        const bulgeX = (j === 2 || j === 3) ? sideSign * state.CheekPuff * outerX : 0;
        const bulgeY = (j === 2 && (i === 1 || i === 2)) ? state.CheekPuff * 2.0 : 0;
        return [bulgeX, bulgeY];
      }});

      for (const p of gpuParts) {{
        const cols = p.meshCols, rows = p.meshRows;
        const arr = p.posArr;
        for (let r = 0; r <= rows; r++) {{
          const v = r / rows;
          for (let c = 0; c <= cols; c++) {{
            const u = c / cols;
            const x0 = p.bounds.x + u * p.bounds.w;
            const y0 = p.bounds.y + v * p.bounds.h;
            let x = x0, y = y0;

            if (p.id === 'body_inner') {{
              const bp = evalTorsoPoint(x0, y0, breath);
              if (y0 < ANCHOR_NECK[1]) {{ const np = evalNeckPoint(x0, y0); x = np[0]; y = np[1]; }}
              else {{ x = bp[0]; y = bp[1]; }}
            }} else if (p.id === 'neck_shadow') {{
              const np = evalNeckPoint(x0, y0);
              x = np[0] + state.AngleX * 0.16; y = np[1] + Math.max(0, state.AngleY) * 0.10;
            }} else if (p.id === 'bodice') {{
              const bp = evalTorsoPoint(x0, y0, breath);
              const waistFollow = Math.max(0, (v - 0.76) / 0.24);
              const waistW = waistFollow * waistFollow;
              x = bp[0] + state.AngleX * 0.18 * (1 - v) + skirtPull.pullX * 0.045 * waistW * ps;
              y = bp[1] - breath * 1.4 * Math.sin(v * Math.PI) + Math.max(0, skirtPull.pullY) * 0.035 * waistW * ps;
            }} else if (p.id === 'neck_bow_bell' || p.id === 'neck_choker_pendant' || p.id === 'neck_choker' || p.id === 'neck_tie') {{
              const bp = evalNeckPoint(x0, y0);
              const tieOff = physics.ribbon.sample(v);
              x = bp[0] + state.AngleX * 0.25 + tieOff * (p.id === 'neck_tie' ? 0.65 : 0.42) * v * ps;
              y = bp[1] + state.AngleY * 0.15 - Math.abs(tieOff) * 0.06 * v * ps;
            }} else if (p.id === 'arm_R' || p.id === 'arm_L') {{
              const isR = p.id === 'arm_R';
              const useWave = (isR && (state.waveMode === 'right' || state.waveMode === 'both')) || (!isR && state.waveMode === 'both');
              const wb = useWave && waveTextures[p.id + '_wave'] ? waveTextures[p.id + '_wave'].bounds : p.bounds;
              const ax0 = wb.x + u * wb.w, ay0 = wb.y + v * wb.h;
              const shX = p.bounds.x + p.bounds.w * (p.pivot ? p.pivot[0] : (isR ? 0.85 : 0.15));
              const shY = p.bounds.y + p.bounds.h * 0.08;
              const shPt = evalTorsoPoint(shX, shY, breath);
              if (useWave) {{
                const outerW = isR ? Math.max(0, 1 - u * 1.15) : Math.max(0, (u - 0.15) * 1.15);
                const waveDeg = isR ? state.ArmR : -state.ArmL;
                const ang = (waveDeg * 0.45 * Math.PI / 180) * outerW + state.BodyAngleZ * 0.008;
                const pivX = wb.x + wb.w * (isR ? 0.65 : 0.35), pivY = wb.y + wb.h * 0.72;
                const rx = ax0 - pivX, ry = ay0 - pivY;
                const ca = Math.cos(ang), sa = Math.sin(ang);
                x = (pivX + rx * ca - ry * sa) + (shPt[0] - shX);
                y = (pivY + rx * sa + ry * ca) + (shPt[1] - shY);
              }} else {{
                const hold = skirtPull.holdLevel;
                const ab = RIG_DATA.armBones || {{ pressInwardDeg: 16.0, pressBendDeg: 28.0, pressInwardX: 36.0, pressDownY: 14.0 }};
                const idleArmSwing = Math.sin(t * 2.1 + (isR ? 0 : 0.4)) * 3.4 * (isR ? 1 : -1) * energy;
                const pressDeg = hold * (isR ? -ab.pressInwardDeg : ab.pressInwardDeg);
                const baseDeg = (isR ? state.ArmR : -state.ArmL) + idleArmSwing * (1 - hold * 0.72) + pressDeg;
                const joint = p.binding?.elbow || [isR ? 0.40 : 0.60, 0.49];
                const elbow = [p.bounds.x + joint[0] * p.bounds.w, p.bounds.y + joint[1] * p.bounds.h];
                const inertial = (isR ? physics.armR.offset : physics.armL.offset) * 0.004 * ps;
                const bend = (hold * (isR ? -ab.pressBendDeg : ab.pressBendDeg) +
                  Math.sin(t * 1.7 + (isR ? 0 : 0.6)) * 1.5 * energy) * Math.PI / 180 + inertial;
                const armPoint = skeletonFrame.arm(ax0, ay0, [shX, shY], elbow,
                  baseDeg * Math.PI / 180, bend, p.bounds.h * (p.binding?.blendSpan ?? 0.12));
                const forearmW = smoothstep01((v - 0.34) / 0.66);
                x = armPoint[0] + hold * (isR ? ab.pressInwardX : -ab.pressInwardX) * forearmW;
                y = armPoint[1] + hold * ab.pressDownY * forearmW;
              }}
            }} else if (p.id === 'skirt_front' || p.id === 'skirt_back' || p.id === 'skirt_press_fx') {{
              const bp = evalTorsoPoint(x0, y0, breath);
              const isBack = (p.id === 'skirt_back');
              const sb = RIG_DATA.skirtBones || {{ pullAmplitude: 1.18, elasticity: 1.25, waistLockV: 0.28 }};
              const lockV = sb.waistLockV ?? 0.28;
              const rootW = Math.max(0, (v - lockV) / (1 - lockV));
              const hemW = rootW * rootW;
              const isPullingNow = skirtPull.active || Math.abs(skirtPull.pullX) > 0.25 || Math.abs(skirtPull.pullY) > 0.25 || skirtPull.holdLevel > 0.02;
              if (isPullingNow) {{
                const chainOff = physics.skirt.sample(rootW) * (isBack ? 0.88 : 1.0);
                const du = u - skirtPull.grabU, dv = v - skirtPull.grabV;
                const grabFalloff = Math.exp(-(du * du * 4.5 + dv * dv * 3.5));
                const tugScale = (isBack ? 0.65 : 1.0) * sb.pullAmplitude * (0.35 + 0.65 * grabFalloff) * hemW;
                const pullDx = skirtPull.pullX * tugScale * ps;
                const pullDy = Math.max(-24 * hemW, skirtPull.pullY * tugScale * 0.78 * ps) - Math.abs(chainOff) * 0.08 * hemW * ps;
                x = bp[0] + (x0 - ANCHOR_BODY[0]) * Math.abs(state.BodyAngleZ) * 0.012 * rootW + chainOff * hemW * ps + pullDx;
                y = bp[1] + pullDy;
              }} else {{
                x = bp[0] + (x0 - ANCHOR_BODY[0]) * Math.abs(state.BodyAngleZ) * 0.012 * rootW + physics.skirt.sample(rootW) * hemW * ps;
                y = bp[1];
              }}
            }} else if (p.id === 'back_bow') {{
              const bp = evalTorsoPoint(x0, y0, breath);
              const wingW = Math.max(0, (v - 0.12) / 0.88);
              x = bp[0] + physics.ribbon.sample(wingW) * wingW * ps; y = bp[1];
            }} else if (p.id === 'cat_tail') {{
              const bp = evalTorsoPoint(x0, y0, breath);
              const rootDist = Math.max(0, Math.min(1, (0.85 - u) * 0.65 + (v - 0.1) * 0.85));
              const tipW = rootDist * rootDist;
              const sway = physics.catTail.sample(rootDist) * tipW * ps + Math.sin(t * 2.1) * 3.2 * tipW * ps;
              x = bp[0] + sway;
              y = bp[1] + Math.cos(t * 2.1) * 1.4 * tipW * ps;
            }} else if (p.id === 'back_hair') {{
              const bhPar = 0.90 - 0.35 * Math.min(1, v / 0.45);
              const hp = applyHeadTransform(x0, y0, craniumAnchor, bhPar);
              const lock = p.binding?.rootLock ?? 0.10;
              const rootLock = Math.max(0, (v - lock) / (1 - lock));
              const sWave = Math.sin(v * Math.PI * 1.8 - t * 2.0) * 2.4 * rootLock * rootLock * ps;
              x = hp[0] + physics.hairBack.sample(rootLock) * rootLock * ps + sWave;
              y = hp[1] + Math.cos(t * 1.9 + v * 2.2) * 1.2 * rootLock * ps;
            }} else if (p.id === 'hair_side_R' || p.id === 'hair_side_L') {{
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 1.0 + 0.06 * Math.min(1, v / 0.35));
              const isL = p.id === 'hair_side_L';
              const chain = isL ? physics.hairSideL : physics.hairSideR;
              const lock = p.binding?.rootLock ?? 0.08;
              const rootLock = Math.max(0, (v - lock) / (1 - lock));
              const curlWave = Math.sin(v * Math.PI * 1.6 - t * 2.2 + (isL ? 0.6 : 0)) * 1.8 * rootLock * rootLock * ps;
              x = hp[0] + chain.sample(rootLock) * rootLock * ps + curlWave;
              y = hp[1] + Math.sin(t * 2.0 + v * 1.8) * 1.0 * rootLock * ps;
            }} else if (p.id === 'hair_bangs') {{
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 1.16);
              const linkOff = physics.hairFront.sample(Math.max(0, (v - (p.binding?.rootLock ?? 0.14)) / (1 - (p.binding?.rootLock ?? 0.14))));
              const rootLock = Math.max(0, (v - 0.14) / 0.86), w2 = rootLock * rootLock;
              const isOuter = (u < 0.28 || u > 0.72) ? 1.0 : 0.0;
              const strandSway = Math.sin(v * Math.PI * 2.0 - t * 2.4 + (u > 0.5 ? 0.7 : 0)) * 1.8 * w2 * isOuter * ps;
              const bangFlutter = Math.sin(u * Math.PI * 3.5 + t * 2.6) * 1.1 * w2 * (1 - isOuter * 0.4) * ps;
              const airLiftY = Math.cos(t * 2.2 + u * 3.5 + v * 2.0) * 0.9 * rootLock * ps - Math.abs(linkOff) * 0.05 * w2 * ps;
              x = hp[0] + linkOff * w2 * ps + bangFlutter + strandSway;
              y = hp[1] + airLiftY;
            }} else if (p.id === 'bun_top') {{
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 1.02);
              const tip = 1 - v;
              const bunOff = physics.ahoge.sample(tip) * tip * 0.45 * ps;
              x = hp[0] + bunOff;
              y = hp[1] + Math.sin(t * 2.6) * 0.8 * tip * ps;
            }} else if (p.id === 'back_jacket' || p.id === 'neck_choker') {{
              const bp = evalTorsoPoint(x0, y0, breath);
              x = bp[0]; y = bp[1];
            }} else if (p.id === 'ahoge') {{
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 1.05);
              const tip = 1 - v;
              const ahogeOff = physics.ahoge.sample(tip) * tip * ps;
              x = hp[0] + ahogeOff + Math.sin(t * 2.4) * 2.0 * tip * tip * ps;
              y = hp[1] + Math.sin(t * 3.0) * 1.5 * tip * ps - Math.abs(ahogeOff) * 0.18;
            }} else if (p.id === 'hair_rose_bow_L') {{
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 1.08);
              const lock = p.binding?.rootLock ?? 0.08;
              const rootLock = Math.max(0, (v - lock) / (1 - lock));
              x = hp[0] + physics.hairSideL.linkOffset(0) * rootLock * 0.85 * ps;
              y = hp[1] + Math.sin(t * 2.0 + v * 1.8) * 0.9 * rootLock * ps;
            }} else if (p.id === 'crown' || p.id === 'sunglasses') {{
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 0.96);
              x = hp[0];
              y = hp[1];
            }} else if (p.id === 'horn_R' || p.id === 'horn_L') {{
              const pivX = p.bounds.x + p.bounds.w * p.pivot[0];
              const pivY = p.bounds.y + p.bounds.h * p.pivot[1];
              const hAng = physics.hornEar.offset * 0.004 * ps;
              const dx = x0 - pivX, dy = y0 - pivY;
              const rx = pivX + dx * Math.cos(hAng) - dy * Math.sin(hAng);
              const ry = pivY + dx * Math.sin(hAng) + dy * Math.cos(hAng);
              const hp = applyHeadTransform(rx, ry, craniumAnchor, 0.92);
              x = hp[0]; y = hp[1];
            }} else if (p.id === 'cat_ear_R' || p.id === 'cat_ear_L') {{
              const isL = p.id === 'cat_ear_L';
              const pivX = p.bounds.x + p.bounds.w * p.pivot[0];
              const pivY = p.bounds.y + p.bounds.h * p.pivot[1];
              const dx = x0 - pivX, dy = y0 - pivY;
              // Lively periodic cat-ear twitch + reactive head-motion bounce
              const waveA = Math.sin(t * 1.35 + (isL ? 0.45 : 0));
              const waveB = Math.sin(t * 6.4 + (isL ? 0.6 : 0));
              const twitchPulse = Math.pow(Math.max(0, waveA * waveB), 2) * (isL ? 1 : -1) * 0.16;
              const idleWiggle = Math.sin(t * 2.2 + (isL ? 0.8 : 0)) * 0.032 * (isL ? 1 : -1);
              const earAng = (twitchPulse + idleWiggle + physics.hornEar.offset * 0.011 * (isL ? 1 : -1)) * ps;
              const ca = Math.cos(earAng), sa = Math.sin(earAng);
              const rx = pivX + dx * ca - dy * sa;
              const ry = pivY + dx * sa + dy * ca;
              const hp = applyHeadTransform(rx, ry, craniumAnchor, 0.96);
              x = hp[0]; y = hp[1];
            }} else if (p.id === 'hair_bow_R' || p.id === 'hair_bow_L' || p.id === 'hair_clip_R' || p.id === 'hair_clip_L') {{
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 1.08);
              x = hp[0] + physics.ribbon.linkOffset(0) * 0.35 * v * ps;
              y = hp[1] + Math.sin(t * 2.2 + (p.id === 'hair_bow_L' ? 0.5 : 0)) * 0.9 * v * ps;
            }} else if (p.id === 'ear_R' || p.id === 'ear_L') {{
              if (currentCharId === 'silver_crown') {{
                const hp = applyHeadTransform(x0, y0, craniumAnchor, 0.48, 0.90);
                const dangle = v > 0.48 ? Math.pow((v - 0.48) / 0.52, 1.3) : 0;
                x = hp[0] + physics.ribbon.linkOffset(0) * 0.42 * dangle * ps;
                y = hp[1];
              }} else {{
                const hp = applyHeadTransform(x0, y0, craniumAnchor, 0.48, 0.90);
                const tipW = p.id === 'ear_R' ? (1 - u) : u;
                x = hp[0] + physics.hornEar.offset * tipW * 0.18 * ps;
                y = hp[1] + physics.hornEar.offset * tipW * 0.35 * ps;
              }}
            }} else if (p.id === 'face_base' || p.id === 'shy_blush') {{
              const [cx, cy] = evalBSplineCage2D(u, v, cpCheek);
              const hp = applyHeadTransform(x0 + cx, y0 + cy, craniumAnchor, 1.0);
              x = hp[0]; y = hp[1];
            }} else if (p.id === 'sleep_zzz') {{
              const zPhase = (t * 0.42) % 1.0;
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 1.15);
              x = hp[0] + Math.sin(t * 2.1) * 2.2;
              y = hp[1] - 2.0 - zPhase * 11.0;
            }} else if (p.id === 'nose') {{
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 1.28);
              x = hp[0]; y = hp[1];
            }} else if (p.id.startsWith('eye_')) {{
              const isREye = p.id.startsWith('eye_R_');
              const scl = isREye ? partMap.eye_R_sclera : partMap.eye_L_sclera;
              const eyeCx0 = scl ? (scl.bounds.x + scl.bounds.w * 0.5) : (p.bounds.x + p.bounds.w * 0.5);
              const eyeCy0 = scl ? (scl.bounds.y + scl.bounds.h * 0.5) : (p.bounds.y + p.bounds.h * 0.5);
              const eyeScale = 0.88;
              const sx0 = eyeCx0 + (x0 - eyeCx0) * eyeScale;
              const sy0 = eyeCy0 + (y0 - eyeCy0) * eyeScale;
              const hp = applyHeadTransform(sx0, sy0, craniumAnchor, 1.04);
              const socketGx = state.GazeX * 1.8;
              const socketGy = state.GazeY * 1.3;
              x = hp[0] + socketGx;
              y = hp[1] + socketGy;
              const hpMid = applyHeadTransform(sx0, eyeCy0, craniumAnchor, 1.04);
              const midY = hpMid[1] + socketGy;
              if (p.id.endsWith('_iris')) {{
                const irisGx = Math.max(-2.8, Math.min(2.8, state.GazeX * 2.2 + physics.eyeJellyX.offset * 0.18 * ps));
                const irisGy = Math.max(-1.8, Math.min(1.8, state.GazeY * 1.5 + physics.eyeJellyY.offset * 0.18 * ps)) * Math.min(1.0, state.EyeOpen);
                const hpC = applyHeadTransform(eyeCx0, eyeCy0, craniumAnchor, 1.04);
                x = (hpC[0] + socketGx) + (x - (hpC[0] + socketGx)) * 0.92 + irisGx;
                y = (hpC[1] + socketGy) + (y - (hpC[1] + socketGy)) * 0.92 + irisGy;
              }} else if (p.id.includes('_highlight_') || p.id.endsWith('_starry')) {{
                const irisGx = Math.max(-2.8, Math.min(2.8, state.GazeX * 2.0 + physics.eyeJellyX.offset * 0.45 * ps));
                const irisGy = Math.max(-1.8, Math.min(1.8, state.GazeY * 1.4 + physics.eyeJellyY.offset * 0.45 * ps)) * Math.min(1.0, state.EyeOpen);
                x += irisGx;
                y += irisGy;
              }} else if (p.id.endsWith('_sclera')) {{
                y = midY + (y - midY) * Math.max(0.08, state.EyeOpen);
                if (v > 0.6) y -= state.EyeSmile * 3.8;
              }} else if (p.id.endsWith('_lashes_lower')) {{
                y -= state.EyeSmile * 3.8 + (1 - state.EyeOpen) * 2.8;
              }} else if (p.id.endsWith('_lashes_upper')) {{
                const outerT = isREye ? (1 - u) : u;
                const drop = (1 - state.EyeOpen) * 12.0;
                const arch = evalCatmullRom1D(u, 0, -state.EyeSmile * 3.2, -state.EyeSmile * 3.2, 0);
                y += drop + arch + physics.lashWiggle.offset * 0.6 * outerT * ps;
              }} else if (p.id.endsWith('_crease')) {{
                y += (1 - state.EyeOpen) * 8.5;
              }}
            }} else if (p.id.startsWith('mouth_')) {{
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 1.06);
              x = hp[0]; y = hp[1];
              const effMouth = Math.max(state.MouthOpen, state.voiceMouthOverride);
              if (p.id === 'mouth_lip_open' || p.id === 'mouth_cavity' || p.id === 'mouth_tongue' || p.id === 'mouth_teeth') {{
                const openY = 0.40 + effMouth * 0.68;
                const cav = partMap.mouth_cavity || p;
                const midY = applyHeadTransform(x0, cav.bounds.y + cav.bounds.h * 0.42, craniumAnchor, 1.06)[1];
                y = midY + (y - midY) * openY;
                x += (u - 0.5) * state.MouthForm * 4.2;
              }} else if (p.id === 'mouth_closed') {{
                const poutArch = (u - 0.5) * (u - 0.5) * -8.0 * state.MouthForm;
                const angryPout = state.AngryAmt * ((u - 0.5) * (u - 0.5) * 14.0 - 2.0 + (u - 0.5) * 2.0);
                y += poutArch + angryPout;
              }}
            }} else if (p.id.startsWith('brow_')) {{
              const hp = applyHeadTransform(x0, y0, craniumAnchor, 1.05);
              const innerU = p.id === 'brow_R' ? u : (1 - u);
              const angrySlant = state.AngryAmt * (innerU * 10.5 - (1 - innerU) * 3.0 + Math.sin(innerU * Math.PI) * 1.2);
              const angryPinch = state.AngryAmt * (p.id === 'brow_R' ? 4.2 : -4.2) * innerU;
              const shyWorry = state.expr === 'shy' ? (-innerU * 3.6 + (1 - innerU) * 1.4) : 0;
              const arch = evalCatmullRom1D(innerU, 0, -state.EyeSmile * 3.5 + state.MouthForm * 1.5, -state.EyeSmile * 2.5, 0);
              x = hp[0] + angryPinch; y = hp[1] + arch + angrySlant + shyWorry - (state.EyeOpen - 1) * 4.0;
            }}
            const idx = (r * (cols + 1) + c) * 2;
            arr[idx] = x; arr[idx + 1] = y;
          }}
        }}
        gl.bindBuffer(gl.ARRAY_BUFFER, p.posBuf);
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, arr);
      }}
    }}

    function drawPart(p, alpha = 1.0, mode = 0, tint = [0.22, 0.18, 0.38], rowStart = 0, rowEnd = -1) {{
      if (alpha <= 0.01) return;
      gl.bindBuffer(gl.ARRAY_BUFFER, p.posBuf);
      gl.enableVertexAttribArray(loc.a_pos);
      gl.vertexAttribPointer(loc.a_pos, 2, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, p.uvBuf);
      gl.enableVertexAttribArray(loc.a_uv);
      gl.vertexAttribPointer(loc.a_uv, 2, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, p.idxBuf);
      gl.activeTexture(gl.TEXTURE0);
      let activeTex = p.tex;
      if (p.id === 'arm_R' && (state.waveMode === 'right' || state.waveMode === 'both') && waveTextures.arm_R_wave) activeTex = waveTextures.arm_R_wave.tex;
      else if (p.id === 'arm_L' && state.waveMode === 'both' && waveTextures.arm_L_wave) activeTex = waveTextures.arm_L_wave.tex;
      else if ((p.id === 'arm_L' || p.id === 'arm_R') && skirtPull.holdLevel > 0.08 && state.waveMode === 'none' && waveTextures[p.id + '_fist']) activeTex = waveTextures[p.id + '_fist'].tex;
      gl.bindTexture(gl.TEXTURE_2D, activeTex);
      gl.uniform1i(loc.u_tex, 0);
      gl.uniform1f(loc.u_alpha, alpha);
      gl.uniform1i(loc.u_mode, mode);
      gl.uniform3fv(loc.u_tint, tint);
      const r0 = Math.max(0, rowStart);
      const r1 = (rowEnd < 0 || rowEnd > p.meshRows) ? p.meshRows : rowEnd;
      if (r1 <= r0) return;
      const idxPerRow = p.meshCols * 6;
      const count = (r1 - r0) * idxPerRow;
      const byteOffset = r0 * idxPerRow * 2;
      gl.drawElements(state.wireframe ? gl.LINE_STRIP : gl.TRIANGLES, count, gl.UNSIGNED_SHORT, byteOffset);
    }}

    function renderCharacterPass(panOffsetX, scaleMul, alphaMul, partnerMode = null) {{
      const dpr = window.devicePixelRatio || 1;
      gl.uniform1f(loc.u_zoom, state.zoom * scaleMul);
      gl.uniform2f(loc.u_pan, (state.panX + panOffsetX) * dpr, state.panY * dpr);

      const effMouth = Math.max(state.MouthOpen, state.voiceMouthOverride);
      const eyeOpenFade = Math.max(0, Math.min(1, (state.EyeOpen - 0.15) / 0.25)) * alphaMul;
      const eyeClosedFade = Math.max(0, Math.min(1, (0.25 - state.EyeOpen) / 0.15)) * alphaMul;
      const mouthOpenFade = Math.max(0, Math.min(1, (effMouth - 0.04) / 0.14)) * alphaMul;
      const isPout = state.MouthForm < -0.35 && effMouth > 0.08 && effMouth < 0.55;
      const mouthClosedFade = (1 - Math.max(0, Math.min(1, effMouth / 0.10))) * alphaMul;

      const OUTFIT_TINTS = {{
        classic: null,
        crimson: [1.35, 0.52, 0.62],
        navy: [0.58, 0.72, 1.38],
        ivory: [1.75, 1.55, 1.62],
      }};

      for (const p of gpuParts) {{
        if (p.id === 'body_inner') {{
          beginClipWrite(gl, CLIP_GROUP.NECK);
          drawPart(p, alphaMul, SHADER_PASS.STANDARD);
          endClip(gl);
          continue;
        }}
        if (p.id === 'neck_shadow') {{
          beginClipTest(gl, CLIP_GROUP.NECK);
          drawPart(p, 0.85 * alphaMul, SHADER_PASS.STANDARD);
          endClip(gl);
          continue;
        }}
        if (p.id === 'face_base') {{
          beginClipWrite(gl, CLIP_GROUP.FACE);
          drawPart(p, alphaMul, state.BlushAmt > 0.01 ? SHADER_PASS.PROCEDURAL_BLUSH : SHADER_PASS.STANDARD, [state.BlushAmt, 0, 0]);
          if (state.bangShadow && partMap.hair_bangs) {{
            beginClipTest(gl, CLIP_GROUP.FACE);
            drawPart(partMap.hair_bangs, 0.16 * alphaMul, SHADER_PASS.SHADOW_MULTIPLY, [0.28, 0.18, 0.34]);
          }}
          endClip(gl);
          continue;
        }}
        if (p.id === 'eye_R_sclera' || p.id === 'eye_L_sclera') {{
          if (eyeOpenFade <= 0.01) continue;
          beginClipWrite(gl, p.id === 'eye_R_sclera' ? CLIP_GROUP.EYE_R : CLIP_GROUP.EYE_L);
          drawPart(p, eyeOpenFade, SHADER_PASS.STANDARD);
          endClip(gl);
          continue;
        }}
        if (p.id.startsWith('eye_') && (p.id.endsWith('_iris') || p.id.includes('_highlight_') || p.id.endsWith('_starry'))) {{
          if (eyeOpenFade <= 0.01) continue;
          const a = p.id.endsWith('_starry') ? (eyeOpenFade * state.StarryEyes) : eyeOpenFade;
          if (a <= 0.01) continue;
          beginClipTest(gl, p.id.startsWith('eye_R_') ? CLIP_GROUP.EYE_R : CLIP_GROUP.EYE_L);
          drawPart(p, a, SHADER_PASS.STANDARD);
          endClip(gl);
          continue;
        }}
        if (p.id.endsWith('_lashes_upper') || p.id.endsWith('_lashes_lower') || p.id.endsWith('_crease')) {{
          drawPart(p, eyeOpenFade, 0); continue;
        }}
        if (p.id.startsWith('eye_') && p.id.endsWith('_closed')) {{
          drawPart(p, eyeClosedFade, 0); continue;
        }}
        if (p.id === 'mouth_cavity') {{
          if (mouthOpenFade <= 0.01 || isPout) continue;
          beginClipWrite(gl, CLIP_GROUP.MOUTH);
          drawPart(p, mouthOpenFade, SHADER_PASS.STANDARD);
          endClip(gl);
          continue;
        }}
        if (p.id === 'mouth_tongue' || p.id === 'mouth_teeth') {{
          if (mouthOpenFade <= 0.01 || isPout) continue;
          beginClipTest(gl, CLIP_GROUP.MOUTH);
          drawPart(p, mouthOpenFade, SHADER_PASS.STANDARD);
          endClip(gl);
          continue;
        }}
        if (p.id === 'mouth_lip_open') {{ if (!isPout) drawPart(p, mouthOpenFade, 0); continue; }}
        if (p.id === 'mouth_pout') {{ if (isPout) drawPart(p, mouthOpenFade, 0); continue; }}
        if (p.id === 'mouth_closed') {{ drawPart(p, mouthClosedFade, 0); continue; }}
        if (p.id === 'shy_blush') {{
          if (state.BlushAmt > 0.01) drawPart(p, state.BlushAmt * 0.52 * alphaMul, 0);
          continue;
        }}
        if (p.id === 'sleep_zzz') {{
          if (state.TiredAmt > 0.01) {{
            const zPhase = ((performance.now() * 0.001) * 0.42) % 1.0;
            drawPart(p, state.TiredAmt * 0.94 * alphaMul, 5, [state.TiredAmt, zPhase, 0]);
          }}
          continue;
        }}

        if (p.id === 'skirt_press_fx') {{
          if (skirtPull.holdLevel > 0.02) drawPart(p, Math.min(0.34, skirtPull.holdLevel * 0.34) * alphaMul, 0);
          continue;
        }}
        if (p.id === 'skirt_front' && !state.showSkirtFront) continue;
        if ((p.id === 'neck_bow_bell' || p.id === 'neck_choker_pendant' || p.id === 'neck_choker' || p.id === 'neck_tie') && !state.showNeckBow) continue;
        if (p.id === 'back_bow' && !state.showBackBow) continue;
        if ((p.id === 'horn_R' || p.id === 'horn_L' || p.id === 'crown' || p.id === 'hair_rose_bow_L' || p.id === 'cat_ear_R' || p.id === 'cat_ear_L' || p.id === 'hair_bow_R' || p.id === 'hair_bow_L' || p.id === 'hair_clip_R' || p.id === 'hair_clip_L' || p.id === 'sunglasses') && !state.showHorns) continue;

        const isCloth = ['bodice', 'back_jacket', 'skirt_front', 'skirt_back', 'arm_R', 'arm_L', 'back_bow', 'neck_bow_bell', 'neck_choker_pendant', 'neck_choker', 'hair_rose_bow_L', 'hair_bow_R', 'hair_bow_L', 'neck_tie', 'hair_clip_R', 'hair_clip_L'].includes(p.id);
        const isHair = ['back_hair', 'hair_side_R', 'hair_side_L', 'hair_bangs', 'ahoge', 'bun_top'].includes(p.id);
        if (partnerMode === 'silver') {{
          if (isHair) {{ drawPart(p, alphaMul, 2, [0.85, 0.88, 0.98]); continue; }}
          if (isCloth) {{ drawPart(p, alphaMul, 2, [0.55, 0.72, 1.42]); continue; }}
        }} else if (partnerMode === 'shadow') {{
          if (isHair) {{ drawPart(p, alphaMul, 2, [0.48, 0.42, 0.72]); continue; }}
          if (isCloth) {{ drawPart(p, alphaMul, 2, [1.35, 0.52, 0.62]); continue; }}
        }}
        const tint = OUTFIT_TINTS[state.outfit];
        const frontArmsActive = (skirtPull.holdLevel > 0.05 && state.waveMode === 'none');
        if (frontArmsActive && (p.id === 'arm_R' || p.id === 'arm_L')) {{
          const splitRow = Math.floor(p.meshRows * 0.56);
          drawPart(p, alphaMul, (isCloth && tint) ? 2 : 0, tint || [1, 1, 1], 0, splitRow);
        }} else {{
          drawPart(p, alphaMul, (isCloth && tint) ? 2 : 0, tint || [1, 1, 1]);
        }}
        if (frontArmsActive && p.id === 'bodice') {{
          for (const armId of ['arm_R', 'arm_L']) {{
            const ap = partMap[armId];
            if (!ap) continue;
            const splitRow = Math.floor(ap.meshRows * 0.56);
            if (partnerMode === 'silver') drawPart(ap, alphaMul, 2, [0.55, 0.72, 1.42], splitRow, ap.meshRows);
            else if (partnerMode === 'shadow') drawPart(ap, alphaMul, 2, [1.35, 0.52, 0.62], splitRow, ap.meshRows);
            else drawPart(ap, alphaMul, (tint) ? 2 : 0, tint || [1, 1, 1], splitRow, ap.meshRows);
          }}
        }}
      }}

      if (state.transBrows) {{
        const browA = (0.68 + 0.14 * state.AngryAmt) * alphaMul;
        if (partMap.brow_R) drawPart(partMap.brow_R, browA, 0);
        if (partMap.brow_L) drawPart(partMap.brow_L, browA, 0);
      }}
      if (state.transLashes && eyeOpenFade > 0.01) {{
        if (partMap.eye_R_lashes_upper) drawPart(partMap.eye_R_lashes_upper, 0.28 * eyeOpenFade, 0);
        if (partMap.eye_L_lashes_upper) drawPart(partMap.eye_L_lashes_upper, 0.28 * eyeOpenFade, 0);
      }}
    }}

    function renderFrame() {{
      const dpr = window.devicePixelRatio || 1;
      const cw = canvas.clientWidth * dpr, ch = canvas.clientHeight * dpr;
      if (canvas.width !== cw || canvas.height !== ch) {{ canvas.width = cw; canvas.height = ch; }}
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clearColor(0, 0, 0, 0);
      gl.clearStencil(0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.STENCIL_BUFFER_BIT);
      gl.useProgram(prog);
      gl.uniform2f(loc.u_res, canvas.width, canvas.height);
      gl.uniform2f(loc.u_canvasSize, RIG_DATA.canvasWidth, RIG_DATA.canvasHeight);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.disable(gl.STENCIL_TEST);

      if (state.duoMode) {{
        const offset = Math.min(185, canvas.clientWidth * 0.21);
        withCharacterContext(state.duoCharL, () => {{
          renderCharacterPass(-offset, 0.86, 1.0, null);
        }});
        gl.clear(gl.STENCIL_BUFFER_BIT);
        withCharacterContext(state.duoCharR, () => {{
          renderCharacterPass(offset, 0.86, 1.0, null);
        }});
      }} else {{
        renderCharacterPass(0, 1.0, 1.0);
      }}
    }}

    // --- 6. Audio / Voice & Face Capture ---
    let audioCtx = null, analyser = null, micStream = null, audioEl = null;
    function ensureAudioAnalyser(sourceNode) {{
      analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      sourceNode.connect(analyser);
    }}

    document.getElementById('voiceFileInput').addEventListener('change', e => {{
      const file = e.target.files?.[0];
      if (!file) return;
      document.getElementById('voiceBadge').textContent = file.name.slice(0, 14);
      if (/\.(wav|mp3|ogg|m4a)$/i.test(file.name)) {{
        const url = URL.createObjectURL(file);
        if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        if (audioEl) audioEl.pause();
        audioEl = new Audio(url);
        const src = audioCtx.createMediaElementSource(audioEl);
        ensureAudioAnalyser(src);
        src.connect(audioCtx.destination);
        audioEl.play().catch(() => {{}});
        document.getElementById('voiceStatus').textContent = 'Playing audio lip-sync: ' + file.name;
        showToast('已加载音频并驱动口型: ' + file.name);
      }} else {{
        document.getElementById('voiceStatus').textContent = 'Model staged: ' + file.name;
        showToast('语音模型已挂载: ' + file.name);
      }}
    }});

    document.getElementById('btnMicSync').addEventListener('click', async () => {{
      const btn = document.getElementById('btnMicSync');
      if (state.micActive) {{
        state.micActive = false;
        if (micStream) micStream.getTracks().forEach(t => t.stop());
        btn.classList.remove('active');
        document.getElementById('voiceBadge').textContent = 'Idle';
        return;
      }}
      try {{
        micStream = await navigator.mediaDevices.getUserMedia({{ audio: true }});
        if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const src = audioCtx.createMediaStreamSource(micStream);
        ensureAudioAnalyser(src);
        state.micActive = true;
        btn.classList.add('active');
        document.getElementById('voiceBadge').textContent = 'Mic Live';
        document.getElementById('voiceStatus').textContent = 'Microphone lip-sync active';
      }} catch (err) {{
        showToast('无法访问麦克风，可使用语音演示测试口型');
      }}
    }});

    document.getElementById('btnVoiceDemo').addEventListener('click', () => {{
      state.voiceDemoActive = !state.voiceDemoActive;
      document.getElementById('btnVoiceDemo').classList.toggle('active', state.voiceDemoActive);
      document.getElementById('voiceBadge').textContent = state.voiceDemoActive ? 'Demo' : 'Ready';
    }});

    // --- 7. Main Loop ---
    let lastTime = performance.now(), frames = 0, fpsTimer = 0, animationTime = 0;
    function tick(now) {{
      const dtRaw = (now - lastTime) / 1000;
      lastTime = now;
      const dt = Math.max(0.001, Math.min(0.05, dtRaw));
      animationTime += dt;
      const t = animationTime;

      frames++; fpsTimer += dtRaw;
      if (fpsTimer >= 0.5) {{
        const fps = Math.round(frames / fpsTimer);
        frames = 0; fpsTimer = 0;
        document.getElementById('statusText').textContent = `WebGL2 · 骨骼与物理 v2 · ${{RIG_DATA.partCount}}/${{RIG_DATA.partCount}} · ${{fps}} FPS`;
      }}

      // Voice lip-sync meter
      let vLevel = 0;
      if (analyser && (state.micActive || (audioEl && !audioEl.paused))) {{
        const buf = new Uint8Array(analyser.frequencyBinCount);
        analyser.getByteFrequencyData(buf);
        const avg = buf.reduce((a, b) => a + b, 0) / buf.length;
        vLevel = Math.min(1, avg / 75);
      }} else if (state.voiceDemoActive || state.ttsActive) {{
        vLevel = Math.max(0, Math.sin(t * 10.5) * 0.48 + Math.sin(t * 16.4) * 0.34 + 0.18);
      }}
      state.voiceMouthOverride = vLevel;
      document.getElementById('voiceMeter').style.width = Math.round(vLevel * 100) + '%';

      // Pose tracking
      if (state.mode === 'track') {{
        const nodBase = Math.sin(t * 1.35) * 3.2;
        const sideLook = 15 * Math.tanh(Math.sin(t * 0.48) * 2.0);
        let eYaw = 0, ePitch = 0, eRoll = 0, eGazeX = 0;
        if (state.expr === 'happy' || state.expr === 'starry') {{
          ePitch = Math.sin(t * 3.0) * 2.4;
        }} else if (state.expr === 'shy') {{
          eYaw = -8.0; ePitch = -2.8; eGazeX = -0.35;
        }} else if (state.expr === 'angry') {{
          ePitch = -2.2;
        }} else if (state.expr === 'tired') {{
          ePitch = Math.sin(t * 0.9) * 3.8 - 3.0;
        }}
        const goalYaw = Math.max(-15, Math.min(15, state.targetX * 15 + sideLook * 0.35 + eYaw));
        state.AngleX += (goalYaw - state.AngleX) * motionBlend(7.7, dt);
        state.AngleY += (Math.max(-10, Math.min(10, state.targetY * 9 + nodBase + ePitch)) - state.AngleY) * motionBlend(7.7, dt);
        state.AngleZ += ((state.targetX * 1.5 + eRoll) - state.AngleZ) * motionBlend(6.3, dt);
        state.BodyAngleZ += ((state.targetX * 5.5 + Math.sin(t * 1.5) * 2.2) - state.BodyAngleZ) * motionBlend(3.8, dt);
        state.GazeX += (Math.max(-1, Math.min(1, state.targetX * 0.85 + Math.sin(t * 0.48) * 0.25 + eGazeX)) - state.GazeX) * motionBlend(14, dt);
        state.GazeY += (-state.targetY - state.GazeY) * motionBlend(14, dt);
      }} else if (state.mode === 'idle') {{
        const sideGlance = Math.tanh(Math.sin(t * 0.55) * 2.2);
        state.AngleX += (15 * sideGlance - state.AngleX) * motionBlend(7, dt);
        state.AngleY += (Math.sin(t * 1.25 + 0.6) * (state.expr === 'tired' ? 2.8 : 5.5) + (state.expr === 'tired' ? -6.5 : 0) - state.AngleY) * motionBlend(7, dt);
        state.AngleZ += (Math.sin(t * 0.5) * 1.2 - state.AngleZ) * motionBlend(5, dt);
        state.BodyAngleZ += (Math.sin(t * 0.9 - 0.4) * 4.8 + Math.sin(t * 1.8) * 1.5 - state.BodyAngleZ) * motionBlend(3.8, dt);
        state.GazeX += (0.72 * sideGlance - state.GazeX) * motionBlend(14, dt);
        state.GazeY += (Math.sin(t * 1.1) * 0.25 - state.GazeY) * motionBlend(14, dt);
      }}

      // Smooth facial expression interpolation + lively micro-expression pulse
      const preset = EXPR_PRESETS[state.expr];
      if (preset && state.mode !== 'manual') {{
        const lerpK = motionBlend(9, dt);
        const microMouth = (state.expr === 'happy' || state.expr === 'starry') ? Math.sin(t * 2.6) * 0.04 : 0;
        const microSmile = (state.expr === 'happy' || state.expr === 'starry') ? Math.sin(t * 2.1) * 0.05 : 0;
        state.EyeSmile += ((preset.EyeSmile + microSmile) - state.EyeSmile) * lerpK;
        state.MouthOpen += ((preset.MouthOpen + microMouth) - state.MouthOpen) * lerpK;
        state.MouthForm += (preset.MouthForm - state.MouthForm) * lerpK;
        state.CheekPuff += (preset.CheekPuff - state.CheekPuff) * lerpK;
        state.StarryEyes += (preset.StarryEyes - state.StarryEyes) * lerpK;
        state.BlushAmt += ((state.expr === 'shy' ? 1.0 : 0.0) - state.BlushAmt) * lerpK;
        state.AngryAmt += ((state.expr === 'angry' ? 1.0 : 0.0) - state.AngryAmt) * lerpK;
        state.TiredAmt += ((state.expr === 'tired' ? 1.0 : 0.0) - state.TiredAmt) * lerpK;
      }}

      if (state.waveMode === 'right') state.ArmR = Math.sin(t * 5.2) * 16;
      else if (state.waveMode === 'both') {{ state.ArmR = Math.sin(t * 5.0) * 16; state.ArmL = Math.sin(t * 5.0 + Math.PI) * 16; }}

      if (state.mode !== 'manual') {{
        const baseOpen = EXPR_PRESETS[state.expr]?.EyeOpen ?? 1;
        const eyelidTarget = blinkController.update(dt, state.autoBlink && baseOpen > 0.2,
          baseOpen, state.expr === 'tired');
        state.EyeOpen += (eyelidTarget - state.EyeOpen) * motionBlend(48, dt);
      }}

      if (!isIdleTired && (now - lastInteractTime) > IDLE_TIRED_MS) {{
        isIdleTired = true;
        triggerExpression('tired');
        showToast(state.lang === 'zh' ? '很久没有被触碰，角色感到疲惫了…' : 'Idle for a while — feeling tired...');
      }}

      lastAnimT = t; lastAnimDt = dt;
      if (state.duoMode) {{
        withCharacterContext(state.duoCharL, () => deformAllParts(t, dt));
        withCharacterContext(state.duoCharR, () => deformAllParts(t + 0.45, dt));
      }} else deformAllParts(t, dt);
      renderFrame();

      if (typeof stepChibi === 'function') stepChibi(t, dt);
      requestAnimationFrame(tick);
    }}

    // --- 8. Topbar & Menu Event Bindings ---
    let lastInteractTime = performance.now();
    let isIdleTired = false;
    const IDLE_TIRED_MS = 300000;

    function triggerExpression(expr) {{
      const btn = document.querySelector(`[data-expr="${{expr}}"]`);
      if (btn) {{
        document.querySelectorAll('[data-expr]').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
      }}
      state.expr = expr;
      if (EXPR_PRESETS[expr] && state.mode === 'manual') Object.assign(state, EXPR_PRESETS[expr]);
    }}

    function clientToModel(clientX, clientY) {{
      const rect = canvas.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      const cx = (clientX - rect.left) * dpr;
      const cy = (clientY - rect.top) * dpr;
      const resX = canvas.width || 1, resY = canvas.height || 1;
      const aspectCanvas = resX / resY;
      const aspectModel = RIG_DATA.canvasWidth / RIG_DATA.canvasHeight;
      let scale = (aspectCanvas > aspectModel)
        ? (resY * 0.94 / RIG_DATA.canvasHeight)
        : (resX * 0.94 / RIG_DATA.canvasWidth);
      const scaleMul = state.duoMode ? 0.86 : 1.0;
      const panOffsetX = state.duoMode ? -155 : 0;
      scale *= state.zoom * scaleMul;
      const panX = (state.panX + panOffsetX) * dpr;
      const panY = state.panY * dpr;
      const mx = (cx - resX * 0.5 - panX) / scale + RIG_DATA.canvasWidth * 0.5;
      const my = (cy - resY * 0.5 - panY) / scale + RIG_DATA.canvasHeight * 0.5;
      return [mx, my];
    }}

    function inPartBox(pid, mx, my, padX = 12, padY = 10) {{
      const p = partMap[pid];
      if (!p || !p.bounds) return false;
      const b = p.bounds;
      return mx >= b.x - padX && mx <= b.x + b.w + padX && my >= b.y - padY && my <= b.y + b.h + padY;
    }}

    function detectTouchZone(mx, my) {{
      if (
        inPartBox('face_base', mx, my, 32, 32) ||
        inPartBox('hair_bangs', mx, my, 24, 24) ||
        inPartBox('crown', mx, my, 16, 16) ||
        inPartBox('cat_ear_R', mx, my, 14, 14) ||
        inPartBox('cat_ear_L', mx, my, 14, 14) ||
        inPartBox('horn_R', mx, my, 14, 14) ||
        inPartBox('horn_L', mx, my, 14, 14) ||
        inPartBox('hair_clip_R', mx, my, 14, 14) ||
        inPartBox('hair_clip_L', mx, my, 14, 14) ||
        inPartBox('hair_rose_bow_L', mx, my, 14, 14) ||
        inPartBox('hair_bow_R', mx, my, 14, 14) ||
        inPartBox('hair_bow_L', mx, my, 14, 14)
      ) return 'head';
      if (inPartBox('skirt_front', mx, my, 16, 12) || inPartBox('skirt_back', mx, my, 16, 12)) return 'skirt';
      if (
        inPartBox('bodice', mx, my, 20, 12) ||
        inPartBox('arm_R', mx, my, 12, 10) ||
        inPartBox('arm_L', mx, my, 12, 10) ||
        inPartBox('neck_tie', mx, my, 14, 8) ||
        inPartBox('neck_choker_pendant', mx, my, 14, 8) ||
        inPartBox('neck_bow_bell', mx, my, 14, 8) ||
        inPartBox('neck_choker', mx, my, 14, 8) ||
        (my > (RIG_DATA.anchors?.neckPivot?.[1] || 280) && inPartBox('body_inner', mx, my, 8, 0))
      ) return 'body';
      return null;
    }}

    const handCursor = document.getElementById('handCursor');
    function hideHandCursor() {{
      if (handCursor) handCursor.classList.remove('visible', 'is-active', 'is-skirt', 'is-grabbing');
    }}
    function updateHandCursorPos(clientX, clientY) {{
      if (!handCursor) return;
      handCursor.style.left = clientX + 'px';
      handCursor.style.top = clientY + 'px';
    }}
    function clientToModelCustom(clientX, clientY, panOffsetX, scaleMul) {{
      const rect = canvas.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      const cx = (clientX - rect.left) * dpr;
      const cy = (clientY - rect.top) * dpr;
      const resX = canvas.width || 1, resY = canvas.height || 1;
      const aspectCanvas = resX / resY;
      const aspectModel = RIG_DATA.canvasWidth / RIG_DATA.canvasHeight;
      let scale = (aspectCanvas > aspectModel)
        ? (resY * 0.94 / RIG_DATA.canvasHeight)
        : (resX * 0.94 / RIG_DATA.canvasWidth);
      scale *= state.zoom * scaleMul;
      const panX = (state.panX + panOffsetX) * dpr;
      const panY = state.panY * dpr;
      const mx = (cx - resX * 0.5 - panX) / scale + RIG_DATA.canvasWidth * 0.5;
      const my = (cy - resY * 0.5 - panY) / scale + RIG_DATA.canvasHeight * 0.5;
      return [mx, my];
    }}
    function isNearCurrentCharacter(mx, my) {{
      const nearIds = ['face_base', 'hair_back', 'hair_side_L', 'hair_side_R', 'bodice', 'skirt_front', 'body_inner'];
      for (const pid of nearIds) {{
        if (inPartBox(pid, mx, my, 85, 75)) return true;
      }}
      return false;
    }}
    function detectHoverCharacter(clientX, clientY) {{
      if (state.duoMode) {{
        const offset = Math.min(185, canvas.clientWidth * 0.21);
        let res = {{ near: false, zone: null, side: null, mx: 0, my: 0 }};
        withCharacterContext(state.duoCharL, () => {{
          const [mx, my] = clientToModelCustom(clientX, clientY, -offset, 0.86);
          const z = detectTouchZone(mx, my);
          if (z || isNearCurrentCharacter(mx, my)) res = {{ near: true, zone: z, side: 'L', mx, my }};
        }});
        if (!res.near) {{
          withCharacterContext(state.duoCharR, () => {{
            const [mx, my] = clientToModelCustom(clientX, clientY, offset, 0.86);
            const z = detectTouchZone(mx, my);
            if (z || isNearCurrentCharacter(mx, my)) res = {{ near: true, zone: z, side: 'R', mx, my }};
          }});
        }}
        return res;
      }}
      const [mx, my] = clientToModel(clientX, clientY);
      const z = detectTouchZone(mx, my);
      return {{ near: Boolean(z) || isNearCurrentCharacter(mx, my), zone: z, side: null, mx, my }};
    }}

    let dragging = false, lastPx = 0, lastPy = 0;
    let skirtPulling = false, skirtDragDist = 0, skirtAngryTriggered = false;

    canvas.addEventListener('pointermove', e => {{
      const rect = canvas.getBoundingClientRect();
      state.targetX = Math.max(-1, Math.min(1, ((e.clientX - rect.left) / rect.width - 0.5) * 2));
      state.targetY = Math.max(-1, Math.min(1, (0.35 - (e.clientY - rect.top) / rect.height) * 2));
      updateHandCursorPos(e.clientX, e.clientY);
      if (skirtPulling) {{
        const dx = e.clientX - lastPx;
        const dy = e.clientY - lastPy;
        skirtDragDist += Math.hypot(dx, dy);
        physics.skirt.impulse(dx * 54);
        skirtPull.active = true;
        skirtPull.targetX = Math.max(-52, Math.min(52, skirtPull.targetX + dx * 0.85));
        skirtPull.targetY = Math.max(-32, Math.min(38, skirtPull.targetY + dy * 0.72));
        lastInteractTime = performance.now();
        if (skirtDragDist > 5 && !skirtAngryTriggered) {{
          skirtAngryTriggered = true;
          triggerExpression('angry');
          showToast(state.lang === 'zh' ? '拉扯裙摆，角色生气了！💢' : 'Pulled skirt — angry! 💢');
        }}
        lastPx = e.clientX; lastPy = e.clientY;
        canvas.style.cursor = 'none';
        handCursor.classList.add('visible', 'is-active', 'is-skirt', 'is-grabbing');
        return;
      }}
      if (dragging) {{
        state.panX += e.clientX - lastPx; state.panY += e.clientY - lastPy;
        lastPx = e.clientX; lastPy = e.clientY;
        hideHandCursor();
        canvas.style.cursor = 'grabbing';
      }} else {{
        const hover = detectHoverCharacter(e.clientX, e.clientY);
        if (hover.near) {{
          canvas.style.cursor = 'none';
          handCursor.classList.remove('is-grabbing');
          handCursor.classList.add('visible');
          handCursor.classList.toggle('is-skirt', hover.zone === 'skirt');
        }} else {{
          hideHandCursor();
          canvas.style.cursor = 'default';
        }}
      }}
    }});

    canvas.addEventListener('pointerleave', () => {{
      hideHandCursor();
      canvas.style.cursor = 'default';
    }});

    document.addEventListener('pointermove', e => {{
      if (e.target !== canvas) hideHandCursor();
    }});

    canvas.addEventListener('pointerdown', e => {{
      lastPx = e.clientX; lastPy = e.clientY;
      updateHandCursorPos(e.clientX, e.clientY);
      const hover = detectHoverCharacter(e.clientX, e.clientY);
      const zone = hover.zone;
      if (zone) {{
        const wasTired = isIdleTired;
        isIdleTired = false;
        lastInteractTime = performance.now();
        if (wasTired) {{
          if (window.spawnBurstParticles) window.spawnBurstParticles(e.clientX, e.clientY, 'star');
          if (window.playSfx) window.playSfx('sparkle');
          if (window.showCharSpeech) window.showCharSpeech('starry');
          if (window.addAffinity) window.addAffinity(3, e.clientX, e.clientY, '+3 ⭐');
          triggerExpression('starry');
          physics.hornEar.impulse(180);
          physics.hairFront.impulse(-140);
          physics.skirt.impulse(110);
          showToast(state.lang === 'zh' ? '突然被触碰！角色惊喜了一跳 ✨' : 'Sudden touch! Surprised ✨');
          if (zone === 'skirt') {{
            const sb = partMap['skirt_front']?.bounds || partMap['skirt_back']?.bounds;
            if (sb) {{
              skirtPull.grabU = Math.max(0.05, Math.min(0.95, (hover.mx - sb.x) / Math.max(1, sb.w)));
              skirtPull.grabV = Math.max(0.15, Math.min(0.98, (hover.my - sb.y) / Math.max(1, sb.h)));
            }}
            skirtPull.active = true; skirtPull.targetX = 0; skirtPull.targetY = 6;
            skirtPulling = true; skirtDragDist = 0; skirtAngryTriggered = true;
            handCursor.classList.add('visible', 'is-active', 'is-skirt', 'is-grabbing');
          }}
          return;
        }}
        if (zone === 'head') {{
          if (window.spawnBurstParticles) window.spawnBurstParticles(e.clientX, e.clientY, 'heart');
          if (window.playSfx) window.playSfx('happy');
          if (window.showCharSpeech) window.showCharSpeech('head');
          if (window.addAffinity) window.addAffinity(2, e.clientX, e.clientY, '+2 💖');
          triggerExpression('happy');
          physics.hornEar.impulse(95);
          physics.ahoge.impulse(110);
          showToast(state.lang === 'zh' ? '摸了摸头，角色很开心 ♪' : 'Headpat! Happy ♪');
        }} else if (zone === 'body') {{
          if (window.spawnBurstParticles) window.spawnBurstParticles(e.clientX, e.clientY, 'heart');
          if (window.playSfx) window.playSfx('shy');
          if (window.showCharSpeech) window.showCharSpeech('body');
          if (window.addAffinity) window.addAffinity(1, e.clientX, e.clientY, '+1 😳');
          triggerExpression('shy');
          physics.hairSideL.impulse(65);
          physics.hairSideR.impulse(-65);
          showToast(state.lang === 'zh' ? '触碰身体，角色害羞了…' : 'Touched body — shy!');
        }} else if (zone === 'skirt') {{
          const sb = partMap['skirt_front']?.bounds || partMap['skirt_back']?.bounds;
          if (sb) {{
            skirtPull.grabU = Math.max(0.05, Math.min(0.95, (hover.mx - sb.x) / Math.max(1, sb.w)));
            skirtPull.grabV = Math.max(0.15, Math.min(0.98, (hover.my - sb.y) / Math.max(1, sb.h)));
          }}
          skirtPull.active = true;
          skirtPull.targetX = 0;
          skirtPull.targetY = 6;
          skirtPulling = true;
          skirtDragDist = 0;
          skirtAngryTriggered = false;
          canvas.style.cursor = 'none';
          handCursor.classList.add('visible', 'is-active', 'is-skirt', 'is-grabbing');
        }}
      }} else {{
        hideHandCursor();
        dragging = true;
      }}
    }});

    window.addEventListener('pointerup', e => {{
      dragging = false;
      if (skirtPulling) {{
        physics.skirt.impulse(-skirtPull.pullX * 1.8);
      }}
      skirtPulling = false;
      skirtPull.active = false;
      skirtPull.targetX = 0;
      skirtPull.targetY = 0;
      if (handCursor) handCursor.classList.remove('is-active', 'is-grabbing');
      if (e.target === canvas) {{
        const hover = detectHoverCharacter(e.clientX, e.clientY);
        if (hover.near) {{
          canvas.style.cursor = 'none';
          handCursor.classList.remove('is-grabbing');
          handCursor.classList.add('visible');
          handCursor.classList.toggle('is-skirt', hover.zone === 'skirt');
        }} else {{
          hideHandCursor();
          canvas.style.cursor = 'default';
        }}
      }} else {{
        hideHandCursor();
        canvas.style.cursor = 'default';
      }}
    }});
    canvas.addEventListener('wheel', e => {{
      e.preventDefault();
      state.zoom = Math.max(0.6, Math.min(2.8, state.zoom * (e.deltaY < 0 ? 1.08 : 0.92)));
    }}, {{ passive: false }});

    // Topbar buttons
    document.getElementById('btnCharSelect').addEventListener('click', () => {{
      const modal = document.getElementById('charModal');
      modal.classList.toggle('open');
    }});
    document.getElementById('btnCloseModal').addEventListener('click', () => document.getElementById('charModal').classList.remove('open'));
    document.getElementById('charModal').addEventListener('click', e => {{
      if (e.target.id === 'charModal') document.getElementById('charModal').classList.remove('open');
    }});

    document.getElementById('btnSnapshot').addEventListener('click', () => {{
      renderFrame();
      const a = document.createElement('a');
      a.download = `${{currentCharId}}_snapshot.png`;
      a.href = canvas.toDataURL('image/png');
      a.click();
      showToast(state.lang === 'zh' ? '已保存角色高清快照 PNG' : 'Saved PNG snapshot');
    }});

    const STAGE_THEMES = {{
      default: {{
        bg: '#121016', panel: 'rgba(24, 20, 30, 0.94)', topbar: 'rgba(18, 15, 24, 0.96)',
        border: 'rgba(224, 144, 158, 0.24)', pink: '#e0909e', pinkBright: '#f5b8c4',
        crimson: '#d43d59', text: '#f4eef1', muted: '#a698a2',
        ground: '', rim: '', scenic: false
      }},
      bedroom: {{
        bg: '#261520', panel: 'rgba(46, 24, 38, 0.90)', topbar: 'rgba(36, 18, 30, 0.94)',
        border: 'rgba(255, 178, 206, 0.34)', pink: '#ff9ec0', pinkBright: '#ffd2e2',
        crimson: '#e85582', text: '#fff5f8', muted: '#d8b0c2',
        ground: 'linear-gradient(180deg, transparent 0%, rgba(44,18,32,0.45) 55%, rgba(28,10,20,0.72) 100%)',
        rim: 'radial-gradient(circle at 50% 44%, rgba(255,180,210,0.14) 0%, rgba(255,140,185,0.05) 45%, rgba(30,12,24,0.34) 100%)',
        scenic: true
      }},
      wilderness: {{
        bg: '#0f1d16', panel: 'rgba(18, 34, 25, 0.90)', topbar: 'rgba(13, 26, 19, 0.94)',
        border: 'rgba(126, 232, 168, 0.28)', pink: '#7ee8a8', pinkBright: '#bef7d4',
        crimson: '#2ea86f', text: '#eefaf3', muted: '#9ec0ad',
        ground: 'linear-gradient(180deg, transparent 0%, rgba(18,34,20,0.48) 55%, rgba(10,20,12,0.76) 100%)',
        rim: 'radial-gradient(circle at 50% 42%, rgba(255,236,170,0.14) 0%, rgba(120,220,150,0.06) 46%, rgba(10,24,16,0.34) 100%)',
        scenic: true
      }},
      scifi_otaku: {{
        bg: '#090d1c', panel: 'rgba(12, 18, 38, 0.90)', topbar: 'rgba(8, 12, 28, 0.95)',
        border: 'rgba(56, 220, 255, 0.34)', pink: '#38dcff', pinkBright: '#ff7ac6',
        crimson: '#ec4899', text: '#eef6ff', muted: '#92add4',
        ground: 'linear-gradient(180deg, transparent 0%, rgba(10,16,38,0.45) 55%, rgba(5,8,22,0.78) 100%)',
        rim: 'radial-gradient(circle at 50% 44%, rgba(56,220,255,0.16) 0%, rgba(255,102,196,0.09) 46%, rgba(6,10,24,0.34) 100%)',
        scenic: true
      }},
      city: {{
        bg: '#0b1021', panel: 'rgba(14, 20, 42, 0.90)', topbar: 'rgba(10, 14, 32, 0.94)',
        border: 'rgba(103, 232, 249, 0.30)', pink: '#67e8f9', pinkBright: '#bae6fd',
        crimson: '#ec4899', text: '#eef6ff', muted: '#94a8c8',
        ground: 'linear-gradient(180deg, transparent 0%, rgba(12,18,40,0.52) 55%, rgba(6,10,26,0.82) 100%)',
        rim: 'radial-gradient(circle at 50% 44%, rgba(103,232,249,0.16) 0%, rgba(236,72,153,0.08) 46%, rgba(8,12,28,0.38) 100%)',
        scenic: true
      }},
      underwater: {{
        bg: '#061826', panel: 'rgba(9, 28, 44, 0.90)', topbar: 'rgba(6, 20, 34, 0.94)',
        border: 'rgba(56, 189, 248, 0.32)', pink: '#38bdf8', pinkBright: '#bae6fd',
        crimson: '#0284c7', text: '#ecfeff', muted: '#8ab8cf',
        ground: 'linear-gradient(180deg, transparent 0%, rgba(6,28,46,0.48) 55%, rgba(3,16,30,0.78) 100%)',
        rim: 'radial-gradient(circle at 50% 40%, rgba(56,220,255,0.16) 0%, rgba(14,165,233,0.08) 48%, rgba(4,18,34,0.40) 100%)',
        scenic: true
      }},
      wasteland: {{
        bg: '#1c1410', panel: 'rgba(34, 23, 18, 0.90)', topbar: 'rgba(26, 17, 13, 0.94)',
        border: 'rgba(251, 191, 36, 0.28)', pink: '#fbbf24', pinkBright: '#fde68a',
        crimson: '#d97706', text: '#fef7ec', muted: '#c2a68d',
        ground: 'linear-gradient(180deg, transparent 0%, rgba(36,22,14,0.48) 55%, rgba(20,12,8,0.78) 100%)',
        rim: 'radial-gradient(circle at 50% 42%, rgba(251,191,36,0.15) 0%, rgba(217,119,6,0.06) 46%, rgba(22,14,10,0.36) 100%)',
        scenic: true
      }},
      chroma: {{
        bg: '#0f1412', panel: 'rgba(20, 26, 23, 0.94)', topbar: 'rgba(15, 20, 18, 0.96)',
        border: 'rgba(74, 222, 128, 0.28)', pink: '#4ade80', pinkBright: '#bbf7d0',
        crimson: '#16a34a', text: '#f0fdf4', muted: '#9bb5a5',
        ground: '', rim: '', scenic: false
      }}
    }};

    function applyStage(id, customUrl = null) {{
      state.stageId = id;
      if (customUrl) state.customBgUrl = customUrl;
      const wrap = document.getElementById('stageWrap');
      const groundEl = document.getElementById('stageGroundOverlay');
      const shadowEl = document.getElementById('stageContactShadow');
      const rimEl = document.getElementById('stageAmbientRim');
      wrap.classList.remove('stage-sakura', 'stage-studio', 'stage-chroma');
      wrap.style.backgroundImage = '';
      wrap.style.backgroundSize = 'cover';
      wrap.style.backgroundPosition = 'center bottom';
      if (id === 'custom' && state.customBgUrl) {{
        wrap.style.backgroundImage = `url("${{state.customBgUrl}}")`;
      }} else if (id === 'chroma') {{
        wrap.classList.add('stage-chroma');
      }} else if (STAGE_BGS[id]) {{
        wrap.style.backgroundImage = `url("${{STAGE_BGS[id].dataUri}}")`;
      }}

      const th = STAGE_THEMES[id] || (id === 'custom' ? {{
        ...STAGE_THEMES.default,
        ground: 'linear-gradient(180deg, transparent 0%, rgba(16,14,22,0.45) 55%, rgba(10,8,14,0.75) 100%)',
        rim: 'radial-gradient(circle at 50% 44%, rgba(255,255,255,0.08) 0%, rgba(12,10,18,0.30) 100%)',
        scenic: true
      }} : STAGE_THEMES.default);

      const rootStyle = document.documentElement.style;
      rootStyle.setProperty('--bg', th.bg);
      rootStyle.setProperty('--panel', th.panel);
      rootStyle.setProperty('--topbar', th.topbar);
      rootStyle.setProperty('--border', th.border);
      rootStyle.setProperty('--pink', th.pink);
      rootStyle.setProperty('--pink-bright', th.pinkBright);
      rootStyle.setProperty('--crimson', th.crimson);
      rootStyle.setProperty('--text', th.text);
      rootStyle.setProperty('--muted', th.muted);

      if (groundEl) {{
        groundEl.style.background = th.ground || '';
        groundEl.classList.toggle('active', !!th.scenic);
      }}
      if (shadowEl) {{
        shadowEl.classList.toggle('active', !!th.scenic);
      }}
      if (rimEl) {{
        rimEl.style.background = th.rim || '';
        rimEl.classList.toggle('active', !!th.scenic);
      }}
      if (th.scenic) {{
        state.panY = 22;
      }} else if (state.panY === 22) {{
        state.panY = 0;
      }}
      document.querySelectorAll('[data-stage]').forEach(b => b.classList.toggle('active', b.getAttribute('data-stage') === id));
    }}
    applyStage(state.stageId);

    document.getElementById('btnStage').addEventListener('click', () => document.getElementById('stageModal').classList.add('open'));
    document.getElementById('btnCloseStageModal').addEventListener('click', () => document.getElementById('stageModal').classList.remove('open'));
    document.getElementById('stageModal').addEventListener('click', e => {{
      if (e.target.id === 'stageModal') document.getElementById('stageModal').classList.remove('open');
    }});
    document.querySelectorAll('[data-stage]').forEach(btn => {{
      btn.addEventListener('click', () => {{
        applyStage(btn.getAttribute('data-stage'));
        document.getElementById('stageModal').classList.remove('open');
      }});
    }});
    document.getElementById('bgFileInput').addEventListener('change', e => {{
      const file = e.target.files?.[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = ev => {{
        applyStage('custom', ev.target.result);
        document.getElementById('stageModal').classList.remove('open');
        showToast(state.lang === 'zh' ? '已应用自定义背景图' : 'Custom background applied');
      }};
      reader.readAsDataURL(file);
    }});

    // Duo Mode & Dual-Character Selection
    function syncDuoModalUI() {{
      document.querySelectorAll('[data-duo-l]').forEach(b => b.classList.toggle('active', b.getAttribute('data-duo-l') === state.duoCharL));
      document.querySelectorAll('[data-duo-r]').forEach(b => b.classList.toggle('active', b.getAttribute('data-duo-r') === state.duoCharR));
      document.getElementById('btnDuo').classList.toggle('active', state.duoMode);
    }}
    syncDuoModalUI();
    document.getElementById('btnDuo').addEventListener('click', () => {{
      syncDuoModalUI();
      document.getElementById('duoModal').classList.add('open');
    }});
    document.getElementById('btnCloseDuoModal').addEventListener('click', () => document.getElementById('duoModal').classList.remove('open'));
    document.getElementById('duoModal').addEventListener('click', e => {{
      if (e.target.id === 'duoModal') document.getElementById('duoModal').classList.remove('open');
    }});
    document.querySelectorAll('[data-duo-l]').forEach(b => b.addEventListener('click', () => {{
      const cid = b.getAttribute('data-duo-l');
      if (cid === state.duoCharR) {{
        const alts = ['silver_crown', 'pink_demon', 'blue_rose', 'cyber_diva', 'neon_candy'].filter(x => x !== cid);
        state.duoCharR = alts[0];
      }}
      state.duoCharL = cid;
      syncDuoModalUI();
    }}));
    document.querySelectorAll('[data-duo-r]').forEach(b => b.addEventListener('click', () => {{
      const cid = b.getAttribute('data-duo-r');
      if (cid === state.duoCharL) {{
        const alts = ['silver_crown', 'pink_demon', 'blue_rose', 'cyber_diva', 'neon_candy'].filter(x => x !== cid);
        state.duoCharL = alts[0];
      }}
      state.duoCharR = cid;
      syncDuoModalUI();
    }}));
    document.getElementById('btnDuoConfirm').addEventListener('click', () => {{
      const avail = Object.keys(CHAR_RIGS);
      if (avail.length > 0) {{
        if (!CHAR_RIGS[state.duoCharL]) state.duoCharL = avail[0];
        if (!CHAR_RIGS[state.duoCharR]) state.duoCharR = avail[avail.length > 1 ? 1 : 0];
      }}
      state.duoMode = true;
      syncDuoModalUI();
      document.getElementById('duoModal').classList.remove('open');
      const names = {{ silver_crown: 'Silver Crown', pink_demon: 'Pink Demon', blue_rose: 'Blue Rose Cafe', cyber_diva: 'Cyber Diva', neon_candy: 'Neon Candy' }};
      showToast(`已开启双人同台: ${{names[state.duoCharL]}} + ${{names[state.duoCharR]}}`);
    }});
    document.getElementById('btnDuoOff').addEventListener('click', () => {{
      state.duoMode = false;
      syncDuoModalUI();
      document.getElementById('duoModal').classList.remove('open');
      showToast('已退出双人模式');
    }});
    document.querySelectorAll('[data-char]').forEach(btn => {{
      const cid0 = btn.getAttribute('data-char');
      if (!CHAR_RIGS[cid0]) {{
        btn.style.opacity = '0.45';
        btn.title = '完整版可用（当前 Canvas 轻量版仅含 Pink Demon）';
      }}
      btn.addEventListener('click', () => {{
        const cid = btn.getAttribute('data-char');
        if (!switchCharacter(cid)) return;
        document.getElementById('charModal').classList.remove('open');
        const names = {{ silver_crown: 'Silver Crown', pink_demon: 'Pink Demon', blue_rose: 'Blue Rose Cafe', cyber_diva: 'Cyber Diva', neon_candy: 'Neon Candy' }};
        showToast('已切换角色: ' + (names[cid] || cid));
      }});
    }});

    // Text-to-Speech (TTS)
    let ttsTimeout = null;
    document.getElementById('btnTtsSpeak').addEventListener('click', () => {{
      const text = (document.getElementById('ttsInput').value || '').trim() || (state.lang === 'zh' ? '欢迎来到暗夜酒吧，今晚想喝点什么呢？' : 'Welcome to the Night Bar! What can I get you?');
      if ('speechSynthesis' in window) {{
        try {{
          window.speechSynthesis.cancel();
          const utt = new SpeechSynthesisUtterance(text);
          utt.lang = state.lang === 'zh' ? 'zh-CN' : 'en-US';
          utt.pitch = 1.15;
          utt.rate = 1.0;
          state.ttsActive = true;
          document.getElementById('voiceBadge').textContent = 'TTS';
          document.getElementById('voiceStatus').textContent = 'Speaking: ' + text.slice(0, 18);
          utt.onend = () => {{ state.ttsActive = false; clearTimeout(ttsTimeout); document.getElementById('voiceBadge').textContent = 'Ready'; }};
          utt.onerror = () => {{ state.ttsActive = false; clearTimeout(ttsTimeout); }};
          window.speechSynthesis.speak(utt);
          clearTimeout(ttsTimeout);
          ttsTimeout = setTimeout(() => {{ state.ttsActive = false; document.getElementById('voiceBadge').textContent = 'Ready'; }}, Math.max(1800, text.length * 240));
        }} catch (e) {{
          state.ttsActive = true;
          setTimeout(() => {{ state.ttsActive = false; }}, 2200);
        }}
      }} else {{
        state.ttsActive = true;
        document.getElementById('voiceBadge').textContent = 'TTS Sim';
        setTimeout(() => {{ state.ttsActive = false; document.getElementById('voiceBadge').textContent = 'Ready'; }}, 2200);
      }}
    }});

    document.getElementById('btnLang').addEventListener('click', () => {{
      applyLang(state.lang === 'zh' ? 'en' : 'zh');
    }});

    document.getElementById('btnToggleMenu').addEventListener('click', () => {{
      const ws = document.getElementById('workspace');
      const hidden = ws.classList.toggle('menu-hidden');
      document.getElementById('iconEyeOpen').style.display = hidden ? 'none' : 'block';
      document.getElementById('iconEyeClosed').style.display = hidden ? 'block' : 'none';
      document.getElementById('btnToggleMenu').title = hidden ? '显示菜单' : '隐藏菜单';
    }});

    const THEMES = ['', 'theme-sakura', 'theme-midnight'];
    document.getElementById('btnTheme').addEventListener('click', () => {{
      THEMES.forEach(t => t && document.body.classList.remove(t));
      state.themeIdx = (state.themeIdx + 1) % THEMES.length;
      if (THEMES[state.themeIdx]) document.body.classList.add(THEMES[state.themeIdx]);
    }});

    // Mode pills
    ['modeTrack', 'modeIdle', 'modeManual'].forEach(id => {{
      document.getElementById(id).addEventListener('click', () => {{
        document.querySelectorAll('.pill').forEach(b => b.classList.remove('active'));
        document.getElementById(id).classList.add('active');
        state.mode = id === 'modeTrack' ? 'track' : id === 'modeIdle' ? 'idle' : 'manual';
      }});
    }});

    // 5 Expression Buttons
    document.querySelectorAll('[data-expr]').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('[data-expr]').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        lastInteractTime = performance.now();
        isIdleTired = (btn.getAttribute('data-expr') === 'tired');
        state.expr = btn.getAttribute('data-expr');
        Object.assign(state, EXPR_PRESETS[state.expr]);
      }});
    }});

    // Arm waving
    document.getElementById('btnWaveR').addEventListener('click', () => {{
      state.waveMode = state.waveMode === 'right' ? 'none' : 'right';
      document.getElementById('btnWaveR').classList.toggle('active', state.waveMode === 'right');
      document.getElementById('btnWaveBoth').classList.remove('active');
    }});
    document.getElementById('btnWaveBoth').addEventListener('click', () => {{
      state.waveMode = state.waveMode === 'both' ? 'none' : 'both';
      document.getElementById('btnWaveBoth').classList.toggle('active', state.waveMode === 'both');
      document.getElementById('btnWaveR').classList.remove('active');
    }});

    // Outfit modification
    document.querySelectorAll('[data-outfit]').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('[data-outfit]').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        state.outfit = btn.getAttribute('data-outfit');
      }});
    }});
    document.getElementById('chkSkirtFront').addEventListener('change', e => state.showSkirtFront = e.target.checked);
    document.getElementById('chkNeckBow').addEventListener('change', e => state.showNeckBow = e.target.checked);
    document.getElementById('chkBackBow').addEventListener('change', e => state.showBackBow = e.target.checked);
    document.getElementById('chkHorns').addEventListener('change', e => state.showHorns = e.target.checked);

    // Backend-only API bindings
    function bindBackendSlider(id, key) {{
      document.getElementById(id).addEventListener('input', e => state[key] = parseFloat(e.target.value));
    }}
    bindBackendSlider('slAngleX', 'AngleX'); bindBackendSlider('slAngleY', 'AngleY');
    bindBackendSlider('slAngleZ', 'AngleZ'); bindBackendSlider('slBodyZ', 'BodyAngleZ');
    bindBackendSlider('slEyeOpen', 'EyeOpen'); bindBackendSlider('slEyeSmile', 'EyeSmile');
    bindBackendSlider('slMouthOpen', 'MouthOpen'); bindBackendSlider('slMouthForm', 'MouthForm');
    bindBackendSlider('slCheek', 'CheekPuff'); bindBackendSlider('slPhys', 'PhysStrength');
    document.getElementById('slPhys').addEventListener('input', e => {{
      document.getElementById('valPhys').textContent = Number(e.target.value).toFixed(2);
    }});
    bindBackendSlider('slArmR', 'ArmR'); bindBackendSlider('slArmL', 'ArmL');
    document.getElementById('chkTransBrows').addEventListener('change', e => state.transBrows = e.target.checked);
    document.getElementById('chkTransLashes').addEventListener('change', e => state.transLashes = e.target.checked);
    document.getElementById('chkBangShadow').addEventListener('change', e => state.bangShadow = e.target.checked);
    document.getElementById('chkStarry').addEventListener('change', e => state.StarryEyes = e.target.checked ? 1 : 0);
    document.getElementById('chkAutoBlink').addEventListener('change', e => state.autoBlink = e.target.checked);
    document.getElementById('chkWireframe').addEventListener('change', e => state.wireframe = e.target.checked);
    document.getElementById('btnReset').addEventListener('click', () => {{
      state.zoom = 1; state.panX = 0; state.panY = 0;
      document.querySelector('[data-expr="happy"]').click();
    }});

    applyLang('zh');

    // --- 9. 后台小人 (MTAG Talking Chibi Engine & Dialogue) ---
    const chibiState = {{
      charId: currentCharId === 'silver_crown' ? 'silver' : 'pink',
      modelMode: 'api', // 'api' | 'local'
      docked: false,
      talking: false,
      demoTalk: false,
      talkEnvelope: 0,
      mouthOpen: false,
      blinkEnabled: false,
      blinkActive: false,
      blinkTimer: 3.0,
      talkHoldTimer: 0,
      imgs: {{}},
    }};

    for (const [cid, data] of Object.entries(CHIBI_SPRITES)) {{
      chibiState.imgs[cid] = {{}};
      for (const k of ['A', 'B', 'C', 'D']) {{
        if (!data[k]) continue;
        const img = new Image();
        img.src = data[k];
        chibiState.imgs[cid][k] = img;
      }}
    }}

    function renderChibiCanvas(ctx, w, h, t) {{
      ctx.clearRect(0, 0, w, h);
      const set = chibiState.imgs[chibiState.charId];
      if (!set) return;
      let key = 'A';
      if (chibiState.blinkActive) {{
        key = (chibiState.mouthOpen && set.D && set.D.complete) ? 'D' : 'C';
      }} else if (chibiState.mouthOpen) {{
        key = 'B';
      }}
      const img = set[key] || set.A;
      if (!img || !img.complete) return;

      const isTalking = chibiState.talking || state.voiceMouthOverride > parseFloat(document.getElementById('mtagThresh').value || 0.025);
      let sx = 1, sy = 1, rot = 0;

      if (isTalking) {{
        if (document.getElementById('mtagBounce').checked) {{
          const amp = parseFloat(document.getElementById('mtagBounceAmp').value) || 0.03;
          const freq = parseFloat(document.getElementById('mtagBounceFreq').value) || 3;
          const wave = Math.sin(t * Math.PI * 2 * freq);
          sy = 1 + wave * amp;
          sx = 1 - wave * amp * 0.5;
        }}
        if (document.getElementById('mtagRotate').checked) {{
          const rAmp = parseFloat(document.getElementById('mtagRotateAmp').value) || 1;
          rot = Math.sin(t * 7.5) * rAmp * 0.04;
        }}
        if (document.getElementById('mtagZoom').checked) {{
          const zMax = parseFloat(document.getElementById('mtagZoomScale').value) || 1.05;
          const zFreq = parseFloat(document.getElementById('mtagZoomFreq').value) || 3;
          const z = 1 + ((Math.sin(t * Math.PI * 2 * zFreq) + 1) * 0.5) * (zMax - 1);
          sx *= z; sy *= z;
        }}
      }}

      ctx.save();
      const pivBottom = document.getElementById('mtagRotatePivot').value === 'bottom';
      ctx.translate(w * 0.5, pivBottom ? h * 0.94 : h * 0.5);
      ctx.rotate(rot);
      ctx.scale(sx, sy);
      const asp = (img.naturalWidth && img.naturalHeight) ? (img.naturalWidth / img.naturalHeight) : 1;
      const drawH = h * 0.88;
      const drawW = drawH * asp;
      ctx.drawImage(img, -drawW * 0.5, pivBottom ? -drawH * 0.94 : -drawH * 0.5, drawW, drawH);
      ctx.restore();
    }}

    function stepChibi(t, dt) {{
      const thresh = parseFloat(document.getElementById('mtagThresh').value) || 0.025;
      const altFreq = parseFloat(document.getElementById('mtagAltFreq').value) || 4.5;
      const bMin = parseFloat(document.getElementById('mtagBlinkMin').value) || 2;
      const bMax = parseFloat(document.getElementById('mtagBlinkMax').value) || 5;

      // When 眨眼 is enabled: occasionally insert C (闭嘴闭眼) or D (张嘴闭眼) on top of A/B talking
      if (chibiState.blinkEnabled) {{
        chibiState.blinkTimer -= dt;
        if (chibiState.blinkTimer <= 0) {{
          chibiState.blinkHold = (chibiState.blinkHold || 0.18) - dt;
          chibiState.blinkActive = true;
          if (chibiState.blinkHold <= 0) {{
            chibiState.blinkActive = false;
            chibiState.blinkHold = 0.18;
            chibiState.blinkTimer = bMin + Math.random() * Math.max(0.5, bMax - bMin);
          }}
        }} else {{
          chibiState.blinkActive = false;
        }}
      }} else {{
        chibiState.blinkActive = false;
      }}

      // Mouth state with attack (ms) & release (ms)
      const attackSec = (parseFloat(document.getElementById('mtagAttack').value) || 20) / 1000;
      const releaseSec = (parseFloat(document.getElementById('mtagRelease').value) || 120) / 1000;
      const rawVoice = chibiState.demoTalk || state.voiceMouthOverride > thresh || state.ttsActive;
      if (rawVoice) {{
        chibiState.talkHoldTimer = releaseSec;
        chibiState.attackTimer = (chibiState.attackTimer || 0) + dt;
        if (chibiState.attackTimer >= attackSec) chibiState.talking = true;
      }} else {{
        chibiState.attackTimer = 0;
        chibiState.talkHoldTimer = Math.max(0, (chibiState.talkHoldTimer || 0) - dt);
        if (chibiState.talkHoldTimer <= 0) chibiState.talking = false;
      }}

      if (chibiState.talking) {{
        chibiState.mouthOpen = document.getElementById('mtagAlternate').checked
          ? (Math.sin(t * Math.PI * 2 * altFreq) > 0)
          : true;
      }} else {{
        chibiState.mouthOpen = false;
      }}


      const cModal = document.getElementById('chibiCanvas');
      if (document.getElementById('chibiModal').classList.contains('open')) {{
        renderChibiCanvas(cModal.getContext('2d'), cModal.width, cModal.height, t);
      }}
      if (chibiState.docked) {{
        const cDock = document.getElementById('chibiDockCanvas');
        renderChibiCanvas(cDock.getContext('2d'), cDock.width, cDock.height, t);
      }}
    }}

    // Sync initial chibi button active state
    document.querySelectorAll('[data-chibi]').forEach(b => b.classList.toggle('active', b.getAttribute('data-chibi') === chibiState.charId));

    // Chibi UI Listeners
    document.getElementById('btnChibiStudio').addEventListener('click', () => document.getElementById('chibiModal').classList.add('open'));
    document.getElementById('btnCloseChibiModal').addEventListener('click', () => document.getElementById('chibiModal').classList.remove('open'));
    document.getElementById('chibiModal').addEventListener('click', e => {{
      if (e.target.id === 'chibiModal') document.getElementById('chibiModal').classList.remove('open');
    }});
    document.getElementById('btnToggleChibiDock').addEventListener('click', () => {{
      chibiState.docked = !chibiState.docked;
      document.getElementById('chibiDock').style.display = chibiState.docked ? 'block' : 'none';
      document.getElementById('btnToggleChibiDock').classList.toggle('active', chibiState.docked);
    }});
    document.querySelectorAll('[data-chibi]').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('[data-chibi]').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        chibiState.charId = btn.getAttribute('data-chibi');
      }});
    }});
    document.getElementById('btnModelApi').addEventListener('click', () => {{
      chibiState.modelMode = 'api';
      document.getElementById('btnModelApi').classList.add('active');
      document.getElementById('btnModelLocal').classList.remove('active');
      document.getElementById('apiConfigBox').style.display = 'block';
      document.getElementById('localConfigBox').style.display = 'none';
    }});
    document.getElementById('btnModelLocal').addEventListener('click', () => {{
      chibiState.modelMode = 'local';
      document.getElementById('btnModelLocal').classList.add('active');
      document.getElementById('btnModelApi').classList.remove('active');
      document.getElementById('localConfigBox').style.display = 'block';
      document.getElementById('apiConfigBox').style.display = 'none';
    }});
    document.getElementById('localModelFile').addEventListener('change', e => {{
      const f = e.target.files?.[0];
      if (!f) return;
      document.getElementById('localModelStatus').textContent = '已挂载本地模型: ' + f.name;
      showToast('已挂载本地模型: ' + f.name);
    }});

    async function chibiSpeakAndReply(userMsg) {{
      const box = document.getElementById('chibiReplyBox');
      const dockB = document.getElementById('chibiDockBubble');
      box.textContent = '思考中...';
      let reply = '';
      const persona = chibiState.charId === 'pink' ? 'Pink Demon（调皮可爱的暗夜酒吧女仆）' : 'Silver Crown（优雅温柔的银冠少女）';

      if (chibiState.modelMode === 'api') {{
        const url = (document.getElementById('apiEndpoint').value || '').trim();
        const key = (document.getElementById('apiKeyInput').value || '').trim();
        const model = (document.getElementById('apiModelName').value || 'gpt-4o-mini').trim();
        if (url && key) {{
          try {{
            const res = await fetch(url, {{
              method: 'POST',
              headers: {{ 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key }},
              body: JSON.stringify({{
                model,
                messages: [
                  {{ role: 'system', content: `你是${{persona}}，请用简短可爱的二次元口吻回复。` }},
                  {{ role: 'user', content: userMsg }}
                ]
              }})
            }});
            const data = await res.json();
            reply = data.choices?.[0]?.message?.content || '';
          }} catch (err) {{}}
        }}
      }} else {{
        const localUrl = (document.getElementById('localEndpoint').value || '').trim();
        if (localUrl) {{
          try {{
            const res = await fetch(localUrl, {{
              method: 'POST',
              headers: {{ 'Content-Type': 'application/json' }},
              body: JSON.stringify({{ model: 'local', prompt: userMsg, stream: false }})
            }});
            const data = await res.json();
            reply = data.response || data.message?.content || '';
          }} catch (err) {{}}
        }}
      }}

      if (!reply) {{
        reply = chibiState.charId === 'pink'
          ? `哼哼~ 听到你说「${{userMsg}}」啦！今晚暗夜酒吧特调已经准备好咯♪`
          : `收到你的消息「${{userMsg}}」~ 我会一直在舞台上陪着你的！`;
      }}

      box.textContent = reply;
      dockB.textContent = reply;
      // Trigger Voice TTS / Audio lip-sync
      document.getElementById('ttsInput').value = reply;
      document.getElementById('btnTtsSpeak').click();
    }}

    document.getElementById('btnChibiBlink').addEventListener('click', () => {{
      chibiState.blinkEnabled = !chibiState.blinkEnabled;
      document.getElementById('btnChibiBlink').classList.toggle('active', chibiState.blinkEnabled);
    }});


    document.getElementById('btnChibiSend').addEventListener('click', () => {{
      const inp = document.getElementById('chibiChatInput');
      const txt = (inp.value || '').trim() || '你好呀！';
      inp.value = '';
      chibiSpeakAndReply(txt);
    }});

    requestAnimationFrame(tick);

    // === 8 Motion Effects Interactive Engine ===
    (function initMotionEffects() {{
      const AMB_PALETTES = {{
        silver_crown: ['rgba(168,196,255,0.24)', 'rgba(130,110,220,0.20)'],
        pink_demon:   ['rgba(240,120,160,0.25)', 'rgba(180,60,110,0.20)'],
        blue_rose:    ['rgba(96,170,255,0.24)', 'rgba(120,90,235,0.20)'],
        cyber_diva:   ['rgba(64,230,220,0.24)', 'rgba(180,90,255,0.22)'],
        neon_candy:   ['rgba(72,188,255,0.24)', 'rgba(255,120,175,0.22)'],
      }};
      function syncAmbientGlow() {{
        const ag = document.getElementById('ambientGlow');
        if (!ag) return;
        const p = AMB_PALETTES[currentCharId] || AMB_PALETTES.pink_demon;
        ag.style.setProperty('--amb-1', p[0]);
        ag.style.setProperty('--amb-2', p[1]);
      }}
      syncAmbientGlow();

      // 1. Fluid Highlight
      function setupFluidGroup(containerSel, itemSel) {{
        const box = document.querySelector(containerSel);
        if (!box) return null;
        const pill = document.createElement('div');
        pill.className = 'fluid-pill';
        box.prepend(pill);
        function move(animate = true) {{
          const act = box.querySelector(itemSel + '.active');
          if (!act) {{ pill.style.opacity = '0'; return; }}
          pill.style.opacity = '1';
          if (animate) {{
            pill.classList.add('stretching');
            clearTimeout(pill._st);
            pill._st = setTimeout(() => pill.classList.remove('stretching'), 220);
          }}
          pill.style.left = act.offsetLeft + 'px';
          pill.style.top = act.offsetTop + 'px';
          pill.style.width = act.offsetWidth + 'px';
          pill.style.height = act.offsetHeight + 'px';
        }}
        setTimeout(() => move(false), 60);
        window.addEventListener('resize', () => move(false));
        return move;
      }}
      const moveModePill = setupFluidGroup('.mode-pills', '.pill');
      document.querySelectorAll('.mode-pills .pill').forEach(b => b.addEventListener('click', () => setTimeout(() => moveModePill && moveModePill(true), 10)));

      // 2. Card Spotlight + 3. Staggered Scroll Reveal + 4. In-Place FLIP Expand
      const cards = Array.from(document.querySelectorAll('#rightPanel .card'));
      const io = new IntersectionObserver((entries) => {{
        entries.forEach(en => {{
          if (en.isIntersecting) en.target.classList.add('in-view');
        }});
      }}, {{ root: document.getElementById('rightPanel'), threshold: 0.02 }});

      cards.forEach((card, idx) => {{
        card.classList.add('stagger-item');
        card.style.setProperty('--stagger-delay', (idx * 55) + 'ms');
        io.observe(card);
        setTimeout(() => card.classList.add('in-view'), 80 + idx * 55);

        card.addEventListener('pointermove', e => {{
          const r = card.getBoundingClientRect();
          card.style.setProperty('--mx', (e.clientX - r.left) + 'px');
          card.style.setProperty('--my', (e.clientY - r.top) + 'px');
        }});


      }});


      // 5. Magnetic Buttons
      document.querySelectorAll('.top-btn, .btn, .pill').forEach(btn => {{
        btn.addEventListener('pointermove', e => {{
          const r = btn.getBoundingClientRect();
          const dx = (e.clientX - (r.left + r.width / 2)) * 0.22;
          const dy = (e.clientY - (r.top + r.height / 2)) * 0.22;
          btn.style.transform = `translate(${{dx.toFixed(1)}}px, ${{dy.toFixed(1)}}px)`;
        }});
        btn.addEventListener('pointerleave', () => {{ btn.style.transform = ''; }});
      }});


      // Clickable Character Cards: sync ambient glow on character selection
      document.querySelectorAll('#charGrid [data-char]').forEach(c => {{
        c.addEventListener('click', () => setTimeout(syncAmbientGlow, 20));
      }});

      // Stage Breeze Physics Toggle
      (function initBreezePhysics() {{
        const btn = document.getElementById('btnBreezeToggle');
        if (!btn) return;
        btn.addEventListener('click', () => {{
          state.breezeOn = !state.breezeOn;
          btn.classList.toggle('active', state.breezeOn);
          showToast(state.breezeOn ? '微风吹拂：已开启 🍃' : '微风吹拂：已关闭');
        }});
      }})();

      // Stage Mouse Spotlight Aura
      (function initStageSpotlight() {{
        const stage = document.getElementById('stageWrap');
        const spot = document.getElementById('stageSpotlight');
        const btn = document.getElementById('btnSpotToggle');
        if (!stage || !spot || !btn) return;
        let on = true;

        stage.addEventListener('pointermove', (e) => {{
          if (!on) return;
          const r = stage.getBoundingClientRect();
          spot.style.setProperty('--sx', (e.clientX - r.left) + 'px');
          spot.style.setProperty('--sy', (e.clientY - r.top) + 'px');
        }});

        btn.addEventListener('click', () => {{
          on = !on;
          spot.classList.toggle('off', !on);
          btn.classList.toggle('active', on);
          showToast(on ? '舞台聚光灯：已开启 🔦' : '舞台聚光灯：已关闭');
        }});
      }})();

      // Affinity / Bond Counter HUD
      (function initAffinityHud() {{
        const badge = document.getElementById('affinityBadge');
        const valEl = document.getElementById('affinityVal');
        if (!badge || !valEl) return;
        let affinity = 0;
        const MILESTONES = [10, 25, 50, 100];

        function spawnFloatPop(clientX, clientY, label) {{
          const stage = document.getElementById('stageWrap');
          if (!stage) return;
          const r = stage.getBoundingClientRect();
          const el = document.createElement('div');
          el.className = 'float-pop';
          el.textContent = label || '+1 💖';
          el.style.left = ((clientX != null ? clientX - r.left : r.width * 0.5)) + 'px';
          el.style.top = ((clientY != null ? clientY - r.top : r.height * 0.36)) + 'px';
          stage.appendChild(el);
          setTimeout(() => el.remove(), 980);
        }}

        window.addAffinity = function(pts, clientX, clientY, popLabel) {{
          const prev = affinity;
          const delta = pts || 1;
          affinity += delta;
          valEl.textContent = String(affinity);
          badge.classList.remove('pulse');
          void badge.offsetWidth;
          badge.classList.add('pulse');
          setTimeout(() => badge.classList.remove('pulse'), 240);
          spawnFloatPop(clientX, clientY, popLabel || ('+' + delta + ' 💖'));

          const hit = MILESTONES.find(m => prev < m && affinity >= m);
          if (hit) {{
            if (window.playSfx) window.playSfx('sparkle');
            const stage = document.getElementById('stageWrap');
            if (stage && window.spawnBurstParticles) {{
              const r = stage.getBoundingClientRect();
              window.spawnBurstParticles(r.left + r.width * 0.5, r.top + r.height * 0.35, 'star');
            }}
            showToast('🎉 羁绊达成 ' + hit + ' 点！好感度升级 💖');
          }}
        }};

        badge.addEventListener('click', () => {{
          window.addAffinity(1);
          if (window.playSfx) window.playSfx('happy');
          showToast('当前互动好感度：' + affinity + ' 点 💖');
        }});
      }})();

      // Character Interactive Speech Bubble
      (function initCharSpeech() {{
        const bubble = document.getElementById('charSpeechBubble');
        const btnTalk = document.getElementById('btnTalk');
        if (!bubble || !btnTalk) return;

        const LINES = {{
          head: {{
            zh: ['呜哇…摸头好舒服 ♪', '嘿嘿，再多摸一会儿嘛~', '心情瞬间变好了！✨'],
            en: ['Mmm... headpats feel nice ♪', 'Hehe, a little more please~', 'My mood just leveled up! ✨']
          }},
          body: {{
            zh: ['呀！突然戳哪里呢… 😳', '好、好害羞啦…', '不要乱点人家嘛！'],
            en: ['Eek! Watch where you poke... 😳', 'S-so embarrassing...', "Hey, don't poke me like that!"]
          }},
          starry: {{
            zh: ['哇！吓了一跳 ✨', '闪闪发光的瞬间！', '被你发现啦~ ⭐'],
            en: ['Whoa! You startled me ✨', 'So sparkly!', 'You caught me~ ⭐']
          }},
          idle: {{
            zh: ['今天也要一起加油哦 ♪', '一直看着我…是喜欢我吗？', '试试切换不同的舞台和服饰吧！', '鼠标移动时我的视线会跟着你哦~'],
            en: ["Let's do our best today ♪", 'Staring at me... do you like me?', 'Try switching stages and outfits!', 'My eyes follow your cursor around~']
          }}
        }};

        let hideTid = null;
        window.showCharSpeech = function(cat) {{
          const lang = (typeof state !== 'undefined' && state.lang === 'en') ? 'en' : 'zh';
          const pool = (LINES[cat] && LINES[cat][lang]) || LINES.idle[lang];
          const text = pool[Math.floor(Math.random() * pool.length)];
          bubble.textContent = text;
          bubble.classList.add('show');
          clearTimeout(hideTid);
          hideTid = setTimeout(() => bubble.classList.remove('show'), 3000);
        }};

        btnTalk.addEventListener('click', () => {{
          window.showCharSpeech('idle');
          if (window.playSfx) window.playSfx('happy');
          const stage = document.getElementById('stageWrap');
          if (stage && window.spawnBurstParticles) {{
            const r = stage.getBoundingClientRect();
            window.spawnBurstParticles(r.left + r.width * 0.5, r.top + r.height * 0.32, 'heart');
          }}
        }});

        document.addEventListener('keydown', (e) => {{
          const tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : '';
          if (tag === 'input' || tag === 'textarea' || e.ctrlKey || e.metaKey || e.altKey) return;
          const exprKeys = ['happy', 'shy', 'angry', 'tired', 'starry'];
          const idx = ['1', '2', '3', '4', '5'].indexOf(e.key);
          if (idx !== -1) {{
            const btn = document.querySelector('.expr-grid-5 .btn[data-expr="' + exprKeys[idx] + '"]');
            if (btn) btn.click();
          }} else if (e.code === 'Space') {{
            e.preventDefault();
            btnTalk.click();
          }}
        }});
      }})();

      // Interactive Web Audio SFX Synthesizer (zero external audio files)
      (function initSfx() {{
        const btnSfx = document.getElementById('btnSfx');
        if (!btnSfx) return;
        let sfxEnabled = true;
        let audioCtx = null;

        function ensureCtx() {{
          if (!audioCtx) {{
            const AC = window.AudioContext || window.webkitAudioContext;
            if (AC) audioCtx = new AC();
          }}
          if (audioCtx && audioCtx.state === 'suspended') {{
            audioCtx.resume().catch(() => {{}});
          }}
          return audioCtx;
        }}

        function playTone(freq, startOffset, dur, type, vol) {{
          const ctx = ensureCtx();
          if (!ctx) return;
          const t = ctx.currentTime + startOffset;
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.type = type || 'sine';
          osc.frequency.setValueAtTime(freq, t);
          gain.gain.setValueAtTime(0.0001, t);
          gain.gain.exponentialRampToValueAtTime(vol || 0.06, t + 0.015);
          gain.gain.exponentialRampToValueAtTime(0.0001, t + dur);
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.start(t);
          osc.stop(t + dur + 0.02);
        }}

        window.playSfx = function(kind) {{
          if (!sfxEnabled) return;
          if (kind === 'happy') {{
            playTone(523.25, 0.00, 0.14, 'sine', 0.06);
            playTone(659.25, 0.07, 0.16, 'sine', 0.06);
            playTone(783.99, 0.14, 0.22, 'triangle', 0.05);
          }} else if (kind === 'shy') {{
            playTone(440.00, 0.00, 0.14, 'sine', 0.05);
            playTone(554.37, 0.09, 0.18, 'sine', 0.045);
          }} else if (kind === 'sparkle') {{
            playTone(659.25, 0.00, 0.12, 'triangle', 0.05);
            playTone(880.00, 0.06, 0.14, 'triangle', 0.05);
            playTone(1046.50, 0.12, 0.22, 'sine', 0.055);
          }} else {{
            playTone(587.33, 0.00, 0.09, 'sine', 0.04);
          }}
        }};

        btnSfx.addEventListener('click', () => {{
          sfxEnabled = !sfxEnabled;
          btnSfx.classList.toggle('active', sfxEnabled);
          btnSfx.textContent = sfxEnabled ? '🔊' : '🔇';
          if (sfxEnabled) window.playSfx('pop');
          showToast(sfxEnabled ? '互动音效：已开启 🔊' : '互动音效：已静音 🔇');
        }});

        document.querySelectorAll('.expr-grid-5 .btn').forEach(b => {{
          b.addEventListener('click', () => {{
            if (window.playSfx) window.playSfx('sparkle');
          }});
        }});
      }})();

      // Stage Ambient Particles & Interactive Burst FX
      (function initStageFx() {{
        const fxCanvas = document.getElementById('fxCanvas');
        const stageWrap = document.getElementById('stageWrap');
        const btnFx = document.getElementById('btnFx');
        if (!fxCanvas || !stageWrap || !btnFx) return;
        const ctx = fxCanvas.getContext('2d');
        if (!ctx) return;

        const MODES = [
          {{ id: 'off', label: '关闭', icon: '✨' }},
          {{ id: 'sakura', label: '樱花飘落 🌸', icon: '🌸' }},
          {{ id: 'starlight', label: '星光粒子 ✨', icon: '🌟' }},
          {{ id: 'snow', label: '冬日飘雪 ❄️', icon: '❄️' }}
        ];
        let modeIdx = 0;
        let width = 0, height = 0, dpr = 1;
        const ambient = [];
        const bursts = [];

        function resizeFx() {{
          const rect = stageWrap.getBoundingClientRect();
          dpr = Math.min(window.devicePixelRatio || 1, 2);
          width = Math.max(1, Math.floor(rect.width));
          height = Math.max(1, Math.floor(rect.height));
          fxCanvas.width = Math.floor(width * dpr);
          fxCanvas.height = Math.floor(height * dpr);
          ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        }}
        resizeFx();
        window.addEventListener('resize', resizeFx);
        if (typeof ResizeObserver !== 'undefined') {{
          new ResizeObserver(resizeFx).observe(stageWrap);
        }}

        function makeAmbient(randomY) {{
          return {{
            x: Math.random() * (width || 800),
            y: randomY ? Math.random() * (height || 600) : -16,
            r: 3 + Math.random() * 5,
            vx: (Math.random() - 0.5) * 0.6,
            vy: 0.7 + Math.random() * 1.1,
            phase: Math.random() * Math.PI * 2,
            rot: Math.random() * Math.PI * 2,
            vrot: (Math.random() - 0.5) * 0.04,
            alpha: 0.45 + Math.random() * 0.45
          }};
        }}

        function syncAmbientCount() {{
          const mode = MODES[modeIdx].id;
          const target = mode === 'off' ? 0 : (mode === 'starlight' ? 34 : 28);
          while (ambient.length < target) ambient.push(makeAmbient(true));
          if (ambient.length > target) ambient.length = target;
        }}

        window.spawnBurstParticles = function(clientX, clientY, kind) {{
          const rect = stageWrap.getBoundingClientRect();
          const cx = (clientX != null ? clientX - rect.left : rect.width * 0.5);
          const cy = (clientY != null ? clientY - rect.top : rect.height * 0.42);
          const count = 12;
          for (let i = 0; i < count; i++) {{
            const ang = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.4;
            const spd = 1.6 + Math.random() * 2.8;
            bursts.push({{
              x: cx, y: cy,
              vx: Math.cos(ang) * spd,
              vy: Math.sin(ang) * spd - 1.2,
              size: 8 + Math.random() * 7,
              life: 1,
              decay: 0.018 + Math.random() * 0.012,
              kind: kind || 'heart',
              rot: (Math.random() - 0.5) * 0.6
            }});
          }}
        }};

        document.querySelectorAll('.expr-grid-5 .btn').forEach(b => {{
          b.addEventListener('click', () => {{
            const rect = stageWrap.getBoundingClientRect();
            window.spawnBurstParticles(rect.left + rect.width * 0.5, rect.top + rect.height * 0.36, 'star');
          }});
        }});

        btnFx.addEventListener('click', () => {{
          modeIdx = (modeIdx + 1) % MODES.length;
          const m = MODES[modeIdx];
          btnFx.classList.toggle('active', m.id !== 'off');
          btnFx.textContent = m.icon;
          syncAmbientCount();
          showToast('氛围特效：' + m.label);
        }});

        function drawHeart(x, y, size, alpha) {{
          ctx.save();
          ctx.translate(x, y);
          ctx.globalAlpha = alpha;
          ctx.fillStyle = '#ff8fab';
          ctx.beginPath();
          const s = size * 0.5;
          ctx.moveTo(0, s * 0.35);
          ctx.bezierCurveTo(s * 0.5, -s * 0.4, s * 1.2, s * 0.2, 0, s * 1.05);
          ctx.bezierCurveTo(-s * 1.2, s * 0.2, -s * 0.5, -s * 0.4, 0, s * 0.35);
          ctx.fill();
          ctx.restore();
        }}

        function drawStar(x, y, size, alpha, color) {{
          ctx.save();
          ctx.translate(x, y);
          ctx.globalAlpha = alpha;
          ctx.fillStyle = color || '#ffe082';
          ctx.beginPath();
          const r = size * 0.55;
          ctx.moveTo(0, -r);
          ctx.quadraticCurveTo(0, 0, r, 0);
          ctx.quadraticCurveTo(0, 0, 0, r);
          ctx.quadraticCurveTo(0, 0, -r, 0);
          ctx.quadraticCurveTo(0, 0, 0, -r);
          ctx.fill();
          ctx.restore();
        }}

        function tickFx(now) {{
          ctx.clearRect(0, 0, width, height);
          const mode = MODES[modeIdx].id;

          if (mode !== 'off') {{
            for (let i = 0; i < ambient.length; i++) {{
              const p = ambient[i];
              p.phase += 0.025;
              p.rot += p.vrot;
              p.x += p.vx + Math.sin(p.phase) * 0.45;
              p.y += mode === 'starlight' ? (p.vy * 0.35) : p.vy;
              if (p.y > height + 20 || p.x < -24 || p.x > width + 24) {{
                ambient[i] = makeAmbient(false);
                continue;
              }}
              if (mode === 'sakura') {{
                ctx.save();
                ctx.translate(p.x, p.y);
                ctx.rotate(p.rot);
                ctx.globalAlpha = p.alpha;
                ctx.fillStyle = '#ffb3c6';
                ctx.beginPath();
                ctx.ellipse(0, 0, p.r, p.r * 0.55, 0, 0, Math.PI * 2);
                ctx.fill();
                ctx.restore();
              }} else if (mode === 'starlight') {{
                const tw = 0.4 + 0.6 * (0.5 + 0.5 * Math.sin(now * 0.004 + p.phase));
                drawStar(p.x, p.y, p.r * 2.1, p.alpha * tw, '#ffd166');
              }} else if (mode === 'snow') {{
                ctx.save();
                ctx.globalAlpha = p.alpha * 0.85;
                ctx.fillStyle = '#eef6ff';
                ctx.beginPath();
                ctx.arc(p.x, p.y, p.r * 0.55, 0, Math.PI * 2);
                ctx.fill();
                ctx.restore();
              }}
            }}
          }}

          for (let i = bursts.length - 1; i >= 0; i--) {{
            const b = bursts[i];
            b.x += b.vx;
            b.y += b.vy;
            b.vy += 0.05;
            b.life -= b.decay;
            if (b.life <= 0) {{
              bursts.splice(i, 1);
              continue;
            }}
            if (b.kind === 'star') drawStar(b.x, b.y, b.size * 1.4, b.life, '#ffe082');
            else drawHeart(b.x, b.y, b.size, b.life);
          }}

          requestAnimationFrame(tickFx);
        }}
        requestAnimationFrame(tickFx);
      }})();

      // Prompt Copy Menu (top-right)
      (function initPromptCopyMenu() {{
        const wrap = document.getElementById('promptMenuWrap');
        const btn = document.getElementById('btnPromptCopy');
        const tip = document.getElementById('promptHoverTip');
        const dropdown = document.getElementById('promptDropdown');
        const btnClone = document.getElementById('btnPromptClone');
        const btnZip = document.getElementById('btnPromptZip');
        if (!wrap || !btn || !tip || !dropdown || !btnClone || !btnZip) return;

        const PROMPT_CLONE = '克隆https://github.com/jiubanshi/jiu_live2dstudio项目。在这个项目基础上，帮我另外创建一个新角色。这是我的角色原图，角色设定图使用nano banana3按项目中character_project.jpeg的方式修改';
        const PROMPT_ZIP = '按压缩包里的 README.md 添加这个新角色并重新打包';

        let hoverTimer = null;
        btn.addEventListener('mouseenter', () => {{
          clearTimeout(hoverTimer);
          if (dropdown.classList.contains('open')) return;
          hoverTimer = setTimeout(() => {{
            if (!dropdown.classList.contains('open')) tip.classList.add('show');
          }}, 1000);
        }});
        btn.addEventListener('mouseleave', () => {{
          clearTimeout(hoverTimer);
          tip.classList.remove('show');
        }});

        function setOpen(open) {{
          dropdown.classList.toggle('open', open);
          btn.setAttribute('aria-expanded', open ? 'true' : 'false');
          if (open) {{
            clearTimeout(hoverTimer);
            tip.classList.remove('show');
          }}
        }}

        btn.addEventListener('click', (e) => {{
          e.stopPropagation();
          setOpen(!dropdown.classList.contains('open'));
        }});

        document.addEventListener('click', (e) => {{
          if (!wrap.contains(e.target)) setOpen(false);
        }});

        function copyText(text, label) {{
          const fallbackCopy = () => {{
            const ta = document.createElement('textarea');
            ta.value = text;
            ta.setAttribute('readonly', '');
            ta.style.position = 'fixed';
            ta.style.opacity = '0';
            document.body.appendChild(ta);
            ta.select();
            let ok = false;
            try {{ ok = document.execCommand('copy'); }} catch (_) {{}}
            document.body.removeChild(ta);
            return ok;
          }};
          if (navigator.clipboard && navigator.clipboard.writeText) {{
            navigator.clipboard.writeText(text).then(() => {{
              showToast('已复制：' + label);
            }}).catch(() => {{
              showToast(fallbackCopy() ? ('已复制：' + label) : '复制失败，请手动重试');
            }});
          }} else {{
            showToast(fallbackCopy() ? ('已复制：' + label) : '复制失败，请手动重试');
          }}
          setOpen(false);
        }}

        btnClone.addEventListener('click', () => copyText(PROMPT_CLONE, 'GitHub 克隆新建角色提示词'));
        btnZip.addEventListener('click', () => copyText(PROMPT_ZIP, '压缩文件夹添加新角色提示词'));
      }})();


    }})();

  </script>
    </body>
    </html>
    """

    html = html.replace("__RUNTIME_MODULES__", RUNTIME_BUNDLE)
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Wrote {OUT_HTML} ({os.path.getsize(OUT_HTML) / 1024:.1f} KB)")

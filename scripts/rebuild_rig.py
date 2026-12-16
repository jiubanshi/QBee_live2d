"""Rebuild declarative bone and secondary-motion bindings for the four avatars."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {
    "model": dict(hair=1.12, skirt=1.12, ribbon=1.08, ear=1.15, bounce=1.08,
                  eyeJelly=1.0, tempo=1.04, sway=1.0),
    "silver_crown_model": dict(hair=0.90, skirt=0.94, ribbon=0.92, ear=0.65, bounce=0.72,
                               eyeJelly=0.85, tempo=0.86, sway=0.76),
    "blue_rose_model": dict(hair=1.05, skirt=1.08, ribbon=1.08, ear=1.35, bounce=1.06,
                            eyeJelly=1.0, tempo=1.10, sway=1.04),
    "cyber_diva_model": dict(hair=1.22, skirt=1.02, ribbon=1.10, ear=0.58, bounce=0.94,
                             eyeJelly=0.92, tempo=1.00, sway=0.92),
}


def rebuild(model_dir, profile):
    path = model_dir / "rig.json"
    rig = json.loads(path.read_text(encoding="utf-8"))
    anchors = rig["anchors"]
    bones = [
        {"id": "torso", "parent": None, "pivot": anchors["bodyPivot"]},
        {"id": "neck", "parent": "torso", "pivot": anchors["neckPivot"]},
        {"id": "head", "parent": "neck", "pivot": anchors["headPivot"]},
    ]
    bindings = {}
    for part in rig["parts"]:
        pid = part["id"]
        if not (model_dir / "parts" / f"{pid}.png").is_file():
            raise ValueError(f"Missing part texture {pid} in {model_dir}")
        binding = {"bone": "head", "deformer": "cranial"}
        if pid == "body_inner" or pid == "neck_shadow" or pid.startswith("neck_"):
            binding = {"bone": "neck", "deformer": "cervical"}
        elif pid in ("bodice", "back_bow", "cat_tail") or pid.startswith("skirt_"):
            binding = {"bone": "torso", "deformer": "torso"}
        elif pid in ("arm_R", "arm_L"):
            is_right = pid.endswith("R")
            b = part["bounds"]
            shoulder = [part["pivot"][0], 0.08]
            elbow = [0.40 if is_right else 0.60, 0.49]
            wrist = [0.25 if is_right else 0.75, 0.91]
            to_canvas = lambda p: [round(b["x"] + p[0] * b["w"], 4),
                                   round(b["y"] + p[1] * b["h"], 4)]
            upper_id, fore_id = f"{pid}_upper", f"{pid}_fore"
            bones.extend([
                {"id": upper_id, "parent": "torso", "pivot": to_canvas(shoulder)},
                {"id": fore_id, "parent": upper_id, "pivot": to_canvas(elbow),
                 "tip": to_canvas(wrist)},
            ])
            binding = {"bone": upper_id, "deformer": "two-bone-arm",
                       "elbow": elbow, "wrist": wrist, "blendSpan": 0.12}
        root_lock = {"back_hair": 0.10, "hair_bangs": 0.14,
                     "hair_side_L": 0.08, "hair_side_R": 0.08}.get(pid)
        if root_lock is not None:
            binding.update(deformer="strand", rootLock=root_lock)
            part["meshRows"] = max(part["meshRows"], 20)
        if pid in ("skirt_front", "skirt_back", "skirt_press_fx"):
            binding["deformer"] = "waist-locked-cloth"
        # Keep the legacy bone key meaningful for downstream tools.
        part["bone"] = binding["bone"]
        part["binding"] = binding
        bindings.setdefault(binding["bone"], []).append(pid)
    rig["partCount"] = len(rig["parts"])
    auto = rig.setdefault("autoRig", {})
    auto.update(
        version="2.0",
        coordinateSystem="canvas-pixels-y-down",
        bones=bones,
        bindings=bindings,
        physicsMultipliers={k: v for k, v in profile.items() if k not in ("tempo", "sway")},
        motionProfile={k: profile[k] for k in ("tempo", "sway")},
        dynamics={"solver": "fixed-step-damped-chain", "stepHz": 240,
                  "rootLocked": True, "sampling": "smoothstep"},
    )
    path.write_text(json.dumps(rig, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(bones), rig["partCount"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=[*PROFILES, "all"], default="all")
    args = parser.parse_args()
    for model, profile in PROFILES.items():
        if args.model in ("all", model):
            bone_count, part_count = rebuild(ROOT / "assets" / model, profile)
            print(f"{model}: {bone_count} bones, {part_count} bound parts")

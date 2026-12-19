#!/usr/bin/env python3
"""Offline builder for lightweight Embedding (bge-small-zh-v1.5 INT8 ONNX) + vector index.

Usage (on a machine with internet for initial model download):
    pip install onnxruntime tokenizers numpy optimum[onnxruntime]
    python3 scripts/build_kb_index.py --export-onnx

Outputs (in ./models/semantic/):
    - model_int8.onnx   (~25 MB, INT8 quantized BGE encoder)
    - tokenizer.json
    - kb_embeddings.npy (FP16 L2-normalized vectors)
    - kb_meta.json      (intent metadata & mapping)
"""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np


def export_bge_onnx(model_name: str, out_dir: Path) -> None:
    onnx_dir = out_dir / "onnx_raw"
    onnx_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["optimum-cli", "export", "onnx", "--model", model_name, str(onnx_dir)],
        check=True,
    )
    from onnxruntime.quantization import QuantType, quantize_dynamic

    raw_model = onnx_dir / "model.onnx"
    int8_model = out_dir / "model_int8.onnx"
    quantize_dynamic(
        model_input=str(raw_model),
        model_output=str(int8_model),
        weight_type=QuantType.QInt8,
    )
    tok_src = onnx_dir / "tokenizer.json"
    if tok_src.exists():
        (out_dir / "tokenizer.json").write_bytes(tok_src.read_bytes())
    print(f"[OK] Exported INT8 ONNX to {int8_model}")


def encode_texts(model_dir: Path, texts: list[str], batch_size: int = 32) -> np.ndarray:
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
    tok.enable_truncation(max_length=128)
    tok.enable_padding(pad_id=0, pad_token="[PAD]")

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    sess = ort.InferenceSession(
        str(model_dir / "model_int8.onnx"),
        opts,
        providers=["CPUExecutionProvider"],
    )

    vecs = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        encs = tok.encode_batch(batch)
        input_ids = np.array([e.ids for e in encs], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encs], dtype=np.int64)
        token_type_ids = np.zeros_like(input_ids, dtype=np.int64)
        out = sess.run(
            None,
            {
                "input_ids": input_ids,
                "attention_mask": attention_mask,
                "token_type_ids": token_type_ids,
            },
        )[0]
        cls_vecs = out[:, 0, :]
        norms = np.linalg.norm(cls_vecs, axis=1, keepdims=True) + 1e-12
        vecs.append((cls_vecs / norms).astype(np.float16))
    return np.vstack(vecs)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="BAAI/bge-small-zh-v1.5")
    parser.add_argument("--kb", default=str(root / "assets" / "daily_dialogue_kb.json"))
    parser.add_argument("--out-dir", default=str(root / "models" / "semantic"))
    parser.add_argument("--export-onnx", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.export_onnx or not (out_dir / "model_int8.onnx").exists():
        export_bge_onnx(args.model, out_dir)

    kb_items = json.loads(Path(args.kb).read_text(encoding="utf-8"))
    texts: list[str] = []
    meta_index: list[int] = []
    for idx, item in enumerate(kb_items):
        pool = [item.get("standard_query", "")] + list(item.get("utterances", []))
        for q in pool:
            q = q.strip()
            if q:
                texts.append(q)
                meta_index.append(idx)

    embeddings = encode_texts(out_dir, texts)
    np.save(out_dir / "kb_embeddings.npy", embeddings)
    (out_dir / "kb_meta.json").write_text(
        json.dumps({"items": kb_items, "meta_index": meta_index}, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[OK] Built index: {len(kb_items)} intents, {len(texts)} vectors -> {out_dir}")


if __name__ == "__main__":
    main()

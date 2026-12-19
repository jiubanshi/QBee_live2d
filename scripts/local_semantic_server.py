#!/usr/bin/env python3
"""Optional local semantic router server for QBee-Live2D Chibi Studio.

Combines:
  1. Fast exact/short-word matching
  2. Lightweight bge-small-zh-v1.5 INT8 ONNX vector retrieval (via onnxruntime)
  3. Optional Qwen 2B GGUF fallback (via llama-cpp-python)

Usage:
    python3 scripts/local_semantic_server.py --port 8787 \
        --model-dir ./models/semantic \
        --gguf ./models/qwen2b-q4_k_m.gguf

Then paste http://127.0.0.1:8787/api/chat into the Chibi Studio "localEndpoint" box.
"""

import argparse
import datetime as dt
import json
import random
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import numpy as np


WEEKDAYS_ZH = ["一", "二", "三", "四", "五", "六", "日"]


def fill_slots(text: str) -> str:
    now = dt.datetime.now()
    tmr = now + dt.timedelta(days=1)
    days_to_sat = (5 - now.weekday()) % 7
    weekend_hint = "今天就是周末啦，好好休息！" if now.weekday() >= 5 else f"距离周末还有 {days_to_sat} 天"
    return (
        text.replace("{current_time}", now.strftime("%H:%M"))
        .replace("{current_date}", now.strftime("%Y年%m月%d日"))
        .replace("{weekday}", WEEKDAYS_ZH[now.weekday()])
        .replace("{tomorrow_date}", tmr.strftime("%Y年%m月%d日"))
        .replace("{tomorrow_weekday}", WEEKDAYS_ZH[tmr.weekday()])
        .replace("{weekend_hint}", weekend_hint)
    )


class LocalSemanticEngine:
    def __init__(self, model_dir: Path, gguf_path: str | None = None, threshold: float = 0.78):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.threshold = threshold
        self.tok = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tok.enable_truncation(max_length=128)
        self.tok.enable_padding(pad_id=0, pad_token="[PAD]")

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        self.sess = ort.InferenceSession(
            str(model_dir / "model_int8.onnx"),
            opts,
            providers=["CPUExecutionProvider"],
        )

        self.embeddings = np.load(model_dir / "kb_embeddings.npy").astype(np.float32)
        meta = json.loads((model_dir / "kb_meta.json").read_text(encoding="utf-8"))
        self.items = meta["items"]
        self.meta_index = meta["meta_index"]

        self.llm = None
        if gguf_path and Path(gguf_path).exists():
            from llama_cpp import Llama

            self.llm = Llama(
                model_path=gguf_path,
                n_ctx=2048,
                n_threads=4,
                n_gpu_layers=-1,
                use_mmap=True,
                verbose=False,
            )

    def encode(self, text: str) -> np.ndarray:
        enc = self.tok.encode(text)
        ids = np.array([enc.ids], dtype=np.int64)
        mask = np.array([enc.attention_mask], dtype=np.int64)
        tids = np.zeros_like(ids, dtype=np.int64)
        out = self.sess.run(None, {"input_ids": ids, "attention_mask": mask, "token_type_ids": tids})[0]
        vec = out[0, 0]
        return (vec / (np.linalg.norm(vec) + 1e-12)).astype(np.float32)

    def route(self, prompt: str, char_id: str = "pink") -> dict:
        t0 = time.perf_counter()
        q = prompt.strip()
        if not q:
            return {"hit": False, "source": "empty", "score": 0.0, "response": "我没收到清晰的内容，随时可以重新输入告诉我。"}

        q_vec = self.encode(q)
        scores = self.embeddings @ q_vec
        top_idx = np.argsort(scores)[::-1][:3]
        best_pos = int(top_idx[0])
        best_score = float(scores[best_pos])
        item = self.items[self.meta_index[best_pos]]
        th = float(item.get("threshold", self.threshold))
        # BGE scores sit slightly higher than char n-gram TF-IDF; enforce sensible floor
        effective_th = max(th, 0.72)

        if best_score >= effective_th:
            persona_pool = (item.get("persona_replies") or {}).get(char_id) or []
            pool = persona_pool if persona_pool else ([item["response_text"]] + list(item.get("variants", [])))
            reply = fill_slots(random.choice(pool))
            return {
                "hit": True,
                "source": "bge_onnx",
                "intent_id": item["id"],
                "score": round(best_score, 4),
                "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
                "response": reply,
            }

        if self.llm is not None:
            persona = "Pink Demon（调皮可爱的暗夜酒吧女仆）" if char_id == "pink" else "Silver Crown（优雅温柔的银冠少女）"
            resp = self.llm.create_chat_completion(
                messages=[
                    {"role": "system", "content": f"你是{persona}，请用简短可爱的二次元口吻回复。"},
                    {"role": "user", "content": q},
                ],
                max_tokens=256,
                temperature=0.35,
            )
            return {
                "hit": False,
                "source": "qwen_gguf",
                "intent_id": "llm_fallback",
                "score": round(best_score, 4),
                "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
                "response": resp["choices"][0]["message"]["content"],
            }

        return {
            "hit": False,
            "source": "fallback",
            "intent_id": item["id"],
            "score": round(best_score, 4),
            "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
            "response": "",
        }


def make_handler(engine: LocalSemanticEngine):
    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, code: int, payload: dict) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_OPTIONS(self):
            self._send_json(200, {"ok": True})

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            if self.path == "/api/embeddings":
                text = body.get("prompt") or body.get("input") or ""
                if isinstance(text, list):
                    text = text[0] if text else ""
                vec = engine.encode(str(text)).tolist()
                self._send_json(200, {"embedding": vec})
                return
            prompt = body.get("prompt") or ""
            char_id = body.get("charId") or "pink"
            self._send_json(200, engine.route(str(prompt), str(char_id)))

    return Handler


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--model-dir", default=str(root / "models" / "semantic"))
    parser.add_argument("--gguf", default=None)
    parser.add_argument("--threshold", type=float, default=0.78)
    args = parser.parse_args()

    engine = LocalSemanticEngine(Path(args.model_dir), args.gguf, args.threshold)
    server = HTTPServer((args.host, args.port), make_handler(engine))
    print(f"Serving local semantic router at http://{args.host}:{args.port}/api/chat")
    server.serve_forever()


if __name__ == "__main__":
    main()

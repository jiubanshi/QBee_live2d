# 后台小人本地模型：轻量语义检索 + LLM 兜底说明

已在 **后台小人（施工中）→ 对话模型接口 → 本地模型** 中集成三层语义路由方案，默认离线可用、毫秒级响应：

## 1. 新增与修改的文件

- `assets/daily_dialogue_kb.json`：12 大日常场景、**92 条意图 / 528 条问法向量**（含 Pink Demon / Silver Crown 角色化回复与实时时间/日期槽位）。
- `scripts/build_preview.py`：已注入 `DAILY_DIALOGUE_KB`、`SemanticRouter` 引擎，并升级「本地模型」配置面板（启用开关、命中阈值滑块、`.json` 知识库热加载、可选外部 Embedding 接口与候选意图点选）。
- `dist/pink_demon_rig_preview.html`：已重新构建，打开即可直接使用。
- `scripts/build_kb_index.py`：可选离线脚本，用于导出 `BAAI/bge-small-zh-v1.5` INT8 ONNX（约 25 MB）并构建 FP16 `.npy` 向量索引。
- `scripts/local_semantic_server.py`：可选本地 HTTP 服务，将 `bge-small-zh-v1.5` ONNX 与 `Qwen 2B` GGUF（`llama-cpp-python`）封装为 `/api/chat` 与 `/api/embeddings`。

## 2. 两种使用模式

### 模式 A：纯离线开箱即用（默认）
直接打开 `dist/pink_demon_rig_preview.html` → 点击「后台小人」→ 切换到「本地模型」即可对话：
1. **精确快路径**：短词/常用词（如 `早`、`晚安`、`ok`、`谢谢`、`几点`）瞬时命中（`< 0.1 ms`）。
2. **内置向量检索**：字符 1/2/3-gram TF-IDF 余弦相似度检索，支持角色差异化回复和实时时间/日期槽位（`< 2 ms`）。
3. **热更新知识库**：点击「上传本地模型 / 自定义对话库」选择自定义 `.json` 文件，可即时重建内存向量索引。

### 模式 B：升级为 `bge-small-zh-v1.5` INT8 ONNX + `Qwen 2B` 兜底
在联网环境执行一次导出：
```bash
pip install onnxruntime tokenizers numpy optimum[onnxruntime]
python3 scripts/build_kb_index.py --export-onnx
```
启动本地服务（若需 `Qwen 2B` 兜底，额外传入 `--gguf` 并安装 `llama-cpp-python`）：
```bash
python3 scripts/local_semantic_server.py --port 8787 \
  --model-dir ./models/semantic \
  --gguf ./models/qwen2b-q4_k_m.gguf
```
然后在「本地模型」面板的 **兜底推理地址** 填入 `http://127.0.0.1:8787/api/chat` 即可。

## 3. 修改对话库后重新打包
编辑 `assets/daily_dialogue_kb.json` 后运行：
```bash
python3 scripts/build_preview.py
```

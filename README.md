# LLM Wiki

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)

以**閱讀理解與長期吸收**為核心的本機研究知識庫模板。由 LLM 協助將論文、技術報告與文章整理為可追溯的 Markdown 頁面，並搭配去 AI 味（unslop）編修與知識圖譜追蹤。

本 repo 為空白模板，不含任何個人知識頁或預設領域。

## 核心原則

- **匯入（ingest）≠ 吸收**：寫進 `wiki/` 只代表存檔；`/wiki-ingest` 預設先產出一份 1 螢幕白話閱讀導讀與經過 unslop 編修的 source 頁，需要時才展開 concept 頁或逐條核對。
- **純對話學習與複習**：`/wiki-study` 直接在對話裡整理導讀、出題、補弱與進行 SM-2 間隔複習（`tools/learning.py`）。
- **知識圖譜追蹤**：提供 `relations.py`、`lineage.py`、`relation_canvas.py`、`graph_view.py`，方便在 Obsidian 追蹤頁面關係與研究系譜。
- **高效檢索與品質檢查**：預設 BM25 + 圖譜走訪（`search.py --no-vector`），並可透過 `tools/lint.py` 與 `/wiki-lint` 檢查結構與文字品質。

## 快速開始

需要 Python 3.12+ 與 [uv](https://docs.astral.sh/uv/)：

```bash
uv sync
uv run pytest -q
uv run python -I tools/lint.py
```

開始使用前，先修改 [`PURPOSE.md`](PURPOSE.md) 填入你的目標、問題與領域，再把原始資料放進 `raw/sources/`（gitignored），在支援 `.agents/skills/` 的 agent 裡呼叫 `/wiki-ingest`。

## 主要技能（`.agents/skills/`）

- `/wiki-ingest`：來源匯入（閱讀導讀與 source 頁，含 unslop 編修）
- `/wiki-query`：以 wiki 為主的問答與引用
- `/wiki-study`：對話式導讀、測驗、補弱與間隔複習
- `/wiki-save`：把對話中有長期價值的判斷存進 `wiki/`
- `/wiki-lint`：檢查連結、frontmatter、帳本、語意與文字品質（unslop）

## 目錄

- `wiki/`：知識頁面（`assets/` 放截圖、`canvases/` 放關聯畫布、`meta/` 放帳本與系譜）
- `raw/sources/`：唯讀原始資料（不進 git）
- `tools/`、`tests/`：Python 工具與測試
- `.agents/skills/`：5 個核心 skill
- `.llm-wiki/memory/`：本機學習紀錄、問題紀錄與存取紀錄（不進 git）

## 授權

程式碼與模板採用 [MIT License](LICENSE)。

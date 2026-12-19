# LLM Wiki（精簡閱讀版）

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)

以**人類閱讀與吸收**為優先的個人知識庫模板。由 LLM 協助把論文、技術報告與文章整理成可追溯的 Markdown 頁面，並刻意移除重型多代理審核與自動化驗證流水線，減少 token 消耗。

這個 repo 是空白模板：不含任何個人知識頁或預設領域。

## 核心原則

- **匯入（ingest）≠ 吸收**：寫進 `wiki/` 只代表存檔；`/wiki-ingest` 預設先給你一份 1 螢幕白話短導讀與精簡 source 頁，不自動跑多輪核對或批次擴寫。
- **純對話學習與複習**：`/wiki-study` 直接在對話裡整理導讀、出短題、補弱與做 SM-2 間隔複習（`tools/learning.py`）。
- **知識圖譜追蹤**：保留 `relations.py`、`lineage.py`、`relation_canvas.py`、`graph_view.py`，方便在 Obsidian 追蹤頁面關係與研究系譜。
- **輕量檢索與檢查**：預設 BM25 + 圖譜走訪（`search.py --no-vector`），需要時手動跑 `tools/lint.py`。

## 快速開始

需要 Python 3.12+ 與 [uv](https://docs.astral.sh/uv/)：

```bash
uv sync
uv run pytest -q
uv run python -I tools/lint.py
```

開始使用前，先修改 [`PURPOSE.md`](PURPOSE.md) 填入你的目標、問題與領域，再把原始資料放進 `raw/sources/`（gitignored），在支援 `.agents/skills/` 的 agent 裡呼叫 `/wiki-ingest`。

## 主要技能（`.agents/skills/`）

- `/wiki-ingest`：輕量匯入（短導讀 + 精簡 source 頁）
- `/wiki-query`：以 wiki 為主的問答與引用
- `/wiki-study`：對話式導讀、測驗、補弱與間隔複習
- `/wiki-save`：把對話中有長期價值的判斷存進 `wiki/`
- `/wiki-lint`：檢查連結、frontmatter、帳本與健康狀態

## 目錄

- `wiki/`：知識頁面（`assets/` 放截圖、`canvases/` 放關聯畫布、`meta/` 放帳本與系譜）
- `raw/sources/`：唯讀原始資料（不進 git）
- `tools/`、`tests/`：Python 工具與測試
- `.agents/skills/`：5 個核心 skill
- `.llm-wiki/memory/`：本機學習紀錄、問題紀錄與存取紀錄（不進 git）

## 授權

程式碼與模板採用 [MIT License](LICENSE)。

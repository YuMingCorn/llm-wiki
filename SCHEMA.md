---
title: Schema
---

# Schema — Wiki 結構規則

核心結構規範。可程式化檢查的規則由 `tools/lint.py` 執行，本文件僅列出關鍵約定。

## 1. 目錄結構

| 層 | 路徑 | 誰寫 | 規則 |
|---|---|---|---|
| 原始資料 | `raw/sources/` | 人類 | 唯讀 |
| Wiki | `wiki/` | LLM + 人類 | 知識頁面 |
| 規則 | `PURPOSE.md`、`SCHEMA.md`、`GLOSSARY.md`、`AGENTS.md`、`.agents/skills/` | 共同演化 | 改動記 `wiki/log.md`（`schema`） |
| 暫存／本機紀錄 | `.llm-wiki/` | 工具 | 不進 git（個人學習紀錄在 `.llm-wiki/memory/`） |

## 2. 頁面類型與導覽

`wiki/<domain>/<類型>/`：`entity`、`concept`、`source`、`query`、`synthesis`、`comparison`、`topic`。

- 檔名規則：`source` 用 `YYYY-作者或機構-短標題`、`query` 用 `YYYY-MM-DD-短標題`、`comparison` 用 `a-vs-b`、其他 kebab-case。
- 導覽：`wiki/index.md` → `wiki/<domain>/index.md` → 主題頁 → 內容頁；主題頁是歸屬的唯一記錄處。
- 畫布：`wiki/canvases/relations.canvas`（由 `tools/relation_canvas.py` 產生）與 `.obsidian/graph.json`（由 `tools/graph_view.py` 產生）用於追蹤知識圖譜。
- `wiki/meta/` 放來源帳本與研究系譜，不手動編輯。
- 舊頁不因規則改版批次改寫，碰到再改。

## 3. Frontmatter（每頁必備）

```yaml
---
title: 頁面標題
type: entity | concept | source | query | synthesis | comparison | topic
domain: <domain>   # 例：music、history、cross
tags: [tag1, tag2]
sources: [wiki/<domain>/sources/xxx.md]
created: YYYY-MM-DD
updated: YYYY-MM-DD
status: active | draft | disputed | superseded | archived
---
```

- `source` 頁另備：`tier`（`primary` | `secondary` | `tertiary`）、`coverage`（`full` | `partial`）、`source_kind`（`paper` | `report` | `article` | `docs` | `book` | `code`）。
- 選填關係欄位（供 `relations.py`、`relation_canvas.py` 使用）：`requires`、`extends`、`alternative_to`、`contradicts`（repo 相對路徑；每個關係要有內文依據）。
- 選填 `aliases`：concept／entity 常見中文別名（給搜尋與 lint 用）。

## 4. 連結與書寫規則

- 頁面間用相對路徑 Markdown 連結（不用 `[[wikilink]]`）。
- 論點附出處；跨來源接起來的結論標「推論：」；沒證據寫「待查證」；白話舉例標「解說：」。
- source ↔ concept／entity 雙向連結：`sources` 指回 source 頁，source 頁的「## 本來源更新的頁面」列出更新的頁。
- source 頁之間的前後關係只寫在較新頁的「承先」，舊頁不改；啟後由 `wiki.py lineage` 反推。
- source 頁的原始檔用相對連結（`[x.pdf](../../../raw/sources/x.pdf)`）。
- 專有名詞保留英文原文；一般敘述用中文。

## 5. Git 與版本控制

- 格式：`<type>(<scope>): <subject>`（由 `tools/wiki.py commit` 檢查並自動掃描密鑰 `redact.py`）。
- 不自動 push。
- 搬頁或改 domain 用 `tools/move_pages.py`（自動改連結、canvas 與帳本）。

## 6. 來源帳本與取代

- `tools/ledger.py` 管理 `wiki/meta/ledgers/source-ledger.json`（重複/變更偵測、到期日）。
- 來源被新版取代：`ledger.py supersede`；論點被取代：移到該頁「`## 已被取代的說法`」。
- 矛盾：兩頁設 `status: disputed`，並陳各方與證據。

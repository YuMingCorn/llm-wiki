---
name: wiki-lint
description: 檢查 wiki 健康狀況，產出報告與修復建議。使用者說「lint wiki」或 /wiki-lint 時使用。
---

# /wiki-lint

只做檢查與產出報告（寫進 `.llm-wiki/review/YYYY-MM-DD-lint.md`），未經使用者同意不改知識頁。

1. **機械檢查**
   - `uv run python -I tools/lint.py > .llm-wiki/lint-before.json`
   - `uv run python -I tools/wiki.py log-check` 與 `uv run python -I tools/wiki.py index-check`
   - `uv run python -I tools/questions.py report`（看哪些缺口值得補讀或補來源）
2. **重點語意檢查（由主對話直接做）**
   - 只看機械檢查標出的頁，以及 `changed_since_last_lint` 變動過的頁；不盲掃全庫。
   - 檢查：明顯矛盾／過時說法、缺連結的重要概念、主題歸屬遺漏、`alias_in_prose` 候選。
3. **報告與收尾**
   - 依 `assets/report.md` 寫報告，分清楚機械事實與語意建議。
   - `uv run python -I tools/wiki.py log lint "第 N 次"`（stdin 餵報告路徑）
   - `uv run python -I tools/wiki.py commit "docs(wiki): lint 第 N 次" wiki/log.md`（需要同步 `wiki/overview.md` 時一併加入）
   - 等使用者選定要修的項目後再批次修復，修完用 `lint.py --compare .llm-wiki/lint-before.json` 驗證。

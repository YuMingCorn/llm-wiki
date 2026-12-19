---
name: wiki-save
description: 把對話中有長期價值的綜合判斷存成 wiki 的 synthesis、comparison 或 query 頁。使用者說「存下來」「存進 wiki」「wiki-save」或 /wiki-save 時使用。
argument-hint: [要存的內容或短標題]
---

# /wiki-save $ARGUMENTS

規則見 `SCHEMA.md`。只寫 `wiki/`，不碰 `raw/`。

1. **判斷值不值得存**：重述單頁、純一次操作、或主要靠 wiki 以外知識的內容不存。
2. **選類型與位置**：
   - 並排比較：`wiki/<domain>/comparisons/a-vs-b.md`
   - 跨來源整合：`wiki/<domain>/synthesis/kebab-case.md`
   - 具體問答：`wiki/<domain>/queries/YYYY-MM-DD-短標題.md`
   - 已有同主題頁面時優先更新那頁。
3. **回頁面核對**：每個論點回 wiki 頁確認，跨頁推論標「推論：」，找不到依據的刪掉或標「待查證」。
4. **確認後寫入**：先給使用者看路徑、主題歸屬與草稿，同意後寫入並更新主題頁。
5. **收尾**：跑 `uv run python -I tools/lint.py` 修本次頁面問題，再 `uv run python -I tools/wiki.py commit "docs(wiki): save <短標題>" <路徑…>`（不寫 `wiki/log.md`）。

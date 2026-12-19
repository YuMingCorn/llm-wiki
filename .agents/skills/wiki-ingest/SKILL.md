---
name: wiki-ingest
description: 把 raw/sources/ 的新來源輕量匯入 wiki，預設優先產出給人讀的短導讀。使用者說「ingest …」或 /wiki-ingest 時使用。
argument-hint: <raw 路徑或網址>
---

# /wiki-ingest $ARGUMENTS

核心原則：**匯入（ingest）≠ 吸收**。預設以「讓你讀懂」為主，省下重型驗證與批次改寫的 token；只有你明確說要深度入庫或核對時，才做完整展開。

## 預設流程（輕量閱讀導向）

1. **檢查來源**
   - 網址先用 `tools/web_fetch.py` 抓成 Markdown（存到 `.llm-wiki/inbox/`，再確認搬進 `raw/sources/`）。
   - PDF 可先跑 `tools/doc.py check <raw>`（確認可抽文字）與 `tools/ledger.py check <raw>`（避免重複匯入）。
   - 執行 `tools/redact.py scan <raw>`；有疑似密鑰時不轉錄，改寫 `[REDACTED]`。
   - 不在 `PURPOSE.md` 範圍內時先提醒使用者。
2. **閱讀與給人看的短導讀（最重要）**
   - 讀完來源後，**先在對話裡給使用者一份好讀的短導讀**（約 1 螢幕）：
     - 這篇要解決什麼問題（1–2 句）
     - 3 個核心洞見（白話 + 為什麼重要）
     - 最值得親眼看的 1–2 張圖、公式或實驗表（附頁碼）
     - 它跟 wiki 裡哪幾頁接得上（或有什麼矛盾）
   - 停下來問使用者：要只存精簡 source 頁，還是這篇值得深度更新 concept 頁？
3. **寫入精簡 source 頁**
   - 依 `assets/source-page.md` 建立 `wiki/<domain>/sources/YYYY-作者或機構-短標題.md`（不重要的段落直接寫簡短或刪掉，不湊字數）。
   - frontmatter 填齊 `SCHEMA.md` §3 欄位；原始檔用相對連結。
   - 若有明確承先對象，填「承先」行（供 `lineage.py` 畫系譜）。
   - 將新頁加入對應主題頁；有填「承先」時跑 `uv run python -I tools/wiki.py lineage <主題>`。
4. **選配：深度入庫 / 核對（只有使用者要求時才做）**
   - 改寫或新增相關 concept／entity 頁（記得雙向連結）。
   - 若使用者要求「核對這篇」，主對話直接回原文逐條比對數字與引句。
5. **收尾**
   - `uv run python -I tools/ledger.py add-source <raw> <source 頁>`
   - `uv run python -I tools/lint.py`（只修本次頁面的違規）
   - `uv run python -I tools/wiki.py log ingest "<標題>"`（從 stdin 餵一行摘要）
   - `uv run python -I tools/wiki.py commit "docs(wiki): ingest <標題>" <改動路徑…>`
   - **結尾附上 1 題 30 秒檢查題**（選配，幫你確認真的吸收了核心概念）。

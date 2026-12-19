---
name: wiki-study
description: 純對話式學習：替主題整理精簡導讀、爭議與測驗，並支援補弱與間隔複習。使用者說「學習 …」「出題 …」「補弱 …」「複習」或 /wiki-study 時使用。
argument-hint: <領域或主題>
---

# /wiki-study $ARGUMENTS

純對話進行（不產生 HTML 網頁），目標是**幫你真的讀懂並記住**。資料只來自 wiki，必要時用 wiki 已有事實做「解說：」；缺口明講。

登記作答用：
`uv run python -I tools/learning.py record <主題頁> <題號或 next> <right|partial|wrong|skipped> <頁…> [--kind probe|check|review] [--note "<誤解>"]`

## 模式

1. **導讀與測驗（「學習 <主題>」）**
   - 讀主題頁與 `uv run python -I tools/learning.py status --topic <主題頁>`。
   - 挑出主題裡最核心的 3–5 個概念與關鍵爭議，用白話講清楚「是什麼、為什麼重要、具體例子」，並用 `wiki.py related` 標出前置與延伸關係。
   - 出 3–5 題短題（不附答案，由易到難；優先針對弱點頁換角度問）。停下來等使用者回答。
   - 回答後逐題給回饋與出處，並用 `learning.py record` 登記；寫進 `questions.py record`。
2. **補弱（「補弱 <主題>」）**
   - 跑 `uv run python -I tools/learning.py next --topic <主題頁>`，挑最前面的 1–2 個 concept／synthesis 頁。
   - 一次只問一步：先讓使用者預測因果 → 給附出處的短解說 → 再出一題檢查題，過了才往下（登記 `--kind check`）。
3. **複習（「複習」）**
   - 跑 `uv run python -I tools/learning.py due`，對今天到期的頁各問一題；回答後回饋並登記 `--kind review`。
4. **保存（選配）**
   - 只有使用者明確想把整理好的內容存成 wiki 頁時，才走 `/wiki-save`。

---
name: wiki-ingest
description: Ingest a new source from raw/sources/ or a URL into the wiki, starting with a short human-readable reading guide and an unslopped source page. Use when the user asks to ingest a source or invokes /wiki-ingest.
argument-hint: <raw path or URL>
---

# /wiki-ingest $ARGUMENTS

Ingestion is not comprehension. Prioritize a clear reading guide for the user first. Expand concept pages or run full line-by-line verification only when the user asks.

## Default workflow

1. **Validate the source**
   - For a URL, fetch it as Markdown with `tools/web_fetch.py` into `.llm-wiki/inbox/`, then confirm before moving it into `raw/sources/`.
   - For a PDF, run `tools/doc.py check <raw>` to verify text extraction and `tools/ledger.py check <raw>` to prevent duplicate ingestion.
   - Run `tools/redact.py scan <raw>`. Never transcribe suspected secrets; replace them with `[REDACTED]`.
   - Warn the user if the source falls outside `PURPOSE.md`.
2. **Read and present a short reading guide**
   - After reading the source, reply with a concise reading guide (about one screen) before writing any wiki page.
   - Cover four points in plain, direct prose with no filler or chatbot openers:
     - Problem solved (1–2 sentences).
     - Three core insights (what each means and why it matters).
     - One or two key figures, equations, or tables worth inspecting directly, with page numbers.
     - Connections or contradictions with existing wiki pages.
   - Stop and ask the user whether to save only the source page or also update related concept pages.
3. **Write the source page with an unslop pass**
   - Follow `assets/source-page.md` to create `wiki/<domain>/sources/YYYY-author-or-org-short-title.md`. Keep low-value sections short or omit them instead of padding.
   - Fill all required frontmatter fields per `SCHEMA.md` §3 and link the raw file with a relative path.
   - Add `**承先**：` lineage lines when clear predecessors exist so `tools/lineage.py` can build the research graph.
   - Run an **unslop pass** on all prose before saving:
     - Cut AI vocabulary, vague attributions, filler phrases, and "not just X, but Y" framing.
     - Remove redundant bold-label colons and mid-sentence connector colons. Use periods or commas instead.
     - Replace em dashes in prose with periods or commas, and spell out arrows (`→`) in prose.
     - Write one idea per sentence in active voice.
     - Strictly preserve frontmatter, section headings, numbers, page citations, markdown links, image embeds, LaTeX math, `推論：` prefixes, and `**承先**：` lineage syntax (`- 接續 ...：卡在 ... → ...`, `- 沿用 ...：本文沿用它的 ...`).
   - Add the new page to its topic page. If `**承先**：` was filled, run `uv run python -I tools/wiki.py lineage <topic>`.
4. **Optional deep integration and verification**
   - Only when requested by the user, update or create related concept or entity pages with bidirectional links.
   - When asked to verify a source, check numbers and quotes directly against the original file in the main conversation.
5. **Finalize**
   - `uv run python -I tools/ledger.py add-source <raw> <source-page>`
   - `uv run python -I tools/lint.py` (fix violations on the newly added or edited pages)
   - `uv run python -I tools/wiki.py log ingest "<title>"` (pipe a one-line summary via stdin)
   - `uv run python -I tools/wiki.py commit "docs(wiki): ingest <title>" <paths...>`
   - Optionally end with one 30-second comprehension check question.

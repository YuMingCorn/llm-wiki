---
name: wiki-save
description: Save durable multi-source synthesis, comparisons, or query answers from the conversation into the wiki. Use when the user asks to save findings to the wiki or invokes /wiki-save.
argument-hint: [content or short title]
---

# /wiki-save $ARGUMENTS

Follow `SCHEMA.md`. Write only under `wiki/` and never modify `raw/`.

1. **Check durability**
   - Do not save single-page restatements, one-off operations, or answers relying mostly on non-wiki knowledge.
2. **Select page type and path**
   - Side-by-side comparison: `wiki/<domain>/comparisons/a-vs-b.md`
   - Cross-source synthesis: `wiki/<domain>/synthesis/kebab-case.md`
   - Specific Q&A: `wiki/<domain>/queries/YYYY-MM-DD-short-title.md`
   - Prefer updating an existing page when one already covers the topic.
3. **Verify against wiki pages**
   - Check every claim against its wiki page. Label cross-page inferences with `推論：`. Delete unsupported claims or mark them `待查證`.
4. **Confirm before writing**
   - Show the target path, topic page placement, and draft to the user. Write the page and update the topic page only after approval.
5. **Finalize**
   - Run `uv run python -I tools/lint.py` and fix any issues on the written page.
   - Commit with `uv run python -I tools/wiki.py commit "docs(wiki): save <short-title>" <paths...>`. Do not add an entry to `wiki/log.md`.

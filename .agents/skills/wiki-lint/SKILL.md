---
name: wiki-lint
description: Audit wiki health, structural integrity, and prose quality (unslop), then write a report with prioritized fix suggestions. Use when the user asks to lint the wiki or invokes /wiki-lint.
---

# /wiki-lint

Audit only and write the report to `.llm-wiki/review/YYYY-MM-DD-lint.md`. Do not edit knowledge pages without user approval.

1. **Mechanical checks**
   - `uv run python -I tools/lint.py > .llm-wiki/lint-before.json`
   - `uv run python -I tools/wiki.py log-check` and `uv run python -I tools/wiki.py index-check`
   - `uv run python -I tools/questions.py report` to surface knowledge gaps and missing sources.
2. **Targeted semantic and unslop review**
   - Inspect only pages flagged by mechanical checks and pages listed under `changed_since_last_lint`. Do not sweep the entire repository blindly.
   - **Semantic checks**: spot contradictions, outdated claims, missing links to core concepts, unindexed topic memberships, and `alias_in_prose` candidates.
   - **Prose quality (unslop) checks**: flag AI writing tells on inspected pages, including redundant bold-label colons, mid-sentence connector colons, em dashes used as connectors, "not just X, but Y" phrasing, filler or vague attributions, prose arrows (`→`) outside `**承先**：` lineage lines, and overly long multi-clause sentences. Preserve `推論：` prefixes and `**承先**：` syntax when proposing rewrites.
3. **Report and close out**
   - Write the report using `assets/report.md`, separating mechanical facts, semantic suggestions, and prose quality (unslop) items.
   - `uv run python -I tools/wiki.py log lint "Pass N"` (pipe the report path via stdin)
   - `uv run python -I tools/wiki.py commit "docs(wiki): lint Pass N" wiki/log.md` (include `wiki/overview.md` if updated)
   - Wait for the user to select items to fix. After applying approved fixes, verify with `uv run python -I tools/lint.py --compare .llm-wiki/lint-before.json`.

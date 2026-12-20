---
name: wiki-study
description: Interactive conversational study for wiki topics, including guides, quizzes, targeted remediation, and spaced repetition review. Use when the user asks to study, quiz, remediate, review, or invokes /wiki-study.
argument-hint: <domain or topic>
---

# /wiki-study $ARGUMENTS

Run purely in conversation without generating HTML pages. Help the user understand and retain core concepts. Draw facts strictly from the wiki; label explanatory bridges built from wiki facts with `解說：`, and state gaps explicitly.

Record every answer with:
`uv run python -I tools/learning.py record <topic-page> <question-id-or-next> <right|partial|wrong|skipped> <pages...> [--kind probe|check|review] [--note "<misconception>"]`

## Modes

1. **Study guide and quiz**
   - Read the topic page and run `uv run python -I tools/learning.py status --topic <topic-page>`.
   - Select 3–5 core concepts and key debates. Explain what each is, why it matters, and give a concrete example. Use `tools/wiki.py related` to note prerequisites and follow-ups.
   - Ask 3–5 short questions ordered from easy to hard without giving answers. Prioritize weak pages from fresh angles, then wait for the user's reply.
   - Give cited feedback per question, log results with `tools/learning.py record`, and record gaps with `tools/questions.py record`.
2. **Targeted remediation**
   - Run `uv run python -I tools/learning.py next --topic <topic-page>` and pick the top 1–2 concept or synthesis pages.
   - Proceed one step at a time. Ask the user to predict a cause-and-effect outcome first, then give a short cited explanation, then ask one check question before moving on (record with `--kind check`).
3. **Spaced repetition review**
   - Run `uv run python -I tools/learning.py due` and ask one question per due page. Give feedback and log each result with `--kind review`.
4. **Optional saving**
   - Run `/wiki-save` only if the user explicitly asks to persist the session output as a wiki page.

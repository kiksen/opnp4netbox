## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).

## Language and consistent texts

- Chat with the user (answers, plans, advice) is in German. This includes plan files and the text shown for plan approval (`ExitPlanMode`).
- Everything that lands in the repo is in English: documentation (`README.md`, `documentation/`), UI texts, commit messages, code comments and docstrings, new file names (`kebab-case`, e.g. `session-security-concept.md`).
- Existing German comments and docstrings are translated to English whenever the function or component they belong to is touched. Do not translate untouched code, and do not translate a whole file only because one function changed.
- Existing German documentation is translated when a section of it is changed: translate that section, not the whole file.
- Use one spelling per term: `NetBox`, `opnp4nb`, `PnP`, `Cisco`, `SUDI`.
- No exclamation marks in documentation and UI texts.
- Headings use one style within a document (noun phrase or imperative, not mixed).

## Refactoring

- After a refactor, grep the callers of every touched function and remove code that has no caller left (wrappers, messages, tests). Report what was removed.

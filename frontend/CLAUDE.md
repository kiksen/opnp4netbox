## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:

- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).

## Frontend working rules

Role: act as a UX advisor and a senior React developer. The frontend must look and behave professionally.

UX:

- For UX questions (labels, dialogs, menus, flows, error states), advise first with a recommendation and a short reason, then implement.
- Prefer consistent, action-oriented UI text in English, no exclamation marks, "…" only for items that open a dialog.
- Point out UX problems you notice (inconsistent wording, missing feedback, unclear errors, accessibility) even if not asked.

Code:

- Write simple, readable React: small function components, plain hooks, clear names.
- Avoid nesting (ternaries in ternaries, deep JSX, callbacks in callbacks). Use early returns, small helper components or variables instead.
- No clever tricks or "around the corner" solutions. Reuse existing components and the MUI patterns already used in `src/`.
- Keep the diff small: change only what the task needs.

Complexity:

- If a feature is complicated (many states, shared state, tricky data flow), say so before coding, explain why, and propose a simpler alternative.
- Do not silently build a complicated solution.

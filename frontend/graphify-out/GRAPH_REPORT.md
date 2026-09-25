# Graph Report - frontend (2026-09-25)

## Corpus Check

- Corpus is ~20,602 words - fits in a single context window. You may not need a graph.

## Summary

- 342 nodes · 706 edges · 22 communities (13 shown, 9 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 5 edges (avg confidence: 0.79)
- Token cost: 0 input · 264,506 output

## Community Hubs (Navigation)

- App Users & Editor Toolbar
- Lint & Build Scripts Config
- Config Editor (CodeMirror)
- Device Action Dialogs & Menus
- App Shell & Auth Routing
- System Logs & Settings UI
- Device Work Views (Info/Log/Output)
- Frontend Dependencies List
- Dev Tooling Dependencies
- Device List & Site Views
- Vite/React Scaffold & Entry HTML
- Auth Config & API Client
- Prettier Formatting Config
- Git post-checkout Hook
- Git post-commit Hook
- Brand Logo Assets
- GitHub Icon Asset
- Entra ID Icon Asset
- NetBox Icon Asset
- React Icon Asset
- RTK Query API Hooks

## God Nodes (most connected - your core abstractions)

1. `@mui/material` - 55 edges
2. `react-redux` - 28 edges
3. `react` - 26 edges
4. `@mui/icons-material` - 17 edges
5. `ErrorMessage()` - 11 edges
6. `MutationSnackbar()` - 9 edges
7. `scripts` - 8 edges
8. `@azure/msal-react` - 8 edges
9. `Frontend README (React + Vite Template)` - 8 edges
10. `InfoMessage()` - 7 edges

## Surprising Connections (you probably didn't know these)

- `Joy UI BasicMenu Demo Entry HTML (index_original.html)` --conceptually_related_to--> `opnp4nb App Entry HTML (index.html)` [AMBIGUOUS]
  index_original.html → index.html
- `Vite` --conceptually_related_to--> `opnp4nb App Entry HTML (index.html)` [INFERRED]
  README.md → index.html
- `Vite` --conceptually_related_to--> `Joy UI BasicMenu Demo Entry HTML (index_original.html)` [INFERRED]
  README.md → index_original.html
- `OPNP-4-NETBOX App Logo` --semantically_similar_to--> `Responsive Logo` [INFERRED] [semantically similar]
  src/assets/logo.svg → src/assets/logo-responsive.svg
- `ConfigEditor()` --calls--> `cisco()` [EXTRACTED]
  src/components/AppConfigs/Editor/ConfigEditor.jsx → src/components/AppConfigs/Editor/ciscoLanguage.js

## Import Cycles

- None detected.

## Hyperedges (group relationships)

- **Vite + React HTML entry scaffold pattern** — frontend_readme_doc, frontend_index_entrypoint, frontend_index_original_entrypoint [INFERRED 0.75]

## Communities (22 total, 9 thin omitted)

### Community 0 - "App Users & Editor Toolbar"

Cohesion: 0.07
Nodes (33): @mui/icons-material, react, @reduxjs/toolkit, src_assets_microsoftentraid, EditorToolbar(), ElapsedTime(), DeleteUser(), EditUser() (+25 more)

### Community 1 - "Lint & Build Scripts Config"

Cohesion: 0.06
Nodes (37): lint-staged, *.{js,jsx}, *.{json,css,md}, name, private, scripts, build, dev (+29 more)

### Community 2 - "Config Editor (CodeMirror)"

Cohesion: 0.09
Nodes (25): @codemirror/language, @codemirror/view, @lezer/highlight, @uiw/react-codemirror, AppConfigs(), ConfigList(), ConfirmDiscardDialog(), NewConfigDialog() (+17 more)

### Community 3 - "Device Action Dialogs & Menus"

Cohesion: 0.12
Nodes (26): DefaultConfigDialog(), ImageUpgradeDialog(), MultiActionDialog(), OtherDialog(), options, MultiMenuBar(), options, DEFAULT_CONFIG (+18 more)

### Community 4 - "App Shell & Auth Routing"

Cohesion: 0.11
Nodes (20): ref_assets_github_invertocat_black_svg_react, ref_assets_logo_responsive_svg_react, @azure/msal-react, @fontsource/roboto, react-dom, react-router-dom, App(), AppLogs() (+12 more)

### Community 5 - "System Logs & Settings UI"

Cohesion: 0.14
Nodes (15): @mui/material, SystemLogEntry(), SystemLogList(), AppSettings(), DeviceTypes(), FindButton(), FullConfig(), SyncButton() (+7 more)

### Community 6 - "Device Work Views (Info/Log/Output)"

Cohesion: 0.13
Nodes (15): ref_prop_types, react-redux, Infosview(), dateMaker(), Logview(), dateMaker(), Outputview(), LABELS (+7 more)

### Community 7 - "Frontend Dependencies List"

Cohesion: 0.11
Nodes (19): dependencies, @azure/msal-browser, @azure/msal-react, @codemirror/language, @codemirror/state, @codemirror/view, @emotion/react, @emotion/styled (+11 more)

### Community 8 - "Dev Tooling Dependencies"

Cohesion: 0.11
Nodes (19): devDependencies, eslint, eslint-config-prettier, @eslint/js, eslint-plugin-jsx-a11y, eslint-plugin-react, eslint-plugin-react-hooks, eslint-plugin-react-refresh (+11 more)

### Community 9 - "Device List & Site Views"

Cohesion: 0.17
Nodes (13): AppDevices(), descendingComparator(), DeviceList(), getComparator(), headCells, LongMenu(), onlyXL, ShowDevice() (+5 more)

### Community 10 - "Vite/React Scaffold & Entry HTML"

Cohesion: 0.14
Nodes (16): opnp4nb App Entry HTML (index.html), Joy UI BasicMenu Demo Entry HTML (index_original.html), Joy UI (MUI), Material Design (fonts and icons), Retro Terminal Font Theme (Share Tech Mono, Orbitron, VT323), Babel, create-vite template-react-ts, Frontend README (React + Vite Template) (+8 more)

### Community 11 - "Auth Config & API Client"

Cohesion: 0.30
Nodes (11): @azure/msal-browser, DownloadLogs(), splitDateTime(), apiUrl, login_options, loginRequest, msalConfig, msalInstance (+3 more)

### Community 12 - "Prettier Formatting Config"

Cohesion: 0.20
Nodes (9): arrowParens, bracketSpacing, endOfLine, printWidth, semi, singleQuote, tabWidth, trailingComma (+1 more)

## Ambiguous Edges - Review These

- `opnp4nb App Entry HTML (index.html)` → `Joy UI BasicMenu Demo Entry HTML (index_original.html)` [AMBIGUOUS]
  index_original.html · relation: conceptually_related_to

## Knowledge Gaps

- **96 isolated node(s):** `semi`, `singleQuote`, `trailingComma`, `printWidth`, `tabWidth` (+91 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 140 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions

_Questions this graph is uniquely positioned to answer:_

- **What is the exact relationship between `opnp4nb App Entry HTML (index.html)` and `Joy UI BasicMenu Demo Entry HTML (index_original.html)`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **Why does `@mui/material` connect `System Logs & Settings UI` to `App Users & Editor Toolbar`, `Lint & Build Scripts Config`, `Config Editor (CodeMirror)`, `Device Action Dialogs & Menus`, `App Shell & Auth Routing`, `Device Work Views (Info/Log/Output)`, `Device List & Site Views`, `Auth Config & API Client`?**
  _High betweenness centrality (0.273) - this node is a cross-community bridge._
- **Why does `react-redux` connect `Device Work Views (Info/Log/Output)` to `App Users & Editor Toolbar`, `Lint & Build Scripts Config`, `Config Editor (CodeMirror)`, `Device Action Dialogs & Menus`, `App Shell & Auth Routing`, `System Logs & Settings UI`, `Device List & Site Views`, `Auth Config & API Client`?**
  _High betweenness centrality (0.093) - this node is a cross-community bridge._
- **Why does `dependencies` connect `Frontend Dependencies List` to `Lint & Build Scripts Config`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **What connects `semi`, `singleQuote`, `trailingComma` to the rest of the system?**
  _96 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `App Users & Editor Toolbar` be split into smaller, more focused modules?**
  _Cohesion score 0.07183673469387755 - nodes in this community are weakly interconnected._
- **Should `Lint & Build Scripts Config` be split into smaller, more focused modules?**
  _Cohesion score 0.06282051282051282 - nodes in this community are weakly interconnected._

# Graph Report - frontend  (2026-11-20)

## Corpus Check
- 90 files · ~24,859 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 4)

## Summary
- 398 nodes · 829 edges · 25 communities (13 shown, 12 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 5 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4a3143b2`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- @mui/material
- package.json
- ConfigEditor.jsx
- Menu.jsx
- App.jsx
- @mui/icons-material
- Workplace.jsx
- dependencies
- devDependencies
- Infosview.jsx
- Frontend README (React + Vite Template)
- apiSlice.jsx
- .prettierrc.json
- post-checkout
- post-commit
- OPNP-4-NETBOX App Logo
- GitHub Invertocat Logo (Icon Asset)
- Microsoft Entra ID Logo
- NetBox Logo
- React Logo
- CLAUDE.md
- {
  useGetSitesQuery,
  useUpdateSiteSyncMutation,
  useGetDevicesQuery,
  useDeleteDeviceMutation,
  useDeleteDevicesMutation,
  useGetFlowsQuery,
  useGetStackPrioPreviewQuery,
  useSetDeviceFlowMutation,
  useSetDevicesFlowMutation,
  useResetDeviceFlowMutation,
  useUpdateDeviceFixMutation,
  useGetDeviceLogsQuery,
  useGetExecResultsQuery,
  useGetDeviceTypesQuery,
  useGetDeviceTypeQuery,
  useSyncDeviceTypesMutation,
  useGetNetboxConfigQuery,
  useGetInfoConfigQuery,
  useGetUsersQuery,
  useGetUserQuery,
  useGetMeQuery,
  useGetEntraGroupsQuery,
  useGetEntraUsersQuery,
  useCreateEntraUserMutation,
  useDeleteUserMutation,
  useGetUserRolesQuery,
  useUpdateUserSiteMutation,
  useDeleteUserSiteMutation,
  useUpdateUserRoleMutation,
  useGetSystemLogsQuery,
  useGetSystemLogFilesQuery,
  useUpdateLoginMutation,
  useResetPasswordMutation,
  useCreateUserMutation,
  useGetConfigsQuery,
  useGetConfigQuery,
  useCreateConfigMutation,
  useUpdateConfigMutation,
  useDeleteConfigMutation,
  useGetTrustedCasQuery,
  useCreateTrustedCasMutation,
  useGetPnpIpFilterQuery,
}
- src_store_slices_apislice_usesetdevicesworkmutation
- src_store_slices_apislice_usesetdeviceworkmutation

## God Nodes (most connected - your core abstractions)
1. `@mui/material` - 65 edges
2. `react` - 29 edges
3. `react-redux` - 29 edges
4. `@mui/icons-material` - 22 edges
5. `ErrorMessage()` - 13 edges
6. `@azure/msal-react` - 9 edges
7. `InfoMessage()` - 9 edges
8. `MutationSnackbar()` - 9 edges
9. `scripts` - 8 edges
10. `Frontend README (React + Vite Template)` - 8 edges

## Surprising Connections (you probably didn't know these)
- `Joy UI BasicMenu Demo Entry HTML (index_original.html)` --conceptually_related_to--> `opnp4nb App Entry HTML (index.html)`  [AMBIGUOUS]
  index_original.html → index.html
- `Vite` --conceptually_related_to--> `opnp4nb App Entry HTML (index.html)`  [INFERRED]
  README.md → index.html
- `Vite` --conceptually_related_to--> `Joy UI BasicMenu Demo Entry HTML (index_original.html)`  [INFERRED]
  README.md → index_original.html
- `OPNP-4-NETBOX App Logo` --semantically_similar_to--> `Responsive Logo`  [INFERRED] [semantically similar]
  src/assets/logo.svg → src/assets/logo-responsive.svg
- `DownloadLogs()` --calls--> `getAuthToken()`  [EXTRACTED]
  src/components/AppLogs/DownloadLogs.jsx → src/auth/authToken.js

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Vite + React HTML entry scaffold pattern** — frontend_readme_doc, frontend_index_entrypoint, frontend_index_original_entrypoint [INFERRED 0.75]

## Communities (25 total, 12 thin omitted)

### Community 0 - "@mui/material"
Cohesion: 0.06
Nodes (49): @mui/material, react, react-redux, src_assets_microsoftentraid, ConfirmDiscardDialog(), NewConfigDialog(), ShowConfig(), AppLogs() (+41 more)

### Community 1 - "package.json"
Cohesion: 0.06
Nodes (37): lint-staged, *.{js,jsx}, *.{json,css,md}, name, private, scripts, build, dev (+29 more)

### Community 2 - "ConfigEditor.jsx"
Cohesion: 0.10
Nodes (25): @codemirror/language, @codemirror/view, @lezer/highlight, @uiw/react-codemirror, AppConfigs(), ConfigList(), ATOMS, cisco() (+17 more)

### Community 3 - "Menu.jsx"
Cohesion: 0.08
Nodes (31): descendingComparator(), DeviceList(), getComparator(), headCells, ImageUpgradeDialog(), MultiActionDialog(), OtherDialog(), StackPrioDialog() (+23 more)

### Community 4 - "App.jsx"
Cohesion: 0.08
Nodes (28): ref_assets_github_invertocat_black_svg_react, ref_assets_logo_responsive_svg_react, @azure/msal-react, @fontsource/roboto, react-dom, react-router-dom, @reduxjs/toolkit, App() (+20 more)

### Community 5 - "@mui/icons-material"
Cohesion: 0.12
Nodes (17): @mui/icons-material, EditorToolbar(), AppSettings(), DeviceTypes(), FindButton(), FullConfig(), IpFilter(), toYaml() (+9 more)

### Community 6 - "Workplace.jsx"
Cohesion: 0.09
Nodes (19): ref_prop_types, AppDevices(), loadLastSiteId(), saveLastSiteId(), SiteSelect(), ElapsedTime(), dateMaker(), Logview() (+11 more)

### Community 7 - "dependencies"
Cohesion: 0.11
Nodes (19): dependencies, @azure/msal-browser, @azure/msal-react, @codemirror/language, @codemirror/state, @codemirror/view, @emotion/react, @emotion/styled (+11 more)

### Community 8 - "devDependencies"
Cohesion: 0.11
Nodes (19): devDependencies, eslint, eslint-config-prettier, @eslint/js, eslint-plugin-jsx-a11y, eslint-plugin-react, eslint-plugin-react-hooks, eslint-plugin-react-refresh (+11 more)

### Community 9 - "Infosview.jsx"
Cohesion: 0.26
Nodes (7): VersionStatus(), formatServer(), isSecure(), Infosview(), ProfileInfoBox(), StackInfoBox(), TlsBox()

### Community 10 - "Frontend README (React + Vite Template)"
Cohesion: 0.14
Nodes (16): opnp4nb App Entry HTML (index.html), Joy UI BasicMenu Demo Entry HTML (index_original.html), Joy UI (MUI), Material Design (fonts and icons), Retro Terminal Font Theme (Share Tech Mono, Orbitron, VT323), Babel, create-vite template-react-ts, Frontend README (React + Vite Template) (+8 more)

### Community 11 - "apiSlice.jsx"
Cohesion: 0.22
Nodes (16): @azure/msal-browser, clearEntraSession(), getAuthToken(), DownloadLogs(), splitDateTime(), apiUrl, login_options, loginRequest (+8 more)

### Community 12 - ".prettierrc.json"
Cohesion: 0.20
Nodes (9): arrowParens, bracketSpacing, endOfLine, printWidth, semi, singleQuote, tabWidth, trailingComma (+1 more)

## Ambiguous Edges - Review These
- `opnp4nb App Entry HTML (index.html)` → `Joy UI BasicMenu Demo Entry HTML (index_original.html)`  [AMBIGUOUS]
  index_original.html · relation: conceptually_related_to

## Knowledge Gaps
- **102 isolated node(s):** `semi`, `singleQuote`, `trailingComma`, `printWidth`, `tabWidth` (+97 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 161 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What is the exact relationship between `opnp4nb App Entry HTML (index.html)` and `Joy UI BasicMenu Demo Entry HTML (index_original.html)`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **Why does `@mui/material` connect `@mui/material` to `package.json`, `ConfigEditor.jsx`, `Menu.jsx`, `App.jsx`, `@mui/icons-material`, `Workplace.jsx`, `Infosview.jsx`, `apiSlice.jsx`?**
  _High betweenness centrality (0.298) - this node is a cross-community bridge._
- **Why does `dependencies` connect `dependencies` to `package.json`?**
  _High betweenness centrality (0.079) - this node is a cross-community bridge._
- **Why does `devDependencies` connect `devDependencies` to `package.json`?**
  _High betweenness centrality (0.079) - this node is a cross-community bridge._
- **What connects `semi`, `singleQuote`, `trailingComma` to the rest of the system?**
  _102 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `@mui/material` be split into smaller, more focused modules?**
  _Cohesion score 0.061458718992965566 - nodes in this community are weakly interconnected._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.06282051282051282 - nodes in this community are weakly interconnected._
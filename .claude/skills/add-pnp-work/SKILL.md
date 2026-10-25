---
name: add-pnp-work
description: Checklist for adding a new PnpWork constant (e.g. GET_RUNNING) to the PnP work-dispatch pipeline in opnp4netbox - lists every file/function to update across backend (constants, pydantic models, work rendering, response handlers, device_log, seed_defaults, alembic) and frontend. Use when introducing a new PnpWork work type.
---

# Neuen `PnpWork`-Typ einführen

Checkliste, welche Stellen im Code beim Hinzufügen eines neuen `PnpWork`-Werts
(z.B. `GET_RUNNING`, `WRITE_MEM`) angefasst werden müssen. Basiert auf dem
realen Ablauf, wie `WRITE_MEM`/`GET_RUNNING` eingeführt wurden
(Commits `e7725ec`, `f12bd84`, `751cfc0`).

## Backend

1. **`backend/opnp4nb/constants.py`** — Wert zu `class PnpWork(StrEnum)` hinzufügen.
   Falls der Work auch auf Geräten laufen soll, die noch nicht in NetBox
   bekannt sind: zusätzlich in `PnpWorkWithoutNetbox` aufnehmen.
2. **`backend/opnp4nb/models/pydantic_models.py`** — `WorkXxxParameter`-Klasse
   (`work: Literal[C.PnpWork.XXX]`) anlegen und in die `WorkParameters`-Union
   (discriminated union) aufnehmen.
3. **`backend/opnp4nb/pnp/work_rendering.py`** —
   - `render_xxx(ctx)`-Funktion schreiben (baut `jinja_data`, ruft
     `render_jinja_template` auf).
   - Template-Mapping in `render_jinja_template` ergänzen (bestehendes
     `exec.xml` wiederverwenden oder neues Template unter
     `backend/opnp4nb/templates/` anlegen).
   - Dispatch-Dict in `render_work` um `C.PnpWork.XXX: render_xxx` erweitern.
4. **`backend/opnp4nb/pnp/work_response_handler.py`** — Antwort-Pfad festlegen:
   entweder neuer `elif`-Zweig in einem bestehenden Handler (z.B. `handle_exec`
   für `cli-exec`-URN), oder neuer `handle_xxx` + Eintrag in
   `URN_WORK_RESPONSE_HANDLERS` bei neuer Response-URN.
5. **`backend/opnp4nb/models/pnp_models.py`** — nur falls neue Response-URN:
   neues `PnpXxxResponse`-Modell (analog `PnpExecResponse`).
6. **`backend/opnp4nb/crud/device_log.py`** — Eintrag `C.PnpWork.XXX: D.DeviceLog(...)`
   in `log_set_work_factory`.
7. **`backend/opnp4nb/messages.py`** — passende `MSG.DEVICE.LOG_XXX`-Meldung.
8. **`backend/opnp4nb/models/flow_models.py`** (`FlowName` + `FLOWS`) — Flow mit dem
   **gleichen Namen** wie der Work anlegen (`FlowName.XXX` und
   `FLOWS[FlowName.XXX] = FlowDef(...)`, bei einem Ein-Schritt-Flow mit `steps=(PnpWork.XXX,)`).
   `min_role` legt fest, ab welcher Rolle (`ROLE_HIERARCHY`) ein User den Flow
   starten darf; `None` = nur das System startet ihn. Ohne diesen Schritt kann
   kein User den Work auslösen (es gibt keinen Flow dafür).
   Die Standard-Parameter des Steps stehen in `DEFAULT_FLOW_PARAMS` (`crud/flow.py`).
9. **`backend/alembic/versions/`** — Migration erzeugen, falls neue
   DB-Spalten/Tabellen nötig sind (z.B. wie bei `ExecResult`).
10. **`backend/tests/`** — Testfälle ergänzen (`test_base_db.py`,
    `test_device_db.py`, `test_device_api.py`). Für `WRITE_MEM`/`GET_RUNNING`
    existiert aktuell noch keine Abdeckung — als Vorlage eher generische
    `PnpWork`-Fixtures dort ansehen.

## Frontend

11. **`frontend/src/constants.js`** — Konstante exportieren und zu
    `WORKS_LIST` hinzufügen.
12. **`frontend/src/components/AppDevices/Devices/Menu.jsx`** — Eintrag in
    `options`, Import der Konstante, ggf. Aufnahme in die
    Dialog-Trigger-Bedingung.
13. **`frontend/src/components/AppDevices/Devices/dialog_other.jsx`** —
    `else if (clicked_option === XXX)`-Zweig mit Titel/Beschreibung.
14. **`frontend/src/components/AppDevices/Devices/ShowDevice.jsx`** —
    `case "XXX":` im Status-Label-`switch`.

## Berechtigungen

`backend/opnp4nb/crud/base.py::require_flow` liest `FLOWS[flow].min_role` aus
`models/flow_models.py`. Es gibt keine `Work`-Tabelle und kein Seeding mehr; ein Codeschritt
ist nur das `FlowDef` aus Schritt 8.

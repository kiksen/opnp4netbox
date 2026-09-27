# opnp4netbox Backend — Rollen & Permissions

## Rollen-Hierarchie

(`opnp4nb/constants.py:76-94`, `ROLE_HIERARCHY`, höchste Privilegien zuerst — `NoPermission` ist ausgeschlossen und erfüllt nie eine Prüfung)

| Rang | Rolle |
|---|---|
| 1 | Admin |
| 2 | NetboxConfig |
| 3 | DefaultConfig |
| 4 | Updater |
| 5 | Reloader |
| — | NoPermission (außerhalb der Hierarchie, immer verweigert) |

## Rolle → PnP-Work-Permissions

(seeded in `opnp4nb/database.py:120-232`, `seed_defaults()`, über die `work_role`-Join-Tabelle)

| Rolle | DEFAULT_CONFIG | NETBOX_CONFIG | IMAGE | RELOAD | DEVICEINFO | EXEC | TOPOLOGY | GET_RUNNING | WRITE_MEM |
|---|---|---|---|---|---|---|---|---|---|
| Admin | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| NetboxConfig | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| DefaultConfig | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Updater | ❌ | ❌ | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ✅ |
| Reloader | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ | ✅ | ❌ | ✅ |
| NoPermission | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |

# opnp4netbox – Backend

FastAPI-Backend, das OpenID-Connect-Tokens (Keycloak) validiert und User-Site-Zuordnungen in einer lokalen SQLite-Datenbank verwaltet.

---

## Manager CLI

Der `manager` ist ein lokales CLI-Tool zum Verwalten von User-Site-Zuordnungen **ohne REST-API** – direkt auf der Datenbank.

### Befehle

```
manager show
```
Zeigt alle User als Rich-Tabelle (ID, Name, E-Mail, Typ, Rolle, Sites, Last Seen).

```
manager sites
```
Zeigt alle Sites als Rich-Tabelle (ID, Slug, Name, Display, Description).

```
manager change <email> add|remove <site>
```
Fügt einem User eine Site hinzu oder entfernt sie.

**Beispiele:**
```bash
manager show
manager sites
manager change alice@example.com add site-berlin
manager change alice@example.com remove site-berlin
```

---

### Variante A – projektlokal (kein Install nötig)

Im `backend/`-Verzeichnis:

```bash
uv run manager show
uv run manager change alice@example.com add site-berlin
```

---

### Variante B – global installiert (kürzeste Variante)

Einmalig installieren:

```bash
uv tool install --editable /path/to/backend
```

Danach ist `manager` von überall direkt aufrufbar:

```bash
manager show
manager change alice@example.com add site-berlin
```

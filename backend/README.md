# opnp4netbox – Backend

FastAPI-Backend, das OpenID-Connect-Tokens (Keycloak) validiert und User-Site-Zuordnungen in einer lokalen SQLite-Datenbank verwaltet.

## Entwicklungs-Skripte

Im `backend/`-Verzeichnis stehen drei Hilfsskripte bereit:

```bash
./run.sh        # Startet den FastAPI-Entwicklungsserver (0.0.0.0, alle Interfaces)
./lint.sh       # Prüft den Code mit ruff check (Linting)
./format.sh     # Formatiert den Code mit ruff format
```

Zusätzliche Argumente werden an den jeweiligen Befehl weitergereicht, z. B.:
```bash
./lint.sh --fix
```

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

---

## Datenbank-Migrationen (Alembic)

Schemaänderungen werden mit [Alembic](https://alembic.sqlalchemy.org/) versioniert. Die App legt das Schema **nicht mehr** automatisch beim Start an (`Base.metadata.create_all` lief früher bei jedem App-Start) – stattdessen werden Migrationen explizit ausgeführt. Im Docker-Image passiert das automatisch über `docker-entrypoint.sh` (führt `alembic upgrade head` vor dem App-Start aus).

### Einmaliger Schritt für bereits bestehende Datenbanken

Wenn deine Datenbank vor der Einführung von Alembic entstanden ist (z. B. eine lokale `.db`-Datei oder eine laufende Instanz), führe **einmalig** aus:

```bash
uv run alembic stamp head
```

Das markiert die Datenbank als "bereits auf dem aktuellen Stand", ohne DDL auszuführen. Für **neue** Installationen (frische Datenbank) einfach normal `alembic upgrade head` ausführen (siehe unten).

### Workflow bei Modelländerungen

1. Modell in `opnp4nb/models/database_models.py` ändern.
2. Migration generieren lassen:
   ```bash
   uv run alembic revision --autogenerate -m "kurze beschreibung"
   ```
3. **Generierte Datei in `alembic/versions/` prüfen**, bevor du sie anwendest – Autogenerate erkennt z. B. Spaltenumbenennungen nicht zuverlässig (erzeugt `drop_column`+`add_column` statt `alter_column(new_column_name=...)`, was Daten verlieren würde) und Typänderungen unter SQLite nur eingeschränkt.
4. Lokal anwenden:
   ```bash
   uv run alembic upgrade head
   ```
5. Migrationsdatei zusammen mit der Modelländerung committen.

Weitere nützliche Befehle: `uv run alembic current` (aktueller Stand), `uv run alembic history` (alle Migrationen).

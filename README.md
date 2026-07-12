# opnp4netbox - open Plug & Play for [Netbox](https://github.com/netbox-community/netbox)!

opnp4netbox is an implementation of the [Cisco PnP protocol](https://developer.cisco.com/site/open-plug-n-play/learn/learn-open-pnp-protocol/).
It offeres zero touch deployment of IOS/IOS-XE routers and switches.

❓ **Why netbox and opnp4netbox?**

If you are a netbox user and Cisco administrator you might wand a way to create new devices in netbox automatically and deploy netbox rendered configurations directly from netbox to your device!

🌁 opnp4netbox closes this gap!


🚀 **Features:**

* deploy zero touch initial configuration 
* deploy netbox rendered configuration
* update firmeware
* automatically create new devices in netbox 
* assign devices to the correct netbox site automatically
* local and entra ID authentication
* see cdp/lldp information in the web-ui





## Docker


### Build

```bash
docker build -t opnp4netbox .
```

### Deployment-Varianten

Vorgefertigte Compose-Konfigurationen liegen unter `deploy/`:

| Variante | Pfad | Beschreibung |
|---|---|---|
| Einfach | `deploy/simple/` | App direkt auf Port 8000, SQLite-Volume |
| Mit Caddy | `deploy/caddy/` | App + Caddy als TLS-Reverse-Proxy (Cisco PnP) |
| Entwicklung | `deploy/dev/` | Backend mit `--reload`, Frontend via Vite Dev Server |

```bash
# Einfacher Betrieb
docker compose -f deploy/simple/docker-compose.yml up -d

# Mit Caddy (TLS) – Zertifikate vorher in deploy/caddy/certs/ ablegen
docker compose -f deploy/caddy/docker-compose.yml up -d

# Entwicklung (Hot-Reload)
docker compose -f deploy/dev/docker-compose.yml up
```

Die App ist im Basis-Setup unter [http://localhost:8000](http://localhost:8000) erreichbar.
API-Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Umgebungsvariablen

Werden zur Laufzeit über die `.env`-Datei eingebunden (nicht im Image enthalten).
Vorlage: `backend/opnp4nb/.env`

### TLS mit Caddy (Cisco PnP)

Für das Caddy-Setup Zertifikat und Key nach `deploy/caddy/certs/` kopieren
(`server.crt` und `server.key`) und die IP/den Hostnamen in `deploy/caddy/Caddyfile`
anpassen. Anleitung zur Zertifikatserstellung: `documentation/caddy-cisco-pnp-setup.md`.

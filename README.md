# opnp4netbox - open Plug & Play for [Netbox](https://github.com/netbox-community/netbox)!

opnp4netbox is an implementation of the [Cisco PnP protocol](https://developer.cisco.com/site/open-plug-n-play/learn/learn-open-pnp-protocol/).
It offeres zero touch deployment of IOS/IOS-XE routers and switches.

❓ **Why netbox and opnp4netbox?**

If you are a netbox user and Cisco administrator you might need a way to create new devices in netbox automatically and deploy netbox rendered configurations directly from netbox to your device!

🌁 opnp4netbox closes this gap!

🚀 **Features:**

* deploy zero touch initial configuration 
* deploy netbox rendered configuration
* update firmeware
* automatically create new devices in netbox 
* assign devices to the correct netbox site automatically
* local and entra ID authentication
* see topology (cdp/lldp) information in the web-ui

For deployment you need a database (mysql or postgres) and one docker container. You could run opnp4netbox without netbox but you can only deploy the default configuration file.

# How does PnP work?

PnP is a polling model. The device polls opnp4netbox regularly. 
The device polls the pnp server (in this case opnp4netbox) regularly and asks for new work. If there is no work the server sends "bye". If there is work it will send the next task. 

![pnpflow](./documentation/images/pnp_protocol_message_flow.svg)


## What do I need to configure on the Cisco site?

This is archived by the pnp profile configuration on the ios/ios-xe device. 

```
pnp profile laptop
 transport http ipv4 <your ip> port 8000
 reconnect 30```

The configuration can also be deployed via DHCP option 43. 


## Docker

Docker is the most easy way to test opnp4netbox

### Build the container!

```bash

git clone https://github.com/kiksen/opnp4netbox.git

docker build -t opnp4netbox:latest .
```

This will put together a container which includes everything you need to start! It will use sqlite as internal database.

Run the container:

```
docker compose up
```
The container will listen on 0.0.0.0 port 8000. 

Open your Browser and go to http://localhost:8000

Username: admin
Password: admin


## Permissions

## Rollen-Hierarchie

(`ROLE_HIERARCHY`, höchste Privilegien zuerst — `NoPermission` ist ausgeschlossen und erfüllt nie eine Prüfung)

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

## Users ##

Users can only be changed by role Admin


## Configuration

### Variables

The complete configuration is done via environment varialbesn e.g. via .env file. Find an example .env.example in backend/opnp4nb/.

#### ENDPOINT_URL and REDIRECT_URL

```
ENDPOINT_URL=http://localhost:8000
REDIRECT_URL=http://localhost:8000
```

ENDPOINT_URL is the URL you will type in your browser to access opnp4netbox. In this case it is http://localhost:8000, but it could be http://10.1.1.1:8000 or http://opnp.local:8000 if you set up DNS.

The redirect URL is only needed for entra ID authentication. Usually it is the same as the ENDPOINT_URL. Only during local development when running "npm run dev" it needs to change.

### Database 


```
DATABASE_DIALECT=<mysql|sqlite|postgres> (postgres is not tested yet)
DATABASE_NAME=<name of your database e.g. opnp4nb>
DATABASE_HOST=<hostname or ip address of your database>
DATABASE_PORT=3306
DATABASE_USER=<username>
DATABASE_PASSWORD=<password>
```
Replace user and password with your MySql crendentials an databasename with the database you created for opnp4netbox. There are better ways to store credentials for docker, but to get a quick start we leave it like this.

SqlAlchemy supports postgres as well which can be probably easily added, but for now only MySql is tested.


### Netbox

Netbox has different tasks when working together with opnp4netbox.
* new devices are created automatically in netbox
    * if a stack connects, all devices are created and a VC is created
* a new device is assigned to the correct netbox site

Requirements:
* prefixed need a site assigned (scope)
* all device types need to be present in netbox
* serial numbers need to be well-maintaned

#### Connecting netbox
Create an API token which can write devices and you are good to go.
```
NETBOX__ENDPOINT=http://localhost:9000
NETBOX__TOKEN=REMOVED_SECRET_3```

#### Site determination

Each device that connects to opnp4nb uses an IP address. This IP address is looked up in netbox to determine to which site the device belongs.

How it works:

1. opnp4nb queries netbox's prefixes for the prefix that contains the device's IP address, optionally narrowed down by `NETBOX__PREFIX_API_FILTER`.
2. The matching prefix must have a **site** assigned as its scope. If it doesn't (e.g. it's scoped to a region instead), the lookup is treated as failed.
3. If exactly one matching prefix is found, its site is used for the new device.
4. If netbox is unreachable, no prefix matches at all, or the matching prefix has no site scope, opnp4nb falls back to `NETBOX__DEFAULT_SITE_SLUG`.
5. If more than one prefix matches, opnp4nb does **not** raise an error — it silently uses the last prefix netbox returns. This is why the filter should be narrowed down enough to be unambiguous; don't rely on picking the "right" one out of several matches.
6. If no site could be determined this way **and** no `NETBOX__DEFAULT_SITE_SLUG` is configured, device creation fails hard (no device is created/updated).
7. Whichever site slug is used (looked up or default), it must already exist as a Site in opnp4netbox's own database — i.e. it must have been synced/created from netbox beforehand.
8. For stacks: site determination only happens once per device, based on the IP address the stack connects with. All stack members are then created in that same site — there is no per-member lookup.

```
NETBOX__PREFIX_API_FILTER={} 
e.g. NETBOX__PREFIX_API_FILTER={"role": "network-management"}

NETBOX__DEFAULT_SITE_SLUG=dahn
```

* `NETBOX__PREFIX_API_FILTER` (default `{}`): JSON object passed as an additional filter when looking up prefixes, on top of the IP match. Use it to narrow down the result to a single, unambiguous prefix (e.g. by role, tenant, etc.).
* `NETBOX__DEFAULT_SITE_SLUG` (default `dahn`): fallback site slug used whenever the IP lookup doesn't resolve to exactly one site-scoped prefix. Leave it empty to make an unresolved lookup a hard failure instead of falling back.



### Entry-ID app registration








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

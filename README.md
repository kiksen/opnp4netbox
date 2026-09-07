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

opnp support different roles:

* no_permission  -> no permissions
* reloader       -> reload a device
* upgrade        -> reload and update a device
* default config -> reload, update and load the default configuration
* netbox config  -> reload, update, load default config and load netbox configuration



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

Each device connects to opnp4nb uses an ip-address. This IP address is looked up in netbox to determin to which site the device belongs. If you search for the IP in the netbox search box you need to get exactly *one* prefix back. If you don't get anything back or more than one prefix opnp4nb will assign the new device to the default site.



```
NETBOX__PREFIX_API_FILTER={} 
e.g. NETBOX__PREFIX_API_FILTER={"role": "network-management"}

NETBOX__DEFAULT_SITE_SLUG=dahn
```


# JSON object passed as filter when looking up prefixes to determine the site. This should narrow down the returned ammount of prefixes.
# This result must be unambiguously

#### Site determination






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

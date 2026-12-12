<p align="center">
  <img src="documentation/images/banner.svg" alt="opnp4netbox - open Plug and Play for NetBox" width="100%">
</p>

<p align="center">
  <a href="https://developer.cisco.com/site/open-plug-n-play/learn/learn-open-pnp-protocol/"><img alt="Cisco PnP" src="https://img.shields.io/badge/Cisco-PnP-1BA0D7?style=for-the-badge&logo=cisco&logoColor=white"></a>
  <a href="https://github.com/netbox-community/netbox"><img alt="NetBox" src="https://img.shields.io/badge/NetBox-integration-F2A900?style=for-the-badge"></a>
  <a href="https://fastapi.tiangolo.com/"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-backend-009688?style=for-the-badge&logo=fastapi&logoColor=white"></a>
  <a href="https://react.dev/"><img alt="React" src="https://img.shields.io/badge/React-frontend-20232A?style=for-the-badge&logo=react&logoColor=61DAFB"></a>
  <a href="https://www.python.org/"><img alt="Python 3.14" src="https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white"></a>
  <a href="https://www.docker.com/"><img alt="Docker" src="https://img.shields.io/badge/Docker-ready-2496ED?style=for-the-badge&logo=docker&logoColor=white"></a>
</p>

<p align="center">
  <a href="#what-can-opnp4netbox-do">Features</a> &nbsp;·&nbsp;
  <a href="#docker">Docker</a> &nbsp;·&nbsp;
  <a href="#what-do-i-need-to-configure-on-the-cisco-side">Cisco setup</a> &nbsp;·&nbsp;
  <a href="#certificates">Certificates</a> &nbsp;·&nbsp;
  <a href="#configuration">Configuration</a>
</p>

---

opnp4netbox is an implementation of the [Cisco PnP protocol](https://developer.cisco.com/site/open-plug-n-play/learn/learn-open-pnp-protocol/).
It offers zero touch deployment of IOS/IOS-XE routers and switches.

**Why NetBox and opnp4netbox?**

If you are a NetBox user and Cisco administrator you need a way to create new devices in NetBox automatically and to deploy NetBox rendered configurations directly from NetBox to your devices.

opnp4netbox closes this gap.

## What can opnp4netbox do?

### Provision new devices (day 0)

A new device that boots with a PnP profile contacts opnp4netbox and is provisioned without any manual step:

- The device is **created in NetBox**. If a stack connects, all stack members are created and a virtual chassis is built.
- The device is **assigned to the correct NetBox site**, based on its IP address (see [Site determination](#site-determination)).
- The device is **authenticated** with its Cisco SUDI certificate before it receives any configuration.
- The device sends its **hardware and software information**, its **topology** (CDP/LLDP neighbors) and its **startup configuration**, which opnp4netbox stores.
- Optionally, a **default configuration** (for example just enough to log on) is sent to devices without a startup configuration.

### Manage configurations

- **Apply the NetBox rendered configuration** to a device. You see the configuration before the device picks it up.
- **Apply a stored configuration** that you choose in the web UI. You decide whether it goes to the running or the startup configuration, whether the device reloads afterwards, whether the configuration is saved and whether interfaces are reset to their defaults first.
- **Get the running configuration** from a device.
- **Save the running configuration** to memory.
- **Erase the startup configuration** (only for the highest roles).
- **Set the stack priority** of a stack to the values of the virtual chassis in NetBox. Only offered for stacks.

### Keep software up to date

- **Upgrade the firmware** of a device with an image that you provide. The device information is refreshed afterwards.
- The **target software version** is maintained per device model. The device list shows whether a device runs the target version, an outdated version, or whether no target version is configured.

### Look at your devices

- **Device information** such as hostname, software version, model, serial number and IP address, refreshed on demand.
- **Topology** (CDP/LLDP neighbors) in the web UI.
- **Logging** of a device (the last 75 lines of `show logging`).
- **Reload** a device.

### Users and security

- Local users and Microsoft Entra ID authentication.
- Five roles from `Reloader` to `Admin`, see [Permissions](#permissions).
- Optional IP filter: only devices that connect from known NetBox prefixes are served.
- Site Assignment tab in the settings: shows which prefixes matched by `NETBOX__SITE_PREFIX_FILTER` have no site scope in NetBox.

For deployment you need a database (MySQL or PostgreSQL) and one Docker container. You can run opnp4netbox without NetBox, but then you can only deploy stored configurations and no NetBox rendered configuration.

# How does PnP work?

PnP is a polling model. The device asks opnp4netbox regularly for new work. If there is no work, the server answers with "bye". If there is work, the server sends the next task, the device executes it and reports the result.

```mermaid
sequenceDiagram
    participant S as Switch (PnP agent)
    participant P as opnp4netbox (PnP server)
    S->>P: 1. work request
    P->>S: 2. request (work to do)
    S->>P: 3. work response
    P->>S: 4. bye (no more work)
```

Every action listed above is a short list of such tasks. For example, a new device runs through these tasks one after the other:

```mermaid
flowchart LR
    A[Get device information<br/>creates device in NetBox] --> B[Show trustpoints]
    B --> C[Install certificate]
    C --> D[Authenticate device]
    D --> E[Get device information]
    E --> F[Get topology]
    F --> G[Get startup config]
```

## What do I need to configure on the Cisco side?

A new device with an empty configuration needs to learn where opnp4netbox is. There are two ways: DHCP option 43 (zero touch) or a PnP profile that you configure by hand.

### DHCP option 43

A device that boots without a configuration sends a DHCP request with the vendor class `ciscopnp`. The DHCP server answers with option 43, which contains the address of opnp4netbox. The device creates its PnP profile from this answer.

This is the configuration of the DHCP server used for development (dnsmasq):

```
# devices that send the vendor class "ciscopnp" get the tag "pnp"
dhcp-vendorclass=set:pnp,ciscopnp

# option 43 is only sent to devices with the tag "pnp"
dhcp-option-force=tag:pnp,43,"5A1D;B2;K4;I192.168.178.70;J80"
```

The option 43 string consists of fields separated by `;`:

| Field             | Meaning                                                                                                  |
| ----------------- | -------------------------------------------------------------------------------------------------------- |
| `5A1D`            | Fixed start of the PnP string. The `D` switches on PnP debug output on the device (`N` switches it off). |
| `B2`              | The server is given as an IPv4 address (`B1` is a host name).                                            |
| `K4`              | Transport is HTTP (`K5` is HTTPS).                                                                       |
| `I192.168.178.70` | Address of opnp4netbox (or the reverse proxy in front of it).                                            |
| `J80`             | Port.                                                                                                    |

Replace the address and the port with the values of your installation.

### HTTP first, then HTTPS

A new device does not know your certificate authority yet. It cannot verify HTTPS, so **the first contact is always plain HTTP**: option 43 uses `K4` and the HTTP port.

During the day 0 provisioning, opnp4netbox installs the certificate of your reverse proxy on the device and tells it to continue with HTTPS on port 443. From then on the whole communication is encrypted. See [Certificates](#certificates).

```mermaid
sequenceDiagram
    participant S as Switch
    participant P as opnp4netbox / reverse proxy
    S->>P: DHCP request (vendor class ciscopnp)
    P-->>S: option 43 (HTTP, address, port)
    S->>P: HTTP: work request
    P->>S: install root certificate as trustpoint
    S->>P: HTTP: work response
    P->>S: reconnect with HTTPS on port 443
    S->>P: HTTPS: all further work requests
```

If the certificate is removed again (work "Remove certificate"), opnp4netbox tells the device to go back to HTTP on port 80.

### PnP profile by hand

Without DHCP you configure the profile on the IOS/IOS-XE device yourself:

```
pnp profile laptop
 transport http ipv4 <your ip> port 8000
 reconnect 30
```

## Certificates

HTTPS between the device and opnp4netbox needs a reverse proxy in front of opnp4netbox (for example Caddy, see [TLS with Caddy](#tls-with-caddy-cisco-pnp)). Two different kinds of certificates are involved, and they have different jobs:

| Certificate                                      | Who uses it | Job                                  |
| ------------------------------------------------ | ----------- | ------------------------------------ |
| Root certificate of the reverse proxy (`ca.pem`) | The device  | The device trusts the reverse proxy. |
| Cisco SUDI certificate                           | opnp4netbox | opnp4netbox trusts the device.       |

### Root certificate of the reverse proxy

The reverse proxy has its own server certificate. It is signed by a root certificate authority (CA) of your organization. The public part of this root CA (named `root.crt` or `root.pem` when you created it) is the file `backend/opnp4nb/static/ca.pem` (setting `CA_PEM_FILE`).

- The file must be a single PEM certificate. A chain is delivered too, but opnp4netbox writes a warning to the log.
- The device downloads the file from `GET /ca/pem`. The download file name (`CA_PEM_DOWNLOAD_FILENAME`) imitates the name that Cisco Catalyst Center uses, because the device expects it.
- The private key of the root CA never leaves your machine.
- If you replace the root CA of the reverse proxy, replace `ca.pem` as well. A new server certificate signed by the same root CA does not need any change on the devices.

How to create the root CA and the server certificate for Cisco devices (they only support RSA keys and old cipher suites, and they send no SNI) is described in `documentation/caddy-cisco-pnp-setup.md`.

### The trustpoint name

On the device the root certificate is stored in a **trustpoint**. opnp4netbox uses the name `opnp` (setting `CA_TRUSTPOINT_LABEL`). The name is not cosmetic, because opnp4netbox finds, checks and removes the certificate by this name:

- **Check:** At the start of the day 0 provisioning opnp4netbox runs `show crypto pki trustpoints | inc Trustpoint` on the device. If a trustpoint with the configured name exists, the certificate is already installed and the install step is skipped.
- **Install:** The device installs the downloaded certificate into a trustpoint with this name.
- **Remove:** "Remove certificate" deletes the trustpoint with this name.

If the name on the device and the setting differ, opnp4netbox does not find the trustpoint. It installs the certificate again, and "Remove certificate" cannot remove the old one. Do not rename the trustpoint on a device by hand, and change `CA_TRUSTPOINT_LABEL` only before devices are provisioned.

### Cisco SUDI certificates

Every Cisco device has a **SUDI** (Secure Unique Device Identifier), a certificate and key that Cisco puts into the hardware during manufacturing. It contains the serial number and proves that the device is genuine.

opnp4netbox uses it to authenticate a device before it sends any configuration:

1. opnp4netbox sends a random challenge.
2. The device signs the challenge with the key of its SUDI certificate and returns the signature and the certificate.
3. opnp4netbox checks that the certificate is signed by a Cisco CA that it trusts, that the serial number in the certificate matches the serial number of the device, and that the signature is correct.

The Cisco CAs that opnp4netbox trusts are the PEM files in `backend/opnp4nb/sudi_certs/` (`SUDI_CA_DIR`). They are imported into the database at every start. For current devices you need `Cisco Root CA 2099` and `High Assurance SUDI CA`, which you get from Cisco's PKI downloads. Admins can also manage them with the API (`/api/v1/trusted-cas`). With an empty table every authentication fails.

On the device you see the same CAs with `show crypto pki trustpoints`:

| Trustpoint on the device | Certificate            |
| ------------------------ | ---------------------- |
| `CISCO_IDEVID_SUDI`      | High Assurance SUDI CA |
| `CISCO_IDEVID_SUDI0`     | Cisco Root CA 2099     |

`show platform sudi certificate` shows the SUDI certificate chain of the device.

#### Expired SUDI certificates

SUDI certificates have a limited lifetime. Cisco describes this in [Field Notice FN72105](https://www.cisco.com/c/en/us/support/docs/field-notices/721/fn72105.html): the device SUDI certificate expires **10 years after the date of manufacture, at the latest on 2029-05-14**. Older devices therefore carry a SUDI certificate that is already expired, and a device with an expired SUDI certificate still works. The field notice also lists features that can be affected by an expired certificate on IOS and IOS XE, for example the HTTPS server and zero touch enrollments that use the SUDI trustpoint.

For this reason opnp4netbox does **not** check the validity period of the device certificate by default (`SUDI_CERT_VALIDITY_CHECK=false`). All other checks stay active: the trusted CA, the serial number and the signature. Set `SUDI_CERT_VALIDITY_CHECK=true` if expired device certificates should be rejected. This setting does not change the checks of the trusted CA certificates themselves.

## Docker

Docker is the easiest way to test opnp4netbox.

### Use the published container

Release images are published to the GitHub Container Registry:

```bash
docker pull ghcr.io/kiksen/opnp4netbox:latest
```

Pin a version tag such as `ghcr.io/kiksen/opnp4netbox:1.2.3` for reproducible deployments.

### Build the container

```bash
git clone https://github.com/kiksen/opnp4netbox.git

docker build -t opnp4netbox:latest .
```
 
This builds a container which includes everything you need to start. It uses SQLite as internal database.

Run the container:

```bash
docker compose up
```

The container listens on 0.0.0.0 port 8000.

Open your browser and go to http://localhost:8000

Username: admin
Password: admin

## Permissions

Every action needs a minimum role. A role includes all actions of the roles below it.

| Role          | Includes                                                                                      |
| ------------- | --------------------------------------------------------------------------------------------- |
| Admin         | everything, including user management                                                         |
| NetboxConfig  | Apply NetBox config, Erase startup config                                                     |
| DefaultConfig | Apply config, Get running config, Set stack priority                                          |
| Updater       | Upgrade firmware                                                                              |
| Reloader      | Get device information, Get device topology, Show logging, Save running config, Reload device |

Roles are listed from the highest to the lowest privileges. The role `NoPermission` is outside of this hierarchy and is always denied.

Users can only be changed by the role Admin.

## Device status colors

A device polls opnp4netbox at least every 60 seconds. The device list shows a colored dot in front of the hostname, based on the time since the last contact (`last_seen`). A late or lost device also gets a light colored row.

| Work of the device                      | Green        | Yellow      | Red         |
| --------------------------------------- | ------------ | ----------- | ----------- |
| all works, including Bye and Backoff    | up to 3 min  | from 3 min  | from 5 min  |
| Send firmware (IMAGE) and Reload device | up to 45 min | from 45 min | from 60 min |

A device is silent on purpose while it installs firmware or reloads, so these works have much longer limits. The colors are recalculated every 30 seconds. The limits are constants in `frontend/src/components/AppDevices/Devices/liveness.js`.

The status filter (All, Online, Late, Offline) next to the search box uses the same colors. It narrows the list, so "select all" only takes devices of that state, e.g. to run Info or Topology on online devices only, or to delete the offline ones.

### Actions on several devices

The action bar sits on top of the device table. Without a selection it shows the number of devices. With a selection it shows the actions for the selected devices, each one after a confirmation:

| Action        | Effect                                                                                                |
| ------------- | ----------------------------------------------------------------------------------------------------- |
| Info          | Devices send their current information                                                                |
| Topology      | Devices send their topology information                                                               |
| Save config   | Devices save the running configuration to memory (write memory)                                      |
| Reload        | Devices reload without saving                                                                         |
| Delete        | Removes the devices from the database                                                                 |

Only the actions the user is allowed to start are shown. Applying the NetBox config is not offered here, it is started per device in the row menu, so each device can be checked first. The buttons show only icons on narrow screens.

## Configuration

### Variables

The complete configuration is done via environment variables, e.g. via a `.env` file. You find an example `.env.example` in `backend/opnp4nb/`.

#### ENDPOINT_URL and REDIRECT_URL

```
ENDPOINT_URL=http://localhost:8000
REDIRECT_URL=http://localhost:8000
```

ENDPOINT_URL is the URL you type in your browser to access opnp4netbox. In this case it is http://localhost:8000, but it could be http://10.1.1.1:8000 or http://opnp.local:8000 if you set up DNS.

REDIRECT_URL is only needed for Entra ID authentication. Usually it is the same as ENDPOINT_URL. It only needs to change during local development when running `npm run dev`.

For frontend development with `npm run dev` start the backend on port 8000 and set:

```
ENDPOINT_URL=http://localhost:8000
REDIRECT_URL=http://localhost:5173
```

The frontend reads its settings (Entra app id, tenant id, scope, redirect and API URL) from `/config.json`. The backend builds this file from its environment, and the Vite dev server forwards the request to `http://localhost:8000` (`frontend/vite.config.js`). There is no static `config.json` to edit by hand.

### Database

```
DATABASE_DIALECT=<mysql|sqlite|postgres> (postgres is not tested yet)
DATABASE_NAME=<name of your database e.g. opnp4nb>
DATABASE_HOST=<hostname or ip address of your database>
DATABASE_PORT=3306
DATABASE_USER=<username>
DATABASE_PASSWORD=<password>
```

Replace user and password with your MySQL credentials and the database name with the database you created for opnp4netbox. There are better ways to store credentials for Docker, but to get a quick start we leave it like this.

SQLAlchemy supports PostgreSQL as well, which can probably be added easily, but for now only MySQL is tested.

### NetBox

NetBox has different tasks when working together with opnp4netbox:

- New devices are created automatically in NetBox.
  - If a stack connects, all devices are created and a virtual chassis is created.
- A new device is assigned to the correct NetBox site.

Requirements:

- Prefixes need a site assigned (scope).
- All device types need to be present in NetBox.
- Serial numbers need to be well maintained.

#### Connecting NetBox

Create an API token which can write devices and you are good to go.

```
NETBOX__ENDPOINT=http://localhost:9000
NETBOX__TOKEN=<your-api-token>
```

#### Site determination

Each device that connects to opnp4nb uses an IP address. This IP address is looked up in NetBox to determine to which site the device belongs.

How it works:

1. opnp4nb queries NetBox's prefixes for the prefix that contains the device's IP address, optionally narrowed down by `NETBOX__SITE_PREFIX_FILTER`. The Site Assignment tab in the settings lists the prefixes matching this filter and shows which of them have no site scope.
2. The matching prefix must have a **site** assigned as its scope. If it doesn't (e.g. it's scoped to a region instead), the lookup is treated as failed.
3. If exactly one matching prefix is found, its site is used for the new device.
4. If NetBox is unreachable, no prefix matches at all, or the matching prefix has no site scope, opnp4nb falls back to `NETBOX__DEFAULT_SITE_SLUG`.
5. If more than one prefix matches, opnp4nb does **not** raise an error. It silently uses the last prefix NetBox returns. This is why the filter should be narrowed down enough to be unambiguous; don't rely on picking the "right" one out of several matches.
6. If no site could be determined this way **and** no `NETBOX__DEFAULT_SITE_SLUG` is configured, device creation fails hard (no device is created or updated).
7. Whichever site slug is used (looked up or default), it must already exist as a site in opnp4netbox's own database, i.e. it must have been synced or created from NetBox beforehand.
8. For stacks: site determination only happens once per device, based on the IP address the stack connects with. All stack members are then created in that same site. There is no per-member lookup.

```
NETBOX__SITE_PREFIX_FILTER={}
e.g. NETBOX__SITE_PREFIX_FILTER={"role": "network-management"}

NETBOX__DEFAULT_SITE_SLUG=dahn
```

- `NETBOX__SITE_PREFIX_FILTER` (default `{}`): JSON object passed as an additional filter when looking up prefixes, on top of the IP match. Use it to narrow down the result to a single, unambiguous prefix (e.g. by role, tenant, etc.).
- `NETBOX__DEFAULT_SITE_SLUG` (default `dahn`): fallback site slug used whenever the IP lookup doesn't resolve to exactly one site-scoped prefix. Leave it empty to make an unresolved lookup a hard failure instead of falling back.

### Entra ID app registration

```
ENTRA__APP_ID=<application (client) id of the app registration>
ENTRA__TENANT_ID=<directory (tenant) id>
ENTRA__SCOPE_NAME=access_as_user
ENTRA__SECRET=<client secret of the app registration>
ENTRA__GROUPS=["opnp-admins","opnp-users"]
```

- `ENTRA__APP_ID` and `ENTRA__TENANT_ID` are used to validate the Entra login tokens.
- `ENTRA__SCOPE_NAME` (default `access_as_user`) is the name of the scope created under Expose an API. The frontend requests `api://<ENTRA__APP_ID>/<ENTRA__SCOPE_NAME>`, and the API rejects Entra tokens that carry no `scp` claim (for example ID tokens).
- `ENTRA__SECRET` is a client secret of the app registration (Certificates & secrets). It is only used to read the members of the Entra groups via Microsoft Graph.
- `ENTRA__GROUPS` is a JSON list of Entra group display names (not object ids). Members of these groups can be selected as users for opnp4nb.

The app registration needs these Microsoft Graph permissions of the type Application (not Delegated), with admin consent granted:

| Permission             | Used for                                    |
| ---------------------- | ------------------------------------------- |
| `Group.Read.All`       | Resolve the group display name to the group |
| `GroupMember.Read.All` | Read the members of the group               |
| `User.ReadBasic.All`   | Read the display name and user name of the members |

Set up the app registration in the Azure portal:

1. Expose an API: set the Application ID URI to `api://<ENTRA__APP_ID>` and add a scope named like `ENTRA__SCOPE_NAME` (default `access_as_user`). Set Who can consent to Admins and users and the state to Enabled.
2. Manifest: set `accessTokenAcceptedVersion` to `2`. The API only accepts v2 tokens and rejects v1 tokens (issuer `sts.windows.net`).
3. Authentication: add a Single-page application platform (not Web) and register every URL under which opnp4netbox is opened in the browser as redirect URI:

   | Setup                                                  | Redirect URI                         |
   | ------------------------------------------------------ | ------------------------------------ |
   | Docker container only, or backend serving the frontend | `http://localhost:8000`              |
   | Frontend development (`npm run dev`)                   | `http://localhost:5173`              |
   | Production behind Caddy                                | `https://<domain or IP>`             |

   Entra compares the redirect URI exactly, including a trailing slash. `REDIRECT_URL` must match one of the registered URIs character by character, so register both variants (with and without the trailing slash) if unsure. Entra allows `http` only for `localhost`, other hosts need `https` with a certificate the browser trusts.
4. Certificates & secrets: create a new client secret and copy its value immediately, it is shown only once. The value (not the secret id) goes into `ENTRA__SECRET`. Create a new secret before the old one expires.
5. API permissions: add `Group.Read.All`, `GroupMember.Read.All` and `User.ReadBasic.All` as Microsoft Graph Application permissions and grant admin consent.

The access token of a user must carry the `scp` claim. Paste a token into jwt.ms to check it.

API endpoints (role Admin):

- `GET /api/v1/user/entra/groups` lists the configured groups.
- `GET /api/v1/user/entra/users` lists the members of all configured groups. Use `?group=<name>` to limit it to one group. `already_added` shows if the user already exists in opnp4nb.
- `POST /api/v1/user/entra/{oid}` adds the Entra user with this object id with the role `NoPermission`. Name and username are read from Graph, and the user must be a member of one of the configured groups.

### Troubleshooting the Entra login

Check the token:

1. Open the browser developer tools, tab Network, and click a request to `/api/v1/...`.
2. Copy the value of the `Authorization` header without the `Bearer ` prefix.
3. Paste it into https://jwt.ms and compare the claims:

| Claim                                          | Expected                                                                          |
| ---------------------------------------------- | --------------------------------------------------------------------------------- |
| `iss`                                          | `https://login.microsoftonline.com/<tenant id>/v2.0`                              |
| `ver`                                          | `2.0` (`1.0` means `accessTokenAcceptedVersion` is not set to 2 in the manifest)  |
| `aud`                                          | the application (client) id of the app registration                               |
| `scp`                                          | `ENTRA__SCOPE_NAME` (default `access_as_user`)                                    |
| `oid`, `name`, `preferred_username`            | present, v1 tokens have `unique_name` instead of `preferred_username`             |

Common messages of the API:

| Message                                              | Cause and fix                                                                                   |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `Received an Entra v1 token`                         | Set `accessTokenAcceptedVersion` to `2` in the manifest and sign in again.                      |
| `The token ... is missing required claims`           | Add the optional claims `preferred_username` and `name` (Token configuration, token type Access). |
| `The Entra token has neither scp nor roles`          | ID token or token for another API. Check the scope in `/config.json` and in Expose an API.      |
| `The token has expired`                              | Sign in again. Right after signing in, check the clock of the server.                           |
| `Wrong token audience`                               | The message shows both values. Check `ENTRA__APP_ID`, the scope and `accessTokenAcceptedVersion`. |
| `Wrong token issuer`                                 | The message shows both values. Check `ENTRA__TENANT_ID` (Entra) or `LOCAL_TOKEN__ISS_LOCAL`.   |
| `The token signature is invalid`                     | Wrong tenant or app id (Entra), or a different `LOCAL_TOKEN__SECRET` (local, also between workers). |

The browser keeps the state of an unfinished login. If the Entra button does nothing and the console shows `interaction_in_progress`, or after changing the app registration, clear the browser storage:

1. Open the developer tools, tab Application, section Storage, and click Clear site data.
2. Alternatively run `localStorage.clear(); sessionStorage.clear()` in the console.
3. Reload the page and sign in again.

### Deployment variants

Prebuilt Compose configurations are located in `deploy/`:

| Variant     | Path             | Description                                           |
| ----------- | ---------------- | ----------------------------------------------------- |
| Simple      | `deploy/simple/` | App directly on port 8000, SQLite volume              |
| With Caddy  | `deploy/caddy/`  | App + Caddy as TLS reverse proxy (Cisco PnP)          |
| Development | `deploy/dev/`    | Backend with `--reload`, frontend via Vite dev server |

```bash
# Simple setup
docker compose -f deploy/simple/docker-compose.yml up -d

# With Caddy (TLS) - put the certificates in deploy/caddy/certs/ first
docker compose -f deploy/caddy/docker-compose.yml up -d

# Development (hot reload)
docker compose -f deploy/dev/docker-compose.yml up
```

In the basic setup the app is available at [http://localhost:8000](http://localhost:8000).
API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Environment variables

They are loaded at runtime from the `.env` file (not included in the image).
Template: `backend/opnp4nb/.env.example`

Nested settings use a double underscore, e.g. `NETBOX__TOKEN`. Lists and objects are written as JSON. Values in the Default column are used when the variable is not set.

#### General

| Variable       | Default                  | Description                                                              |
| -------------- | ------------------------ | ------------------------------------------------------------------------ |
| `ENDPOINT_URL` | `http://localhost:5173`  | URL under which opnp4netbox is reached in the browser                    |
| `REDIRECT_URL` | `http://localhost:5173`  | Redirect URL for Entra ID login, usually the same as `ENDPOINT_URL`      |
| `OPENAPI`      | `true`                   | Enables the Swagger UI and the OpenAPI schema, set `false` to turn off   |
| `SENTRY_DSN`   | empty                    | Sentry DSN, Sentry is only initialized when this is set                  |

#### Database

| Variable            | Default       | Description                                                     |
| ------------------- | ------------- | --------------------------------------------------------------- |
| `DATABASE_DIALECT`  | `mysql`       | `mysql`, `sqlite` or `postgres` (postgres is not tested yet)    |
| `DATABASE_NAME`     | `opnp4nb`     | Database name, for `sqlite` the file name without `.db`         |
| `DATABASE_HOST`     | `10.1.1.10`   | Host name or IP address of the database server                  |
| `DATABASE_PORT`     | `3306`        | Port of the database server                                     |
| `DATABASE_USER`     | none          | Database user                                                   |
| `DATABASE_PASSWORD` | none          | Database password                                               |

Host, user and password are not needed for `sqlite`.

#### Authentication

| Variable            | Default                  | Description                                                           |
| ------------------- | ------------------------ | --------------------------------------------------------------------- |
| `LOCAL_LOGIN`       | `true`                   | Enables the local login (frontend and API)                            |
| `ENTRA_LOGIN`       | `true`                   | Enables the Entra ID login (frontend and API)                         |
| `LOCAL_TOKEN__SECRET` | empty, required        | Secret used to sign local tokens. Required while `LOCAL_LOGIN` is on, at least 32 characters, e.g. `openssl rand -hex 32` |
| `LOCAL_TOKEN__ALG`  | `HS256`                  | Signing algorithm of local tokens                                     |
| `LOCAL_TOKEN__ISS_LOCAL` | `local_token`       | Issuer of local tokens                                                |
| `LOCAL_TOKEN__AUDIENCE` | `local`              | Audience of local tokens                                              |
| `ENTRA__APP_ID`     | `app-id`                 | Application (client) id of the app registration                       |
| `ENTRA__TENANT_ID`  | `tenant-id`              | Directory (tenant) id                                                 |
| `ENTRA__SCOPE_NAME` | `access_as_user`         | Name of the scope created under Expose an API                         |
| `ENTRA__SECRET`     | empty                    | Client secret, used to read the group members via Microsoft Graph     |
| `ENTRA__GROUPS`     | `[]`                     | JSON list of Entra group display names whose members can be added     |
| `ENTRA__ALG`        | `RS256`                  | Signing algorithm of Entra tokens                                     |
| `ENTRA__GRAPH_URL`  | `https://graph.microsoft.com/v1.0` | Microsoft Graph base URL                                    |

#### NetBox

| Variable                          | Default                    | Description                                                         |
| --------------------------------- | -------------------------- | ------------------------------------------------------------------- |
| `NETBOX__ENDPOINT`                | `http://localhost:1234`    | URL of NetBox                                                       |
| `NETBOX__TOKEN`                   | `netbox-secret-token`      | NetBox API token with write access to devices                       |
| `NETBOX__SITE_PREFIX_FILTER`      | `{}`                       | JSON filter that narrows down the prefix lookup for the site        |
| `NETBOX__DEFAULT_SITE_SLUG`       | `dahn`                     | Fallback site slug when the IP lookup finds no site                 |
| `NETBOX__DEVICE_CREATION_DEFAULTS`| `{"config_template_id": 6}`| JSON with default values for devices created in NetBox              |
| `NETBOX__DEVICE_ROLE_SLUG`        | `access`                   | Slug of the device role for new devices                             |
| `NETBOX__CF_FIRMWARE_FILENAME`    | `firmware_filename`        | Custom field of the model type holding the firmware file name       |
| `NETBOX__CF_FIRMWARE_VERSION`     | `firmware_version`         | Custom field of the model type holding the target software version  |

#### PnP

| Variable                  | Default                               | Description                                                                 |
| ------------------------- | ------------------------------------- | --------------------------------------------------------------------------- |
| `PNP_USER`                | `test`                                | User sent in the `<pnp>` element, only if the device requires authentication |
| `PNP_PASSWORD`            | `test`                                | Password sent in the `<pnp>` element                                        |
| `PNP_IP_FILTER_ENABLE`    | `false`                               | Only serve devices whose IP is inside the NetBox prefixes of the filter     |
| `PNP_IP_FILTER`           | network-management and access roles   | JSON list of NetBox prefix filters, an entry with `"exclude": true` is subtracted |
| `DEFAULT_SEND_DEFAULT_CONFIG` | `false`                           | Send a default configuration to new devices without a startup config        |
| `DEFAULT_DEVICE_NAMES`    | `["router","switch"]`                 | Factory default host names, devices with these names are renamed in NetBox  |
| `IMAGE_SERVER`            | `ftp://test:test@192.168.178.33/`     | Server the devices download software images from (ftp, tftp, sftp, scp, http, https) |
| `BACKOFF_ENABLE`          | `true`                                | Answer idle devices with BACKOFF after the fast phase (see Backoff for idle devices) |
| `BACKOFF_FAST_HOURS`      | `3`                                   | Time after the last activity in which idle devices still get BYE (about 5 s between requests) |
| `BACKOFF_SECONDS`         | `60`                                  | Delay of the BACKOFF after the fast phase                                   |
| `XML_DUMP`                | `false`                               | Write the received PnP XML messages to disk                                 |
| `XML_PATH`                | `example_xml` in the app directory    | Directory of the XML dumps                                                  |

#### Certificates

| Variable                       | Default                                          | Description                                                       |
| ------------------------------ | ------------------------------------------------ | ----------------------------------------------------------------- |
| `CA_PEM_FILE`                  | `static/ca.pem`                                  | Root certificate delivered to devices under `/ca/pem`             |
| `CA_PEM_DOWNLOAD_FILENAME`     | `gvCertFile-0000001-last-6026045916853653527.pem`| File name of the root certificate download                        |
| `CA_TRUSTPOINT_LABEL`          | `opnp`                                           | Trustpoint name used when the root certificate is installed       |
| `SUDI_CA_DIR`                  | `sudi_certs`                                     | Directory of trusted SUDI CA files, every `*.pem` is imported at start |
| `SUDI_CERT_VALIDITY_CHECK`     | `false`                                          | Checks the validity period of SUDI device certificates            |

#### Paths

| Variable            | Default       | Description                                  |
| ------------------- | ------------- | -------------------------------------------- |
| `STATIC_FILES_PATH` | `static`      | Directory of static files                    |
| `SPA_PATH`          | `spa/assets`  | Directory of the built frontend assets       |

Relative defaults are located in the app directory `backend/opnp4nb/`.

#### Logging

| Variable                | Default      | Description                                         |
| ----------------------- | ------------ | --------------------------------------------------- |
| `LOG__FILEPATH`         | `logs`       | Directory of the log files                          |
| `LOG__TO_FILE`          | `true`       | Write logs to files                                 |
| `LOG__CONSOLE_LEVEL`    | `20` (INFO)  | Log level on the console                            |
| `LOG__GEN_FILENAME`     | `app.log`    | File name of the application log                    |
| `LOG__GEN_LEVEL`        | `10` (DEBUG) | Log level of the application log                    |
| `LOG__GEN_BACKUP_COUNT` | `5`          | Number of rotated application log files             |
| `LOG__GEN_SIZE`         | `1048576`    | Maximum size of the application log in bytes        |
| `LOG__PNP_FILENAME`     | `pnp.log`    | File name of the PnP log                            |
| `LOG__PNP_LEVEL`        | `10` (DEBUG) | Log level of the PnP log                            |
| `LOG__PNP_BACKUP_COUNT` | `5`          | Number of rotated PnP log files                     |
| `LOG__PNP_SIZE`         | `1048576`    | Maximum size of the PnP log in bytes                |

### Backoff for idle devices

A device without work asks for work every few seconds. With many devices this causes needless load.
opnp4nb therefore answers a WORK-REQUEST of an idle device in two phases:

- **Fast phase:** After every activity (device appears for the first time, work is finished) the device
  gets BYE for `BACKOFF_FAST_HOURS`. It calls back about every 5 seconds, so it stays responsive while
  you are working on it.
- **Backoff phase:** After that the device gets a BACKOFF with `BACKOFF_SECONDS` (`callbackAfter`).
  The devices ignore a `callbackAfter` below 60 seconds, so the default is 60.

With the defaults 2000 idle devices cause about 33 requests per second instead of 400 (plus the same
number of WORK-RESPONSE messages, because a device confirms every BACKOFF).

The start of the fast phase is stored in the column `idle_since` of the device (migration `b7e3d9c1a542`).
Devices without a value start at their first contact. Set `BACKOFF_ENABLE=false` to switch the feature off.

### TLS with Caddy (Cisco PnP)

For the Caddy setup copy the certificate and key to `deploy/caddy/certs/`
(`server.crt` and `server.key`). Caddy listens on port 80 (first contact of a device) and port 443 (HTTPS).
Instructions for creating the certificate: `documentation/caddy-cisco-pnp-setup.md`.

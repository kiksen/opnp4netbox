# Caddy + Cisco IOS PnP – Setup-Dokumentation

Diese Dokumentation beschreibt, wie eine eigene interne CA erstellt, ein
Server-Zertifikat signiert, Caddy als TLS-Reverse-Proxy konfiguriert und ein
Cisco-IOS-Gerät (PnP-Client) darauf vorbereitet wird, dem Zertifikat zu
vertrauen.

---

## 1. Überblick der Architektur

```
Cisco IOS PnP-Agent  --HTTPS-->  Caddy (TLS-Terminierung)  --HTTP-->  Backend (uvicorn/Python)
      |
      +-- vertraut "Meine Firma Root CA" via Trustpoint
```

Wichtige Rahmenbedingungen, die die Konfiguration bestimmt haben:

- Cisco IOS (älterer PnP-HTTP-Client) unterstützt **kein SNI**. ([Wikipedia](https://de.wikipedia.org/wiki/Server_Name_Indication)])
- Der Cisco-Client unterstützt **nur RSA-Zertifikate**, keine ECDSA-Zertifikate.
- Der Cisco-Client bietet nur **alte CBC-SHA1-Cipher-Suiten** an (kein AES-GCM,
  keine ChaCha20-Suiten).
- Cisco IOS lehnt Zertifikate mit **leerem Subject-DN** ab, auch wenn eine
  gültige SAN (Subject Alternative Name) vorhanden ist.

---

## 2. Root-CA erstellen

Skript: `create-root-ca.sh`

```bash
#!/usr/bin/env bash
set -euo pipefail

ORG="Meine Firma GmbH"
OU="IT"
COUNTRY="DE"
STATE="Baden-Wuerttemberg"
LOCALITY="Mannheim"
CN="Meine Firma Root CA"
DAYS=10950                 # 30 Jahre
KEY_TYPE="rsa4096"         # rsa4096 | ec384 | ec256
OUT_DIR="./ca"
FORCE=0

KEY_FILE="$OUT_DIR/root.key"
CRT_FILE="$OUT_DIR/root.crt"
mkdir -p "$OUT_DIR"

if [[ -e "$KEY_FILE" || -e "$CRT_FILE" ]] && [[ "$FORCE" -ne 1 ]]; then
    echo "Fehler: $KEY_FILE oder $CRT_FILE existiert bereits." >&2
    exit 1
fi

SUBJ="/C=${COUNTRY}"
[[ -n "$STATE" ]]    && SUBJ="${SUBJ}/ST=${STATE}"
[[ -n "$LOCALITY" ]] && SUBJ="${SUBJ}/L=${LOCALITY}"
SUBJ="${SUBJ}/O=${ORG}"
[[ -n "$OU" ]] && SUBJ="${SUBJ}/OU=${OU}"
SUBJ="${SUBJ}/CN=${CN}"

declare -a KEYGEN_ARGS
case "$KEY_TYPE" in
    rsa4096) KEYGEN_ARGS=(-newkey rsa:4096) ;;
    ec384)   KEYGEN_ARGS=(-newkey ec -pkeyopt ec_paramgen_curve:P-384) ;;
    ec256)   KEYGEN_ARGS=(-newkey ec -pkeyopt ec_paramgen_curve:P-256) ;;
    *) echo "Unbekannter KEY_TYPE: $KEY_TYPE" >&2; exit 1 ;;
esac

EXT_CONF="$(mktemp)"
trap 'rm -f "$EXT_CONF"' EXIT
cat > "$EXT_CONF" <<EOF
[ v3_ca ]
basicConstraints        = critical, CA:true
keyUsage                 = critical, keyCertSign, cRLSign
subjectKeyIdentifier     = hash
EOF

openssl req -x509 -nodes -sha256 \
    "${KEYGEN_ARGS[@]}" \
    -days "$DAYS" \
    -keyout "$KEY_FILE" \
    -out "$CRT_FILE" \
    -subj "$SUBJ" \
    -extensions v3_ca \
    -config <(cat /etc/ssl/openssl.cnf 2>/dev/null || true; cat "$EXT_CONF")

chmod 600 "$KEY_FILE"
chmod 644 "$CRT_FILE"

openssl x509 -in "$CRT_FILE" -noout -subject -issuer -dates
```

**Ausführen:**

```bash
cd conf
./create-root-ca.sh
```

Ergebnis: `ca/root.key` (privat, `chmod 600`) und `ca/root.crt` (öffentlich).

---

## 3. Server-Zertifikat erstellen (von Root signiert)

Skript: `create-server-cert.sh`

> **Wichtig:** Dieses Zertifikat wird **nicht** von Caddys interner PKI
> generiert, sondern manuell mit OpenSSL erstellt. Grund: Caddys automatisch
> ausgestellte IP-Zertifikate haben standardmäßig einen **leeren Subject-DN**
> (nur SAN gesetzt), was Cisco IOS mit
> `%PKI-4-CERTIFICATE_INVALID_SUBJECT` ablehnt.

```bash
#!/usr/bin/env bash
set -euo pipefail

ORG="Meine Firma GmbH"
OU="IT"
COUNTRY="DE"
STATE="Baden-Wuerttemberg"
LOCALITY="Mannheim"
CN="192.168.178.70"                              # Haupt-IP oder Hostname
SAN="IP:192.168.178.70,DNS:localhost"            # weitere IPs/Namen mit Komma anhängen
DAYS=825                                          # 825 Tage = gängiges Praxis-Maximum
KEY_TYPE="rsa2048"                                # rsa2048 | rsa4096 | ec384 | ec256
CA_DIR="./ca"
OUT_DIR="./ca"
FORCE=0

ROOT_KEY="$CA_DIR/root.key"
ROOT_CRT="$CA_DIR/root.crt"
KEY_FILE="$OUT_DIR/server.key"
CRT_FILE="$OUT_DIR/server.crt"
CSR_FILE="$OUT_DIR/server.csr"
SERIAL_FILE="$CA_DIR/root.srl"

mkdir -p "$OUT_DIR"

if [[ ! -f "$ROOT_KEY" || ! -f "$ROOT_CRT" ]]; then
    echo "Fehler: Root-CA nicht gefunden." >&2
    exit 1
fi
if [[ -e "$KEY_FILE" || -e "$CRT_FILE" ]] && [[ "$FORCE" -ne 1 ]]; then
    echo "Fehler: $KEY_FILE oder $CRT_FILE existiert bereits." >&2
    exit 1
fi

SUBJ="/C=${COUNTRY}"
[[ -n "$STATE" ]]    && SUBJ="${SUBJ}/ST=${STATE}"
[[ -n "$LOCALITY" ]] && SUBJ="${SUBJ}/L=${LOCALITY}"
SUBJ="${SUBJ}/O=${ORG}"
[[ -n "$OU" ]] && SUBJ="${SUBJ}/OU=${OU}"
SUBJ="${SUBJ}/CN=${CN}"

declare -a KEYGEN_ARGS
case "$KEY_TYPE" in
    rsa2048) KEYGEN_ARGS=(-newkey rsa:2048) ;;
    rsa4096) KEYGEN_ARGS=(-newkey rsa:4096) ;;
    ec384)   KEYGEN_ARGS=(-newkey ec -pkeyopt ec_paramgen_curve:P-384) ;;
    ec256)   KEYGEN_ARGS=(-newkey ec -pkeyopt ec_paramgen_curve:P-256) ;;
    *) echo "Unbekannter KEY_TYPE: $KEY_TYPE" >&2; exit 1 ;;
esac

EXT_CONF="$(mktemp)"
trap 'rm -f "$EXT_CONF"' EXIT
cat > "$EXT_CONF" <<EOF
[ v3_server ]
basicConstraints        = critical, CA:false
keyUsage                 = critical, digitalSignature, keyEncipherment
extendedKeyUsage         = serverAuth, clientAuth
subjectKeyIdentifier     = hash
authorityKeyIdentifier   = keyid,issuer
subjectAltName           = ${SAN}
EOF

openssl req -new -nodes \
    "${KEYGEN_ARGS[@]}" \
    -keyout "$KEY_FILE" \
    -out "$CSR_FILE" \
    -subj "$SUBJ"

openssl x509 -req -sha256 \
    -in "$CSR_FILE" \
    -CA "$ROOT_CRT" \
    -CAkey "$ROOT_KEY" \
    -CAcreateserial \
    -CAserial "$SERIAL_FILE" \
    -days "$DAYS" \
    -extfile "$EXT_CONF" \
    -extensions v3_server \
    -out "$CRT_FILE"

rm -f "$CSR_FILE"
chmod 600 "$KEY_FILE"
chmod 644 "$CRT_FILE"

openssl x509 -in "$CRT_FILE" -noout -subject -issuer -dates -ext subjectAltName
```

**Ausführen:**

```bash
cd conf/ca
./create-server-cert.sh
```

Ergebnis: `ca/server.key` (privat) und `ca/server.crt` (Server-Zertifikat,
signiert von `root.crt`).

**Erneuerung:** Vor Ablauf von `DAYS` einfach `FORCE=1` setzen und Skript
erneut ausführen (Root-CA bleibt unverändert, nur Leaf wird neu signiert).

---

## 4. Final Caddyfile

The device first contacts opnp4netbox with plain HTTP on port 80. opnp4netbox then installs the root certificate on the device and the device continues with HTTPS on port 443 (see the README, "HTTP first, then HTTPS"). Caddy therefore listens on **port 80 and port 443**:

```caddyfile
https://:443 {
    tls /etc/caddy/ca/server.crt /etc/caddy/ca/server.key
    log {
        output stderr
        format console
    }
    reverse_proxy http://192.168.178.70:8000
}

http://:80 {
    log {
        output stderr
        format console
    }
    reverse_proxy http://192.168.178.70:8000
}
```

Replace `192.168.178.70:8000` with the address of opnp4netbox. If you run Caddy as a plain binary and not in Docker, use the full paths of the certificate and the key in `tls`.

### Explanation of the options

| Option | Purpose |
|---|---|
| `https://:443` | Site address without a host name: Caddy answers on port 443 for every host name or IP address. The device sends no SNI, so a fixed host name would not match. |
| `http://:80` | The first contact of a new device is plain HTTP (DHCP option 43 with port 80). Caddy only forwards it, it does not redirect to HTTPS. |
| `tls <cert> <key>` | Loads the manually created, signed certificate pair instead of the automatic PKI/ACME logic of Caddy (section 3). |
| `log { output stderr; format console }` | Writes the access log in a readable format to the console. |
| `reverse_proxy` | Forwards the requests to opnp4netbox. TLS ends at Caddy. |

This configuration has no `ciphers` line and no `default_sni`. Both were needed in the earlier setup with port 5000:

- **Old devices** (for example the C2960CX with IOS 15.2, see section 5) offer only old CBC-SHA1 cipher suites. Caddy enables only modern AEAD suites by default. For such devices add the following to the `tls` block, otherwise the handshake fails with `no cipher suite supported by both client and server`:

  ```caddyfile
  tls /etc/caddy/ca/server.crt /etc/caddy/ca/server.key {
      ciphers TLS_ECDHE_RSA_WITH_AES_256_CBC_SHA TLS_ECDHE_RSA_WITH_AES_128_CBC_SHA
  }
  ```

- **`default_sni <ip>`** (global option) was used when Caddy found no certificate for a connection without SNI. If you see `no certificate available`, add it again.

### docker-compose.yaml

```yaml
services:
  caddy:
    image: caddy:2.11.4-alpine     # do NOT use "-builder-alpine", it is only a
                                   # build image without a working server!
    extra_hosts:
      - "host.docker.internal:host-gateway"
    ports:
      - 80:80
      - 443:443
    volumes:
      - ./conf:/etc/caddy
      - ./site:/srv
      - caddy_data:/data
      - caddy_config:/config
volumes:
  caddy_data:
  caddy_config:
```

---

## 5. Cisco IOS – Root-CA als Trustpoint einrichten

```
configure terminal
crypto pki trustpoint ROOT-CA
 enrollment terminal
 revocation-check none
exit
crypto pki authenticate ROOT-CA
```

Danach den **kompletten Inhalt von `root.crt`** einfügen (inkl.
`-----BEGIN CERTIFICATE-----` / `-----END CERTIFICATE-----`), mit `quit`
abschließen.

```bash
# Inhalt zum Einfügen anzeigen:
cat conf/ca/root.crt
```

**`revocation-check none` ist wichtig**, da die interne CA keine
CRL-Distribution-Points/OCSP-Responder bereitstellt – ohne diese Option
schlägt die Zertifikatsprüfung später fehl.

### Prüfen, ob der Trustpoint korrekt ist

```
show crypto pki trustpoints status
show crypto pki certificates ROOT-CA
```

Erwartete Ausgabe (Auszug):

```
Trustpoint ROOT-CA:
  Issuing CA certificate configured:
    Subject Name: cn=Meine Firma Root CA,ou=IT,o=Meine Firma GmbH,...
    Issuing CA authenticated ....... Yes
```

### Unterstützte Cipher-Suiten/TLS-Version prüfen

This output shows an old IOS C2960CX device (Version 15.2(7)E) It only can do quite old TLS cypers.
```show ip http client secure status

HTTP secure client ciphersuite:  aes-128-cbc-sha aes-256-cbc-sha
        dhe-aes-128-cbc-sha edche-rsa-aes-256-cbc-sha
HTTP secure client TLS version:  TLSv1.2 TLSv1.1 TLSv1.0
HTTP secure client trustpoint: ROOT-CA

```
This 

Diese Ausgabe zeigt, welche Cipher-Suiten und TLS-Versionen der Client
anbietet – muss mit der `ciphers`-Zeile in der Caddyfile übereinstimmen.

---

## 6. Troubleshooting-Checkliste

| Symptom | Ursache | Lösung |
|---|---|---|
| Issuer zeigt `Caddy Local Authority` statt eigener CA | Alte, automatisch generierte PKI-Daten im `/data`-Volume liegen noch vor | Volume/`pki/authorities/local` löschen und Container neu starten |
| Issuer-CN enthält `ECC Intermediate` | Caddys interne PKI generiert standardmäßig ein ECDSA-Intermediate, unabhängig vom Root-Key-Typ | `key_type rsa2048` (global) + `tls { issuer internal { sign_with_root } }`, **oder** direkt eigenes signiertes Zertifikat verwenden (Abschnitt 3) |
| `unknown subdirective: sign_with_root` beim Parsen | `sign_with_root` wurde direkt unter `tls internal { }` geschrieben | Muss unter `tls { issuer internal { sign_with_root } }` stehen – der Shortcut `tls internal` erlaubt keine Sub-Optionen |
| Container beendet sich sofort mit Code 0, keine Fehlermeldung | `-builder-alpine`-Image verwendet (nur Build-Tool, kein Server) | Normales Runtime-Image verwenden, z. B. `caddy:2.11.4-alpine` |
| `no certificate available for '<interne-docker-ip>'` | Client sendet kein SNI, Caddy matcht nur über SNI/lokale IP | `default_sni <öffentliche IP>` global setzen |
| `no cipher suite supported by both client and server` | Client bietet nur alte CBC-SHA1-Suiten, Caddy-Default sind moderne AEAD-Suiten | Passende `ciphers`-Direktive im `tls`-Block setzen (siehe Abschnitt 4) |
| Cisco: `remote error: tls: unknown certificate` | Root-CA auf dem Cisco noch nicht (korrekt) als Trustpoint authentifiziert | `crypto pki authenticate ROOT-CA` durchführen, Fingerprint mit `show crypto pki certificates` gegenprüfen |
| Cisco: `%PKI-4-CERTIFICATE_INVALID_SUBJECT` | Server-Zertifikat hat leeres Subject (nur SAN gesetzt) – von Caddys Auto-PKI so generiert | Eigenes Zertifikat mit vollständigem Subject-DN erstellen und signieren (Abschnitt 3), statt `tls internal` zu verwenden |

### Useful debug commands

**Caddy (in the container):**

```bash
docker compose logs -f caddy 2>&1 | grep -i "pki\|certificate\|issuer\|handshake"
```

**Check the certificate of the server (from a machine with network access):**

```bash
echo | openssl s_client -connect 192.168.178.70:443 -servername 192.168.178.70 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

Check the public key type (must be `rsaEncryption`, not `id-ecPublicKey`):

```bash
echo | openssl s_client -connect 192.168.178.70:443 -servername 192.168.178.70 2>/dev/null \
  | openssl x509 -noout -text | grep -A1 "Public Key Algorithm"
```

**Cisco IOS:**

```
debug crypto pki validation
debug crypto pki transactions
debug ip http client all
```

(Switch debugging off again with `undebug all` afterwards.)

---

## 7. Zertifikatserneuerung (Kurzreferenz)

| Was | Wie oft | Befehl |
|---|---|---|
| Root-CA | Alle ~30 Jahre (`DAYS=10950`) | `create-root-ca.sh` mit `FORCE=1`, danach **alle** abgeleiteten Server-Zertifikate neu signieren und Cisco-Trustpoint neu authentifizieren |
| Server-Zertifikat | Alle ~2 Jahre (`DAYS=825`) | `create-server-cert.sh` mit `FORCE=1`, danach Caddy neu starten (`docker compose restart caddy`) |

Der Cisco-Trustpoint muss bei einer Server-Zertifikats-Erneuerung **nicht**
neu authentifiziert werden, solange sich der Root nicht ändert – der Cisco
vertraut ja der CA, nicht dem einzelnen Leaf-Zertifikat.

---

## 8. Zusammenfassung der Kernerkenntnisse

1. **Caddys automatische interne PKI ist für Legacy-Clients wie ältere
   Cisco-IOS-Versionen ungeeignet** (ECDSA-Intermediate, leeres Subject bei
   IP-Zertifikaten). Für solche Fälle: eigenes Zertifikat mit OpenSSL
   erstellen und als statisches Paar in Caddy laden.
2. **SNI ist bei vielen Embedded-/Netzwerk-Clients nicht vorhanden** –
   `default_sni` ist in solchen Setups praktisch Pflicht.
3. **Cipher-Suiten-Kompatibilität prüfen**, bevor man TLS-Probleme sucht:
   `show ip http client secure status` auf dem Cisco zeigt genau, was
   angeboten wird.
4. Docker-Image-Tags genau prüfen – `-builder-alpine` ist kein Server-Image.

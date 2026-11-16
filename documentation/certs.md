# Zertifikate

Dieses Dokument beschreibt, welche Zertifikatsdateien opnp4netbox benötigt, wofür sie dienen und wo sie liegen. Alle Dateien liegen standardmäßig in `backend/opnp4nb/static/`.

| Datei | Setting | Zweck |
|---|---|---|
| `ca.pem` | `CA_PEM_FILE` | Root-CA des Reverse Proxys, wird an das Gerät ausgeliefert |
| `ca.p7b` | `CA_TRUSTPOOL_FILE` | Optionaler Trustpool (PKCS#7), wird an das Gerät ausgeliefert |
| `sudi_certs/cisco_sudi_ca.pem` | `SUDI_CA_DIR` | Cisco-SUDI-CAs, werden bei jedem Start in die Tabelle `trusted_ca` importiert |

## 1. Root-CA des Reverse Proxys (`ca.pem`)

Die PnP-Verbindung läuft über HTTPS durch einen Reverse Proxy (siehe `caddy-cisco-pnp-setup.md`). Damit das Gerät dem Proxy vertraut, bekommt es die **Root-CA, die das Proxy-Zertifikat ausgestellt hat**.

- Auslieferung: `GET /ca/pem` (nur vom Gerät genutzt). Der Dateiname im Download ist `CA_PEM_DOWNLOAD_FILENAME`, weil das Gerät den Catalyst-Center-Namen erwartet.
- Die Datei muss ein PEM-Zertifikat sein. Eine Kette mit mehreren Zertifikaten wird ausgeliefert, aber mit einer Warnung im Log.
- Installation auf dem Gerät: Die Work `CERT_INSTALL` legt einen Trustpoint mit dem Label `CA_TRUSTPOINT_LABEL` (Default `opnp`) an. `CERT_REMOVE` entfernt ihn wieder.
- Beim Wechsel der Proxy-CA muss `ca.pem` ersetzt werden.

### Optional: Trustpool (`ca.p7b`)

`GET /ca/trustpool` liefert ein PKCS#7-Bundle (DER oder PEM) unverändert aus. Der Download-Name ist `CA_TRUSTPOOL_DOWNLOAD_FILENAME`.

## 2. Cisco SUDI-CAs (Tabelle `trusted_ca`)

Bei `DEVICE_AUTH` sendet der Server eine Challenge. Das Gerät signiert sie mit dem Schlüssel seines SUDI-Zertifikats (Secure Unique Device Identifier) und schickt Zertifikat und Signatur zurück. Der Server prüft:

1. Das Gerätezertifikat ist gültig und von einer vertrauten CA aus der Tabelle `trusted_ca` signiert.
2. Die Seriennummer im Zertifikat (`SN:`) passt zur UDI des Geräts.
3. Die Signatur über die Challenge stimmt (RSA, SHA256).

Bei einem Fehler wird der Flow abgebrochen (Schritt FAILED, Rest CANCELLED).

Die zeitliche Gültigkeitsprüfung des **Geräte-SUDI-Zertifikats** wird mit
`SUDI_CERT_VALIDITY_CHECK` gesteuert und ist standardmäßig deaktiviert, um mit
bekanntermaßen abgelaufenen Cisco-Gerätezertifikaten umgehen zu können. Bei
`true` werden `not_valid_before` und `not_valid_after` geprüft. Die Prüfung der
vertrauenswürdigen CA, der UDI-Seriennummer und der Challenge-Signatur bleibt
in beiden Einstellungen aktiv. Diese Einstellung ändert nicht die
Gültigkeitsprüfung beim Import vertrauter CA-Zertifikate.

`cisco_sudi_ca.pem` ist ein PEM-Bundle, also mehrere `-----BEGIN CERTIFICATE-----`-Blöcke hintereinander. Es enthält:

| Zertifikat | Aussteller | Gültig bis |
|---|---|---|
| `CN=Cisco Root CA 2099, O=Cisco` | selbst signiert | 2099-08-09 |
| `CN=High Assurance SUDI CA, O=Cisco` | Cisco Root CA 2099 | 2099-08-09 |

Die Zertifikate bezieht man von Cisco (PKI-Downloads). Ist die Tabelle leer, schlägt jede Prüfung fehl.

### Verwaltung der vertrauten CAs

Alles in der Tabelle wird zur Prüfung verwendet; Löschen entzieht das Vertrauen.

- **Import:** Bei jedem Start wird jede `*.pem` in `SUDI_CA_DIR` (Default `sudi_certs/`) importiert. Bekannte Zertifikate werden per Fingerprint übersprungen, jedes Zertifikat wird auf der Konsole gemeldet (imported, already present, skipped).
- **API** (Rolle Admin): `GET /api/v1/trusted-cas`, `POST /api/v1/trusted-cas` (Body `{"pem": "...", "name": "..."}`, ein Zertifikat oder ein Bundle; `name` gilt nur bei einem einzelnen Zertifikat), `DELETE /api/v1/trusted-cas/{id}`. Nur CA-Zertifikate (BasicConstraints) und nicht abgelaufene werden akzeptiert.

### Zertifikate auf dem Gerät

`show platform sudi certificate` zeigt die SUDI-Zertifikatskette des Geräts an, also das Gerätezertifikat und die dazugehörigen Root-Zertifikate.

`show crypto pki trustpoints` zeigt die Trustpoints, in denen die Cisco-CAs auf dem Gerät hinterlegt sind:

```
Switch#show crypto pki trustpoints
Trustpoint CISCO_IDEVID_SUDI:
    Subject Name:
    o=Cisco
    cn=High Assurance SUDI CA
    Certificate configured.

Trustpoint CISCO_IDEVID_SUDI0:
    Subject Name:
    cn=Cisco Root CA 2099
    o=Cisco
    Certificate configured.
```

| Trustpoint | Zertifikat | Entspricht in `cisco_sudi_ca.pem` |
|---|---|---|
| `CISCO_IDEVID_SUDI` | High Assurance SUDI CA | Zwischen-CA |
| `CISCO_IDEVID_SUDI0` | Cisco Root CA 2099 | Root |

Das sind dieselben CAs wie in `cisco_sudi_ca.pem`.

## Hinweise

- Das Gerätezertifikat im Beispiel (`example_data/response-devi-auth-C9200CX.xml`) ist von der High Assurance SUDI CA signiert und dadurch mit `cisco_sudi_ca.pem` prüfbar.
- Ob die Challenge als UTF-8-String mit PKCS1v15 signiert wird, ist mit einem echten Gerät noch zu bestätigen.

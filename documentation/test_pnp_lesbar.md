# PnP-Mitschnitt 1 (Start mitten in laufender Session)

Quelle: `1c05df57-test.pcapng` · 88 Nachrichten (44 Requests, 44 Responses) · nur XML-Bodies, IP/TCP/HTTP-Header weggelassen

**SEND** = Request (Gerät → Server) · **RECEIVE** = Response (Server → Gerät)

Legende: 🔑 Credentials (`usr`/`pwd`) · 🔄 sid neu/gewechselt · 🛡️ Geräte-Authentifizierung (device-auth) · ⚠️ `authRequired` wechselt

## Auswertung

### HTTP-Auth-Header

**Keine** `Authorization`-, `Proxy-Authorization`-, `Cookie`-, `Set-Cookie`- oder `WWW-Authenticate`-Header in allen Requests und Responses.
Der Mitschnitt liegt zwischen Caddy (Reverse Proxy) und Jetty auf Loopback – TLS ist dort bereits terminiert, TLS-Client-Zertifikate wären hier nicht sichtbar.

### 🔑 Credentials (wichtig)

Die Credentials stehen **nicht im HTTP-Header**, sondern als Attribute `usr` / `pwd` im Root-Element `<pnp …>` der **Server-Antworten** (Server → Gerät). Das Gerät sendet sie nie zurück. Es sind die Zugangsdaten, die das Gerät für die vom Server geschickten CLI-/Config-Aktionen verwenden soll. Im Mitschnitt stehen sie im **Klartext**.

- Werte: `usr="test"` / `pwd="test"`
- **Erstmals** in Nachricht **[54](#msg-54)** (16:21:32, `request:cli-exec`, Befehl: `copy running-config startup-config`)
- Davor kamen alle Server-Aktionen **ohne** Credentials (z. B. `show pnp stack-info`, `show version`, `show license summary`, `dir flash: | include bin|pkg`, `delete /force flash:dir_copy`, `dir flash: | redirect flash:dir_copy`)
- Ab Nachricht 54 tragen **alle** weiteren Server-Responses `usr`/`pwd` (außer den reinen `work-info`-Antworten mit `bye`): 54, 58, 62, 66, 70, 74, 78, 82, 86
- Nachricht 58 zusätzlich: `noCheckTime="180"` (`request:cli-config`: `hostname lkjljk`)
- Nachricht 62 zusätzlich: `noCheckTime="60"`, `postReloadPriv="ztd"` (`request:config-upgrade`)

- Das Gerät meldet `<authRequired>` in `deviceId`: zuerst `false`, ab Nachricht **61** `true` (16:21:46), direkt nach dem `cli-config` in Nachricht 58 (hostname lkjljk).

### 🔄 sid (Session-ID)

Der Server vergibt die sid in `<workInfo><sid>` der Antwort auf jeden `WORK-REQUEST`; das Gerät setzt sie danach als Attribut `sid="…"` am Root-Element `<pnp>` jeder Folgenachricht.

- Nachricht [04](#msg-04): sid gewechselt: `aa5bd170-84b6-49f3-b6e7-3d27bf912976`

### Zusammenhang sid ↔ Credentials

- Die **sid wechselt nur nach der `device-auth`-Challenge** (SUDI-Zertifikat, Challenge/Response im Body).
- Beim Start der Credentials (Nachricht 54) und beim Wechsel von `authRequired` (Nachricht 61) bleibt die sid **unverändert**. Beide Mechanismen sind voneinander unabhängig: sid = Session/Geräte-Identität, `usr`/`pwd` = CLI-Zugang.

## Übersicht

| # | Richtung | Zeit | Typ | Pfad/Status | sid | Credentials | Flags |
|---|---|---|---|---|---|---|---|
| [01](#msg-01) | SEND → | 16:20:19 | info:work-info | `POST /pnp/WORK-REQUEST` | d8f5c7c4… | – | 🔄 |
| [02](#msg-02) | ← RECEIVE | 16:20:20 | request:device-auth | `HTTP/1.1 200 OK` | – | – | 🛡️ |
| [03](#msg-03) | SEND → | 16:20:20 | response:device-auth | `POST /pnp/WORK-RESPONSE` | d8f5c7c4… | – | 🛡️ |
| [04](#msg-04) | ← RECEIVE | 16:20:20 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – | 🔄 |
| [05](#msg-05) | SEND → | 16:20:25 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – | 🔄🛡️ |
| [06](#msg-06) | ← RECEIVE | 16:20:25 | request:capability | `HTTP/1.1 200 OK` | – | – |  |
| [07](#msg-07) | SEND → | 16:20:25 | response:capability | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [08](#msg-08) | ← RECEIVE | 16:20:25 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [09](#msg-09) | SEND → | 16:20:30 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [10](#msg-10) | ← RECEIVE | 16:20:31 | request:device-info | `HTTP/1.1 200 OK` | – | – |  |
| [11](#msg-11) | SEND → | 16:20:31 | response:device-info | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [12](#msg-12) | ← RECEIVE | 16:20:31 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [13](#msg-13) | SEND → | 16:20:36 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [14](#msg-14) | ← RECEIVE | 16:20:36 | request:device-info | `HTTP/1.1 200 OK` | – | – |  |
| [15](#msg-15) | SEND → | 16:20:37 | response:device-info | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [16](#msg-16) | ← RECEIVE | 16:20:37 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [17](#msg-17) | SEND → | 16:20:42 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [18](#msg-18) | ← RECEIVE | 16:20:42 | request:capability | `HTTP/1.1 200 OK` | – | – |  |
| [19](#msg-19) | SEND → | 16:20:42 | response:capability | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [20](#msg-20) | ← RECEIVE | 16:20:42 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [21](#msg-21) | SEND → | 16:20:47 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [22](#msg-22) | ← RECEIVE | 16:20:47 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [23](#msg-23) | SEND → | 16:20:47 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [24](#msg-24) | ← RECEIVE | 16:20:48 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [25](#msg-25) | SEND → | 16:20:53 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [26](#msg-26) | ← RECEIVE | 16:20:53 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [27](#msg-27) | SEND → | 16:20:53 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [28](#msg-28) | ← RECEIVE | 16:20:53 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [29](#msg-29) | SEND → | 16:20:58 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [30](#msg-30) | ← RECEIVE | 16:20:58 | request:topology | `HTTP/1.1 200 OK` | – | – |  |
| [31](#msg-31) | SEND → | 16:20:58 | response:topology | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [32](#msg-32) | ← RECEIVE | 16:20:59 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [33](#msg-33) | SEND → | 16:21:04 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [34](#msg-34) | ← RECEIVE | 16:21:04 | request:interface-info | `HTTP/1.1 200 OK` | – | – |  |
| [35](#msg-35) | SEND → | 16:21:04 | response:interface-info | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [36](#msg-36) | ← RECEIVE | 16:21:04 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [37](#msg-37) | SEND → | 16:21:09 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [38](#msg-38) | ← RECEIVE | 16:21:09 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [39](#msg-39) | SEND → | 16:21:09 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [40](#msg-40) | ← RECEIVE | 16:21:09 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [41](#msg-41) | SEND → | 16:21:14 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [42](#msg-42) | ← RECEIVE | 16:21:15 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [43](#msg-43) | SEND → | 16:21:15 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [44](#msg-44) | ← RECEIVE | 16:21:15 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [45](#msg-45) | SEND → | 16:21:20 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [46](#msg-46) | ← RECEIVE | 16:21:21 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [47](#msg-47) | SEND → | 16:21:21 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [48](#msg-48) | ← RECEIVE | 16:21:21 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [49](#msg-49) | SEND → | 16:21:26 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [50](#msg-50) | ← RECEIVE | 16:21:26 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [51](#msg-51) | SEND → | 16:21:27 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [52](#msg-52) | ← RECEIVE | 16:21:27 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [53](#msg-53) | SEND → | 16:21:32 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [54](#msg-54) | ← RECEIVE | 16:21:32 | request:cli-exec | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [55](#msg-55) | SEND → | 16:21:35 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [56](#msg-56) | ← RECEIVE | 16:21:35 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [57](#msg-57) | SEND → | 16:21:40 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [58](#msg-58) | ← RECEIVE | 16:21:40 | request:cli-config | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [59](#msg-59) | SEND → | 16:21:40 | response:cli-config | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [60](#msg-60) | ← RECEIVE | 16:21:41 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [61](#msg-61) | SEND → | 16:21:46 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – | ⚠️ |
| [62](#msg-62) | ← RECEIVE | 16:21:46 | request:config-upgrade | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [63](#msg-63) | SEND → | 16:21:54 | response:config-upgrade | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [64](#msg-64) | ← RECEIVE | 16:21:54 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [65](#msg-65) | SEND → | 16:21:59 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [66](#msg-66) | ← RECEIVE | 16:22:01 | request:device-info | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [67](#msg-67) | SEND → | 16:22:01 | response:device-info | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [68](#msg-68) | ← RECEIVE | 16:22:01 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [69](#msg-69) | SEND → | 16:22:06 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [70](#msg-70) | ← RECEIVE | 16:22:07 | request:interface-info | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [71](#msg-71) | SEND → | 16:22:07 | response:interface-info | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [72](#msg-72) | ← RECEIVE | 16:22:07 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [73](#msg-73) | SEND → | 16:22:12 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [74](#msg-74) | ← RECEIVE | 16:22:12 | request:topology | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [75](#msg-75) | SEND → | 16:22:12 | response:topology | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [76](#msg-76) | ← RECEIVE | 16:22:13 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [77](#msg-77) | SEND → | 16:22:18 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [78](#msg-78) | ← RECEIVE | 16:22:18 | request:cli-exec | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [79](#msg-79) | SEND → | 16:22:18 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [80](#msg-80) | ← RECEIVE | 16:22:19 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [81](#msg-81) | SEND → | 16:22:24 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [82](#msg-82) | ← RECEIVE | 16:22:24 | request:cli-exec | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [83](#msg-83) | SEND → | 16:22:25 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [84](#msg-84) | ← RECEIVE | 16:22:26 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |
| [85](#msg-85) | SEND → | 16:22:31 | info:work-info | `POST /pnp/WORK-REQUEST` | aa5bd170… | – |  |
| [86](#msg-86) | ← RECEIVE | 16:22:31 | request:backoff | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [87](#msg-87) | SEND → | 16:22:31 | response:backoff | `POST /pnp/WORK-RESPONSE` | aa5bd170… | – |  |
| [88](#msg-88) | ← RECEIVE | 16:22:31 | info:work-info | `HTTP/1.1 200 OK` | → aa5bd170… | – |  |

---

<a id="msg-01"></a>
## 01 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:20:19.515 (+0.000 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I17-P450-T199672-18` |
| 🔄 sid | Attribut `sid="d8f5c7c4-5622-443b-bc68-a1624a600e63"` – sid gesetzt (Mitschnitt beginnt mitten in einer laufenden Session) |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="d8f5c7c4-5622-443b-bc68-a1624a600e63">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I17-P450-T199672-18">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="d8f5c7c4-5622-443b-bc68-a1624a600e63">
        <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I16-P450-T194208-17" success="1">
          <supportedCapabilities>
            <capability>cisco:pnp:backoff</capability>
            <capability>cisco:pnp:capability</capability>
            <capability>cisco:pnp:certificate-install</capability>
            <capability>cisco:pnp:cli-config</capability>
            <capability>cisco:pnp:cli-exec</capability>
            <capability>cisco:pnp:config-upgrade</capability>
            <capability>cisco:pnp:device-auth</capability>
            <capability>cisco:pnp:device-id-cert</capability>
            <capability>cisco:pnp:device-info</capability>
            <capability>cisco:pnp:device-setup</capability>
            <capability>cisco:pnp:eem-proxy</capability>
            <capability>cisco:pnp:fault</capability>
            <capability>cisco:pnp:file-transfer</capability>
            <capability>cisco:pnp:image-install</capability>
            <capability>cisco:pnp:interface-info</capability>
            <capability>cisco:pnp:licensing</capability>
            <capability>cisco:pnp:monitor</capability>
            <capability>cisco:pnp:napp</capability>
            <capability>cisco:pnp:napp-notify</capability>
            <capability>cisco:pnp:napp-server</capability>
            <capability>cisco:pnp:redirection</capability>
            <capability>cisco:pnp:reload</capability>
            <capability>cisco:pnp:script</capability>
            <capability>cisco:pnp:smu</capability>
            <capability>cisco:pnp:snmp</capability>
            <capability>cisco:pnp:snooping</capability>
            <capability>cisco:pnp:syslog</capability>
            <capability>cisco:pnp:tag</capability>
            <capability>cisco:pnp:token-auth</capability>
            <capability>cisco:pnp:topology</capability>
            <capability>cisco:pnp:work-info</capability>
          </supportedCapabilities>
          <supportedFeatures>
            <feature>cisco:pnp:certificate-checksum-filesize</feature>
            <feature>cisco:pnp:cco-backoff</feature>
            <feature>cisco:pnp:config-inline</feature>
            <feature>cisco:pnp:config-rollback</feature>
            <feature>cisco:pnp:config-upgrade-checksum-filesize</feature>
            <feature>cisco:pnp:device-mode-info</feature>
            <feature>cisco:pnp:filetransfer-checksum-filesize</feature>
            <feature>cisco:pnp:image-install-checksum-filesize</feature>
            <feature>cisco:pnp:monitor-ack-notifications</feature>
            <feature>cisco:pnp:monitor-clear-all-watches</feature>
            <feature>cisco:pnp:monitor-show-summary</feature>
            <feature>cisco:pnp:pnp-reset</feature>
            <feature>cisco:pnp:python-scripting</feature>
            <feature>cisco:pnp:script-arguments</feature>
            <feature>cisco:pnp:script-checksum-filesize</feature>
            <feature>cisco:pnp:script-inline</feature>
            <feature>cisco:pnp:script-service-log</feature>
            <feature>cisco:pnp:service-log</feature>
            <feature>cisco:pnp:smu-checksum-filesize</feature>
            <feature>cisco:pnp:tcl-scripting</feature>
            <feature>cisco:pnp:stack-info</feature>
            <feature>cisco:pnp:stack-renumbering</feature>
            <feature>cisco:pnp:beacon-info</feature>
            <feature>cisco:pnp:vbond-controller</feature>
            <feature>cisco:pnp:image-verify</feature>
            <feature>cisco:pnp:wlc-install-mode</feature>
            <feature>cisco:pnp:auto-mode-change-to-install-mode</feature>
            <feature>cisco:pnp:wlc-model-based-image-upgrade</feature>
            <feature>cisco:pnp:install-commit-remove</feature>
            <feature>cisco:pnp:file-transfer-notification-v3</feature>
            <feature>cisco:pnp:multi-redirection</feature>
            <feature>cisco:pnp:cco-device-auth-mitm-check</feature>
            <feature>cisco:pnp:hello-source-interface</feature>
            <feature>cisco:pnp:service-cli-enable-act2-sudi</feature>
          </supportedFeatures>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-02"></a>
## 02 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:20.022 (+0.508 s)*

| Info | Wert |
|---|---|
| Typ | `request:device-auth` |
| Correlator | `CiscoPnP-1.0-R35.201014-I17-P450-T199672-18` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| 🛡️ Challenge | `2c93d68d-2992-4e6c-b756-65c7d990648f` (Server fordert device-auth an) |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:device-auth" correlator="CiscoPnP-1.0-R35.201014-I17-P450-T199672-18">
    <deviceAuth>
      <challenge-request>2c93d68d-2992-4e6c-b756-65c7d990648f</challenge-request>
      <encryption-method>RSA</encryption-method>
      <hash-method>SHA256</hash-method>
    </deviceAuth>
  </request>
</pnp>
```

<a id="msg-03"></a>
## 03 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:20:20.287 (+0.772 s)*

| Info | Wert |
|---|---|
| Typ | `response:device-auth` |
| Correlator | `CiscoPnP-1.0-R35.201014-I17-P450-T199672-18` |
| 🔄 sid | Attribut `sid="d8f5c7c4-5622-443b-bc68-a1624a600e63"` – sid unverändert |
| 🛡️ Challenge-Response | 344 Zeichen, SUDI-Zertifikat mitgesendet: ja |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="d8f5c7c4-5622-443b-bc68-a1624a600e63">
  <response xmlns="urn:cisco:pnp:device-auth" correlator="CiscoPnP-1.0-R35.201014-I17-P450-T199672-18" success="1">
    <auth>
      <challenge-response>H+Ki19IhdLOjV5N6wW+y39xPhWJculonNJuKBJXwIogJmS1Vfv1+Nn+KNEODnMN63gvz/9dAboK6PShDjQc0J/r+lBETEBfaNfDL2fCIQJOzk7Ep6buI9UgOPPkM0n5wtmbWCvkmGrHPgKTcK37OZmHFIY4zwWnrrLijCTTR2llzRxVBTwPuAv5o8v9gD6zYSfvWyN1U7nPoDtoKL3doiIjPLMhKUfDBlYqc7nwkXZeaOfpoygk6hYXNkm7D57KBmg5gXjkkTWnVJA0UfZk1rNw3uxUlkv1ns6qcea71/PX4G/L1XqiOjZ43pbt01+I96XAcmDqcpojt1R+3CryuUA==</challenge-response>
      <sudi-cert>LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCk1JSUQyVENDQXNHZ0F3SUJBZ0lLQ0FpUU4zQkVLSmhlcHpBTkJna3Foa2lHOXcwQkFRc0ZBREF4TVI4d0hRWUQKVlFRREV4WklhV2RvSUVGemMzVnlZVzVqWlNCVFZVUkpJRU5CTVE0d0RBWURWUVFLRXdWRGFYTmpiekFnRncweQpOVEF5TWpBeE9ERXlORGhhR0E4eU1EazVNRGd3T1RJd05UZ3lObG93Y1RFck1Da0dBMVVFQlJNaVVFbEVPa001Ck1qQXdRMWd0T0ZBdE1sZ3lSeUJUVGpwR1NrTXlPVEE0TVVjeVdERU9NQXdHQTFVRUNoTUZRMmx6WTI4eEdEQVcKQmdOVkJBc1REMEZEVkMweUlFeHBkR1VnVTFWRVNURVlNQllHQTFVRUF4TVBRemt5TURCRFdDMDRVQzB5V0RKSApNSUlCSWpBTkJna3Foa2lHOXcwQkFRRUZBQU9DQVE4QU1JSUJDZ0tDQVFFQXFXZDFPSUxZUm1QbXpDTEU1QnhHCnNJSFlra3ZuTlZ6VURyc2Y1OFo1VCsvSlRvK09Yb3VDZU9EdUwwaDJUc0xueGJWNkdSY28zbmRGWUhjYWt1REgKUjA2eUtucDR2aEtraWthdXY4emhoU25ZR3JhU2xaYU1LMUNUY0RhOCtqdURUMDVhbThLaEJURDErbGhNS3BkTQpLWWpSM0FESWNadXhMUXBLUE1xV2FlM2Zpb29WU3lYZlpHVW1neTRxdGJSRmJwc0c3MEdyTjc3WGw5YUtCeUNZCjl4VDl1OFFKR3pyL0htbHBVTThKOEorZDhOblJXcFBXNXRRb002bVZYLy9DRFlBU2ZiVjRXYlR3RklhajBiYjMKZHpFVHBVYlVsZEk5VW91MXZSbkx5ZjRWYUEwVm9semFKWHJLNGdDTEJxMWgrZERUejlmTyt5VTk0SUNZM3E0WAp6UUlEQVFBQm80R3dNSUd0TUE0R0ExVWREd0VCL3dRRUF3SUY0REFNQmdOVkhSTUJBZjhFQWpBQU1COEdBMVVkCkl3UVlNQmFBRk9wcm83bkJFNWQrRy9zNmpXaGdCemxmaDBqNk1FMEdBMVVkRVFSR01FU2dRZ1lKS3dZQkJBRUoKRlFJRG9EVVRNME5vYVhCSlJEMUZWWE40VG1kWmFITXdSVEpKUlZGRlFVRmpRVUZCUVVGQlFVRkJRVUZCUVVGQgpRVUZCUVVGQlFVRkJQVEFkQmdOVkhRNEVGZ1FVcHFrVDg1MGFHVEkzNDVWUkpHVld1Mk9vQnlrd0RRWUpLb1pJCmh2Y05BUUVMQlFBRGdnRUJBRG9oQUEwQTBhOXNqUlhLWGR2NmVJMXVraEsxUytUL3BiRnFqcXEvZTlTWVhFQy8KNkNiNTJjU3c2OWs0N1JLWW83VHB3S0pTTFZXaHV0c3hzZk15REFHMERoWmRubWV6djlKMVhESWZwL1RGckphZwpSOGRYbjdtUUlnUzE5bVZCd1E5QStwbU1uOWY0Q0tOMXNDNTFjMzJzeE91OVFWbGR1RjJlUmZtYnAzZFppSGwxCjJ5VVdVcFlGaCtsZ240YzNOeDMvSW84NFVmK0xsbThTZFZoNmttVmVCdE1weDQvNkFQMHFqV2p1cnRoZUthYzIKQ1dXTHgzeG9GWGNSSFl5YXhOcnZWUVZTOG9hZGdVbXY2NWdRRUhyblk5WlZNRS9JN3M1VXlxY0JtZHM4am1CRgorRDAra0V2SWxhYk5sR3BnVWlhaE9YS2l0a3FETEU1MmkvUVFUdnc9Ci0tLS0tRU5EIENFUlRJRklDQVRFLS0tLS0K</sudi-cert>
      <encryption-method>RSA</encryption-method>
      <hashing-method>SHA256</hashing-method>
    </auth>
  </response>
</pnp>
```

<a id="msg-04"></a>
## 04 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:20.470 (+0.956 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I17-P450-T199672-18` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server vergibt NEUE sid (vorher d8f5c7c4…) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I17-P450-T199672-18">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-05"></a>
## 05 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:20:25.475 (+5.960 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I18-P450-T745796-19` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid ERSTMALS verwendet – übernommen aus vorheriger Server-Antwort |
| authRequired (Gerät) | `false` |
| 🛡️ Challenge-Response | 344 Zeichen, SUDI-Zertifikat mitgesendet: ja |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I18-P450-T745796-19">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="d8f5c7c4-5622-443b-bc68-a1624a600e63">
        <response xmlns="urn:cisco:pnp:device-auth" correlator="CiscoPnP-1.0-R35.201014-I17-P450-T199672-18" success="1">
          <auth>
            <challenge-response>H+Ki19IhdLOjV5N6wW+y39xPhWJculonNJuKBJXwIogJmS1Vfv1+Nn+KNEODnMN63gvz/9dAboK6PShDjQc0J/r+lBETEBfaNfDL2fCIQJOzk7Ep6buI9UgOPPkM0n5wtmbWCvkmGrHPgKTcK37OZmHFIY4zwWnrrLijCTTR2llzRxVBTwPuAv5o8v9gD6zYSfvWyN1U7nPoDtoKL3doiIjPLMhKUfDBlYqc7nwkXZeaOfpoygk6hYXNkm7D57KBmg5gXjkkTWnVJA0UfZk1rNw3uxUlkv1ns6qcea71/PX4G/L1XqiOjZ43pbt01+I96XAcmDqcpojt1R+3CryuUA==</challenge-response>
            <sudi-cert>LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCk1JSUQyVENDQXNHZ0F3SUJBZ0lLQ0FpUU4zQkVLSmhlcHpBTkJna3Foa2lHOXcwQkFRc0ZBREF4TVI4d0hRWUQKVlFRREV4WklhV2RvSUVGemMzVnlZVzVqWlNCVFZVUkpJRU5CTVE0d0RBWURWUVFLRXdWRGFYTmpiekFnRncweQpOVEF5TWpBeE9ERXlORGhhR0E4eU1EazVNRGd3T1RJd05UZ3lObG93Y1RFck1Da0dBMVVFQlJNaVVFbEVPa001Ck1qQXdRMWd0T0ZBdE1sZ3lSeUJUVGpwR1NrTXlPVEE0TVVjeVdERU9NQXdHQTFVRUNoTUZRMmx6WTI4eEdEQVcKQmdOVkJBc1REMEZEVkMweUlFeHBkR1VnVTFWRVNURVlNQllHQTFVRUF4TVBRemt5TURCRFdDMDRVQzB5V0RKSApNSUlCSWpBTkJna3Foa2lHOXcwQkFRRUZBQU9DQVE4QU1JSUJDZ0tDQVFFQXFXZDFPSUxZUm1QbXpDTEU1QnhHCnNJSFlra3ZuTlZ6VURyc2Y1OFo1VCsvSlRvK09Yb3VDZU9EdUwwaDJUc0xueGJWNkdSY28zbmRGWUhjYWt1REgKUjA2eUtucDR2aEtraWthdXY4emhoU25ZR3JhU2xaYU1LMUNUY0RhOCtqdURUMDVhbThLaEJURDErbGhNS3BkTQpLWWpSM0FESWNadXhMUXBLUE1xV2FlM2Zpb29WU3lYZlpHVW1neTRxdGJSRmJwc0c3MEdyTjc3WGw5YUtCeUNZCjl4VDl1OFFKR3pyL0htbHBVTThKOEorZDhOblJXcFBXNXRRb002bVZYLy9DRFlBU2ZiVjRXYlR3RklhajBiYjMKZHpFVHBVYlVsZEk5VW91MXZSbkx5ZjRWYUEwVm9semFKWHJLNGdDTEJxMWgrZERUejlmTyt5VTk0SUNZM3E0WAp6UUlEQVFBQm80R3dNSUd0TUE0R0ExVWREd0VCL3dRRUF3SUY0REFNQmdOVkhSTUJBZjhFQWpBQU1COEdBMVVkCkl3UVlNQmFBRk9wcm83bkJFNWQrRy9zNmpXaGdCemxmaDBqNk1FMEdBMVVkRVFSR01FU2dRZ1lKS3dZQkJBRUoKRlFJRG9EVVRNME5vYVhCSlJEMUZWWE40VG1kWmFITXdSVEpKUlZGRlFVRmpRVUZCUVVGQlFVRkJRVUZCUVVGQgpRVUZCUVVGQlFVRkJQVEFkQmdOVkhRNEVGZ1FVcHFrVDg1MGFHVEkzNDVWUkpHVld1Mk9vQnlrd0RRWUpLb1pJCmh2Y05BUUVMQlFBRGdnRUJBRG9oQUEwQTBhOXNqUlhLWGR2NmVJMXVraEsxUytUL3BiRnFqcXEvZTlTWVhFQy8KNkNiNTJjU3c2OWs0N1JLWW83VHB3S0pTTFZXaHV0c3hzZk15REFHMERoWmRubWV6djlKMVhESWZwL1RGckphZwpSOGRYbjdtUUlnUzE5bVZCd1E5QStwbU1uOWY0Q0tOMXNDNTFjMzJzeE91OVFWbGR1RjJlUmZtYnAzZFppSGwxCjJ5VVdVcFlGaCtsZ240YzNOeDMvSW84NFVmK0xsbThTZFZoNmttVmVCdE1weDQvNkFQMHFqV2p1cnRoZUthYzIKQ1dXTHgzeG9GWGNSSFl5YXhOcnZWUVZTOG9hZGdVbXY2NWdRRUhyblk5WlZNRS9JN3M1VXlxY0JtZHM4am1CRgorRDAra0V2SWxhYk5sR3BnVWlhaE9YS2l0a3FETEU1MmkvUVFUdnc9Ci0tLS0tRU5EIENFUlRJRklDQVRFLS0tLS0K</sudi-cert>
            <encryption-method>RSA</encryption-method>
            <hashing-method>SHA256</hashing-method>
          </auth>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-06"></a>
## 06 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:25.646 (+6.132 s)*

| Info | Wert |
|---|---|
| Typ | `request:capability` |
| Correlator | `CiscoPnP-1.0-R35.201014-I18-P450-T745796-19` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I18-P450-T745796-19"/>
</pnp>
```

<a id="msg-07"></a>
## 07 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:20:25.652 (+6.138 s)*

| Info | Wert |
|---|---|
| Typ | `response:capability` |
| Correlator | `CiscoPnP-1.0-R35.201014-I18-P450-T745796-19` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I18-P450-T745796-19" success="1">
    <supportedCapabilities>
      <capability>cisco:pnp:backoff</capability>
      <capability>cisco:pnp:capability</capability>
      <capability>cisco:pnp:certificate-install</capability>
      <capability>cisco:pnp:cli-config</capability>
      <capability>cisco:pnp:cli-exec</capability>
      <capability>cisco:pnp:config-upgrade</capability>
      <capability>cisco:pnp:device-auth</capability>
      <capability>cisco:pnp:device-id-cert</capability>
      <capability>cisco:pnp:device-info</capability>
      <capability>cisco:pnp:device-setup</capability>
      <capability>cisco:pnp:eem-proxy</capability>
      <capability>cisco:pnp:fault</capability>
      <capability>cisco:pnp:file-transfer</capability>
      <capability>cisco:pnp:image-install</capability>
      <capability>cisco:pnp:interface-info</capability>
      <capability>cisco:pnp:licensing</capability>
      <capability>cisco:pnp:monitor</capability>
      <capability>cisco:pnp:napp</capability>
      <capability>cisco:pnp:napp-notify</capability>
      <capability>cisco:pnp:napp-server</capability>
      <capability>cisco:pnp:redirection</capability>
      <capability>cisco:pnp:reload</capability>
      <capability>cisco:pnp:script</capability>
      <capability>cisco:pnp:smu</capability>
      <capability>cisco:pnp:snmp</capability>
      <capability>cisco:pnp:snooping</capability>
      <capability>cisco:pnp:syslog</capability>
      <capability>cisco:pnp:tag</capability>
      <capability>cisco:pnp:token-auth</capability>
      <capability>cisco:pnp:topology</capability>
      <capability>cisco:pnp:work-info</capability>
    </supportedCapabilities>
    <supportedFeatures>
      <feature>cisco:pnp:certificate-checksum-filesize</feature>
      <feature>cisco:pnp:cco-backoff</feature>
      <feature>cisco:pnp:config-inline</feature>
      <feature>cisco:pnp:config-rollback</feature>
      <feature>cisco:pnp:config-upgrade-checksum-filesize</feature>
      <feature>cisco:pnp:device-mode-info</feature>
      <feature>cisco:pnp:filetransfer-checksum-filesize</feature>
      <feature>cisco:pnp:image-install-checksum-filesize</feature>
      <feature>cisco:pnp:monitor-ack-notifications</feature>
      <feature>cisco:pnp:monitor-clear-all-watches</feature>
      <feature>cisco:pnp:monitor-show-summary</feature>
      <feature>cisco:pnp:pnp-reset</feature>
      <feature>cisco:pnp:python-scripting</feature>
      <feature>cisco:pnp:script-arguments</feature>
      <feature>cisco:pnp:script-checksum-filesize</feature>
      <feature>cisco:pnp:script-inline</feature>
      <feature>cisco:pnp:script-service-log</feature>
      <feature>cisco:pnp:service-log</feature>
      <feature>cisco:pnp:smu-checksum-filesize</feature>
      <feature>cisco:pnp:tcl-scripting</feature>
      <feature>cisco:pnp:stack-info</feature>
      <feature>cisco:pnp:stack-renumbering</feature>
      <feature>cisco:pnp:beacon-info</feature>
      <feature>cisco:pnp:vbond-controller</feature>
      <feature>cisco:pnp:image-verify</feature>
      <feature>cisco:pnp:wlc-install-mode</feature>
      <feature>cisco:pnp:auto-mode-change-to-install-mode</feature>
      <feature>cisco:pnp:wlc-model-based-image-upgrade</feature>
      <feature>cisco:pnp:install-commit-remove</feature>
      <feature>cisco:pnp:file-transfer-notification-v3</feature>
      <feature>cisco:pnp:multi-redirection</feature>
      <feature>cisco:pnp:cco-device-auth-mitm-check</feature>
      <feature>cisco:pnp:hello-source-interface</feature>
      <feature>cisco:pnp:service-cli-enable-act2-sudi</feature>
    </supportedFeatures>
  </response>
</pnp>
```

<a id="msg-08"></a>
## 08 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:25.824 (+6.309 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I18-P450-T745796-19` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I18-P450-T745796-19">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-09"></a>
## 09 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:20:30.833 (+11.318 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I19-P450-T751152-20` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I19-P450-T751152-20">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I18-P450-T745796-19" success="1">
          <supportedCapabilities>
            <capability>cisco:pnp:backoff</capability>
            <capability>cisco:pnp:capability</capability>
            <capability>cisco:pnp:certificate-install</capability>
            <capability>cisco:pnp:cli-config</capability>
            <capability>cisco:pnp:cli-exec</capability>
            <capability>cisco:pnp:config-upgrade</capability>
            <capability>cisco:pnp:device-auth</capability>
            <capability>cisco:pnp:device-id-cert</capability>
            <capability>cisco:pnp:device-info</capability>
            <capability>cisco:pnp:device-setup</capability>
            <capability>cisco:pnp:eem-proxy</capability>
            <capability>cisco:pnp:fault</capability>
            <capability>cisco:pnp:file-transfer</capability>
            <capability>cisco:pnp:image-install</capability>
            <capability>cisco:pnp:interface-info</capability>
            <capability>cisco:pnp:licensing</capability>
            <capability>cisco:pnp:monitor</capability>
            <capability>cisco:pnp:napp</capability>
            <capability>cisco:pnp:napp-notify</capability>
            <capability>cisco:pnp:napp-server</capability>
            <capability>cisco:pnp:redirection</capability>
            <capability>cisco:pnp:reload</capability>
            <capability>cisco:pnp:script</capability>
            <capability>cisco:pnp:smu</capability>
            <capability>cisco:pnp:snmp</capability>
            <capability>cisco:pnp:snooping</capability>
            <capability>cisco:pnp:syslog</capability>
            <capability>cisco:pnp:tag</capability>
            <capability>cisco:pnp:token-auth</capability>
            <capability>cisco:pnp:topology</capability>
            <capability>cisco:pnp:work-info</capability>
          </supportedCapabilities>
          <supportedFeatures>
            <feature>cisco:pnp:certificate-checksum-filesize</feature>
            <feature>cisco:pnp:cco-backoff</feature>
            <feature>cisco:pnp:config-inline</feature>
            <feature>cisco:pnp:config-rollback</feature>
            <feature>cisco:pnp:config-upgrade-checksum-filesize</feature>
            <feature>cisco:pnp:device-mode-info</feature>
            <feature>cisco:pnp:filetransfer-checksum-filesize</feature>
            <feature>cisco:pnp:image-install-checksum-filesize</feature>
            <feature>cisco:pnp:monitor-ack-notifications</feature>
            <feature>cisco:pnp:monitor-clear-all-watches</feature>
            <feature>cisco:pnp:monitor-show-summary</feature>
            <feature>cisco:pnp:pnp-reset</feature>
            <feature>cisco:pnp:python-scripting</feature>
            <feature>cisco:pnp:script-arguments</feature>
            <feature>cisco:pnp:script-checksum-filesize</feature>
            <feature>cisco:pnp:script-inline</feature>
            <feature>cisco:pnp:script-service-log</feature>
            <feature>cisco:pnp:service-log</feature>
            <feature>cisco:pnp:smu-checksum-filesize</feature>
            <feature>cisco:pnp:tcl-scripting</feature>
            <feature>cisco:pnp:stack-info</feature>
            <feature>cisco:pnp:stack-renumbering</feature>
            <feature>cisco:pnp:beacon-info</feature>
            <feature>cisco:pnp:vbond-controller</feature>
            <feature>cisco:pnp:image-verify</feature>
            <feature>cisco:pnp:wlc-install-mode</feature>
            <feature>cisco:pnp:auto-mode-change-to-install-mode</feature>
            <feature>cisco:pnp:wlc-model-based-image-upgrade</feature>
            <feature>cisco:pnp:install-commit-remove</feature>
            <feature>cisco:pnp:file-transfer-notification-v3</feature>
            <feature>cisco:pnp:multi-redirection</feature>
            <feature>cisco:pnp:cco-device-auth-mitm-check</feature>
            <feature>cisco:pnp:hello-source-interface</feature>
            <feature>cisco:pnp:service-cli-enable-act2-sudi</feature>
          </supportedFeatures>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-10"></a>
## 10 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:31.508 (+11.994 s)*

| Info | Wert |
|---|---|
| Typ | `request:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I19-P450-T751152-20` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I19-P450-T751152-20">
    <deviceInfo type="all"/>
  </request>
</pnp>
```

<a id="msg-11"></a>
## 11 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:20:31.568 (+12.053 s)*

| Info | Wert |
|---|---|
| Typ | `response:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I19-P450-T751152-20` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I19-P450-T751152-20" success="1">
    <thisProfileName>test</thisProfileName>
    <udi>
      <primary-chassis>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</primary-chassis>
    </udi>
    <imageInfo>
      <versionString>17.18.4</versionString>
      <imageFile>flash:packages.conf</imageFile>
      <imageHash/>
      <returnToRomReason>Reload Command</returnToRomReason>
      <bootVariable>flash:packages.conf;</bootVariable>
      <bootLdrVariable/>
      <configVariable/>
      <configReg>0x102</configReg>
      <configRegNext/>
    </imageInfo>
    <hardwareInfo>
      <hostname>Switch</hostname>
      <vendor>cisco</vendor>
      <platformName>C9200CX-8P-2X2G</platformName>
      <processorType>ARM64</processorType>
      <hwRevision/>
      <mainMemSize>644666856</mainMemSize>
      <ioMemSize>3145264</ioMemSize>
      <boardId>REMOVED_SECRET_20</boardId>
      <boardReworkId/>
      <processorRev/>
      <midplaneVersion/>
      <location/>
      <deviceType/>
    </hardwareInfo>
    <fileSystemList>
      <fileSystem name="crashinfo" type="disk" size="825638912" freespace="745443328" readable="true" writable="false"/>
      <fileSystem name="flash" type="disk" size="4967505920" freespace="2608480256" readable="true" writable="true"/>
      <fileSystem name="webui" type="disk" size="1319133184" freespace="1230450688" readable="true" writable="false"/>
      <fileSystem name="nvram" type="nvram" size="2097152" freespace="2086096" readable="true" writable="false"/>
    </fileSystemList>
    <profileInfo>
      <profile profile-name="test" discovery-created="false" created-by="User">
        <primary-server>
          <protocol>https</protocol>
          <server-address>
            <ipv4>192.168.178.70</ipv4>
            <port>443</port>
          </server-address>
        </primary-server>
      </profile>
    </profileInfo>
    <stackInfo>
      <stackable>false</stackable>
    </stackInfo>
    <deviceModeInfo>
      <isControllerManaged>false</isControllerManaged>
      <mustReloadToChange>false</mustReloadToChange>
      <initialDeviceMode>autonomous</initialDeviceMode>
      <newDeviceMode>autonomous</newDeviceMode>
    </deviceModeInfo>
  </response>
</pnp>
```

<a id="msg-12"></a>
## 12 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:31.778 (+12.264 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I19-P450-T751152-20` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I19-P450-T751152-20">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-13"></a>
## 13 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:20:36.783 (+17.268 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I20-P450-T757104-21` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I20-P450-T757104-21">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I19-P450-T751152-20" success="1">
          <thisProfileName>test</thisProfileName>
          <udi>
            <primary-chassis>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</primary-chassis>
          </udi>
          <imageInfo>
            <versionString>17.18.4</versionString>
            <imageFile>flash:packages.conf</imageFile>
            <imageHash/>
            <returnToRomReason>Reload Command</returnToRomReason>
            <bootVariable>flash:packages.conf;</bootVariable>
            <bootLdrVariable/>
            <configVariable/>
            <configReg>0x102</configReg>
            <configRegNext/>
          </imageInfo>
          <hardwareInfo>
            <hostname>Switch</hostname>
            <vendor>cisco</vendor>
            <platformName>C9200CX-8P-2X2G</platformName>
            <processorType>ARM64</processorType>
            <hwRevision/>
            <mainMemSize>644666856</mainMemSize>
            <ioMemSize>3145264</ioMemSize>
            <boardId>REMOVED_SECRET_20</boardId>
            <boardReworkId/>
            <processorRev/>
            <midplaneVersion/>
            <location/>
            <deviceType/>
          </hardwareInfo>
          <fileSystemList>
            <fileSystem name="crashinfo" type="disk" size="825638912" freespace="745443328" readable="true" writable="false"/>
            <fileSystem name="flash" type="disk" size="4967505920" freespace="2608480256" readable="true" writable="true"/>
            <fileSystem name="webui" type="disk" size="1319133184" freespace="1230450688" readable="true" writable="false"/>
            <fileSystem name="nvram" type="nvram" size="2097152" freespace="2086096" readable="true" writable="false"/>
          </fileSystemList>
          <profileInfo>
            <profile profile-name="test" discovery-created="false" created-by="User">
              <primary-server>
                <protocol>https</protocol>
                <server-address>
                  <ipv4>192.168.178.70</ipv4>
                  <port>443</port>
                </server-address>
              </primary-server>
            </profile>
          </profileInfo>
          <stackInfo>
            <stackable>false</stackable>
          </stackInfo>
          <deviceModeInfo>
            <isControllerManaged>false</isControllerManaged>
            <mustReloadToChange>false</mustReloadToChange>
            <initialDeviceMode>autonomous</initialDeviceMode>
            <newDeviceMode>autonomous</newDeviceMode>
          </deviceModeInfo>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-14"></a>
## 14 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:36.968 (+17.453 s)*

| Info | Wert |
|---|---|
| Typ | `request:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I20-P450-T757104-21` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I20-P450-T757104-21">
    <deviceInfo type="all"/>
  </request>
</pnp>
```

<a id="msg-15"></a>
## 15 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:20:37.021 (+17.506 s)*

| Info | Wert |
|---|---|
| Typ | `response:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I20-P450-T757104-21` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I20-P450-T757104-21" success="1">
    <thisProfileName>test</thisProfileName>
    <udi>
      <primary-chassis>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</primary-chassis>
    </udi>
    <imageInfo>
      <versionString>17.18.4</versionString>
      <imageFile>flash:packages.conf</imageFile>
      <imageHash/>
      <returnToRomReason>Reload Command</returnToRomReason>
      <bootVariable>flash:packages.conf;</bootVariable>
      <bootLdrVariable/>
      <configVariable/>
      <configReg>0x102</configReg>
      <configRegNext/>
    </imageInfo>
    <hardwareInfo>
      <hostname>Switch</hostname>
      <vendor>cisco</vendor>
      <platformName>C9200CX-8P-2X2G</platformName>
      <processorType>ARM64</processorType>
      <hwRevision/>
      <mainMemSize>644666856</mainMemSize>
      <ioMemSize>3145264</ioMemSize>
      <boardId>REMOVED_SECRET_20</boardId>
      <boardReworkId/>
      <processorRev/>
      <midplaneVersion/>
      <location/>
      <deviceType/>
    </hardwareInfo>
    <fileSystemList>
      <fileSystem name="crashinfo" type="disk" size="825638912" freespace="745443328" readable="true" writable="false"/>
      <fileSystem name="flash" type="disk" size="4967505920" freespace="2608480256" readable="true" writable="true"/>
      <fileSystem name="webui" type="disk" size="1319133184" freespace="1230438400" readable="true" writable="false"/>
      <fileSystem name="nvram" type="nvram" size="2097152" freespace="2086096" readable="true" writable="false"/>
    </fileSystemList>
    <profileInfo>
      <profile profile-name="test" discovery-created="false" created-by="User">
        <primary-server>
          <protocol>https</protocol>
          <server-address>
            <ipv4>192.168.178.70</ipv4>
            <port>443</port>
          </server-address>
        </primary-server>
      </profile>
    </profileInfo>
    <stackInfo>
      <stackable>false</stackable>
    </stackInfo>
    <deviceModeInfo>
      <isControllerManaged>false</isControllerManaged>
      <mustReloadToChange>false</mustReloadToChange>
      <initialDeviceMode>autonomous</initialDeviceMode>
      <newDeviceMode>autonomous</newDeviceMode>
    </deviceModeInfo>
  </response>
</pnp>
```

<a id="msg-16"></a>
## 16 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:37.226 (+17.712 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I20-P450-T757104-21` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I20-P450-T757104-21">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-17"></a>
## 17 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:20:42.231 (+22.717 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I21-P450-T762552-22` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I21-P450-T762552-22">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I20-P450-T757104-21" success="1">
          <thisProfileName>test</thisProfileName>
          <udi>
            <primary-chassis>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</primary-chassis>
          </udi>
          <imageInfo>
            <versionString>17.18.4</versionString>
            <imageFile>flash:packages.conf</imageFile>
            <imageHash/>
            <returnToRomReason>Reload Command</returnToRomReason>
            <bootVariable>flash:packages.conf;</bootVariable>
            <bootLdrVariable/>
            <configVariable/>
            <configReg>0x102</configReg>
            <configRegNext/>
          </imageInfo>
          <hardwareInfo>
            <hostname>Switch</hostname>
            <vendor>cisco</vendor>
            <platformName>C9200CX-8P-2X2G</platformName>
            <processorType>ARM64</processorType>
            <hwRevision/>
            <mainMemSize>644666856</mainMemSize>
            <ioMemSize>3145264</ioMemSize>
            <boardId>REMOVED_SECRET_20</boardId>
            <boardReworkId/>
            <processorRev/>
            <midplaneVersion/>
            <location/>
            <deviceType/>
          </hardwareInfo>
          <fileSystemList>
            <fileSystem name="crashinfo" type="disk" size="825638912" freespace="745443328" readable="true" writable="false"/>
            <fileSystem name="flash" type="disk" size="4967505920" freespace="2608480256" readable="true" writable="true"/>
            <fileSystem name="webui" type="disk" size="1319133184" freespace="1230438400" readable="true" writable="false"/>
            <fileSystem name="nvram" type="nvram" size="2097152" freespace="2086096" readable="true" writable="false"/>
          </fileSystemList>
          <profileInfo>
            <profile profile-name="test" discovery-created="false" created-by="User">
              <primary-server>
                <protocol>https</protocol>
                <server-address>
                  <ipv4>192.168.178.70</ipv4>
                  <port>443</port>
                </server-address>
              </primary-server>
            </profile>
          </profileInfo>
          <stackInfo>
            <stackable>false</stackable>
          </stackInfo>
          <deviceModeInfo>
            <isControllerManaged>false</isControllerManaged>
            <mustReloadToChange>false</mustReloadToChange>
            <initialDeviceMode>autonomous</initialDeviceMode>
            <newDeviceMode>autonomous</newDeviceMode>
          </deviceModeInfo>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-18"></a>
## 18 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:42.422 (+22.907 s)*

| Info | Wert |
|---|---|
| Typ | `request:capability` |
| Correlator | `CiscoPnP-1.0-R35.201014-I21-P450-T762552-22` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I21-P450-T762552-22"/>
</pnp>
```

<a id="msg-19"></a>
## 19 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:20:42.428 (+22.913 s)*

| Info | Wert |
|---|---|
| Typ | `response:capability` |
| Correlator | `CiscoPnP-1.0-R35.201014-I21-P450-T762552-22` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I21-P450-T762552-22" success="1">
    <supportedCapabilities>
      <capability>cisco:pnp:backoff</capability>
      <capability>cisco:pnp:capability</capability>
      <capability>cisco:pnp:certificate-install</capability>
      <capability>cisco:pnp:cli-config</capability>
      <capability>cisco:pnp:cli-exec</capability>
      <capability>cisco:pnp:config-upgrade</capability>
      <capability>cisco:pnp:device-auth</capability>
      <capability>cisco:pnp:device-id-cert</capability>
      <capability>cisco:pnp:device-info</capability>
      <capability>cisco:pnp:device-setup</capability>
      <capability>cisco:pnp:eem-proxy</capability>
      <capability>cisco:pnp:fault</capability>
      <capability>cisco:pnp:file-transfer</capability>
      <capability>cisco:pnp:image-install</capability>
      <capability>cisco:pnp:interface-info</capability>
      <capability>cisco:pnp:licensing</capability>
      <capability>cisco:pnp:monitor</capability>
      <capability>cisco:pnp:napp</capability>
      <capability>cisco:pnp:napp-notify</capability>
      <capability>cisco:pnp:napp-server</capability>
      <capability>cisco:pnp:redirection</capability>
      <capability>cisco:pnp:reload</capability>
      <capability>cisco:pnp:script</capability>
      <capability>cisco:pnp:smu</capability>
      <capability>cisco:pnp:snmp</capability>
      <capability>cisco:pnp:snooping</capability>
      <capability>cisco:pnp:syslog</capability>
      <capability>cisco:pnp:tag</capability>
      <capability>cisco:pnp:token-auth</capability>
      <capability>cisco:pnp:topology</capability>
      <capability>cisco:pnp:work-info</capability>
    </supportedCapabilities>
    <supportedFeatures>
      <feature>cisco:pnp:certificate-checksum-filesize</feature>
      <feature>cisco:pnp:cco-backoff</feature>
      <feature>cisco:pnp:config-inline</feature>
      <feature>cisco:pnp:config-rollback</feature>
      <feature>cisco:pnp:config-upgrade-checksum-filesize</feature>
      <feature>cisco:pnp:device-mode-info</feature>
      <feature>cisco:pnp:filetransfer-checksum-filesize</feature>
      <feature>cisco:pnp:image-install-checksum-filesize</feature>
      <feature>cisco:pnp:monitor-ack-notifications</feature>
      <feature>cisco:pnp:monitor-clear-all-watches</feature>
      <feature>cisco:pnp:monitor-show-summary</feature>
      <feature>cisco:pnp:pnp-reset</feature>
      <feature>cisco:pnp:python-scripting</feature>
      <feature>cisco:pnp:script-arguments</feature>
      <feature>cisco:pnp:script-checksum-filesize</feature>
      <feature>cisco:pnp:script-inline</feature>
      <feature>cisco:pnp:script-service-log</feature>
      <feature>cisco:pnp:service-log</feature>
      <feature>cisco:pnp:smu-checksum-filesize</feature>
      <feature>cisco:pnp:tcl-scripting</feature>
      <feature>cisco:pnp:stack-info</feature>
      <feature>cisco:pnp:stack-renumbering</feature>
      <feature>cisco:pnp:beacon-info</feature>
      <feature>cisco:pnp:vbond-controller</feature>
      <feature>cisco:pnp:image-verify</feature>
      <feature>cisco:pnp:wlc-install-mode</feature>
      <feature>cisco:pnp:auto-mode-change-to-install-mode</feature>
      <feature>cisco:pnp:wlc-model-based-image-upgrade</feature>
      <feature>cisco:pnp:install-commit-remove</feature>
      <feature>cisco:pnp:file-transfer-notification-v3</feature>
      <feature>cisco:pnp:multi-redirection</feature>
      <feature>cisco:pnp:cco-device-auth-mitm-check</feature>
      <feature>cisco:pnp:hello-source-interface</feature>
      <feature>cisco:pnp:service-cli-enable-act2-sudi</feature>
    </supportedFeatures>
  </response>
</pnp>
```

<a id="msg-20"></a>
## 20 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:42.627 (+23.112 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I21-P450-T762552-22` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I21-P450-T762552-22">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-21"></a>
## 21 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:20:47.630 (+28.115 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I22-P450-T767952-23` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I22-P450-T767952-23">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I21-P450-T762552-22" success="1">
          <supportedCapabilities>
            <capability>cisco:pnp:backoff</capability>
            <capability>cisco:pnp:capability</capability>
            <capability>cisco:pnp:certificate-install</capability>
            <capability>cisco:pnp:cli-config</capability>
            <capability>cisco:pnp:cli-exec</capability>
            <capability>cisco:pnp:config-upgrade</capability>
            <capability>cisco:pnp:device-auth</capability>
            <capability>cisco:pnp:device-id-cert</capability>
            <capability>cisco:pnp:device-info</capability>
            <capability>cisco:pnp:device-setup</capability>
            <capability>cisco:pnp:eem-proxy</capability>
            <capability>cisco:pnp:fault</capability>
            <capability>cisco:pnp:file-transfer</capability>
            <capability>cisco:pnp:image-install</capability>
            <capability>cisco:pnp:interface-info</capability>
            <capability>cisco:pnp:licensing</capability>
            <capability>cisco:pnp:monitor</capability>
            <capability>cisco:pnp:napp</capability>
            <capability>cisco:pnp:napp-notify</capability>
            <capability>cisco:pnp:napp-server</capability>
            <capability>cisco:pnp:redirection</capability>
            <capability>cisco:pnp:reload</capability>
            <capability>cisco:pnp:script</capability>
            <capability>cisco:pnp:smu</capability>
            <capability>cisco:pnp:snmp</capability>
            <capability>cisco:pnp:snooping</capability>
            <capability>cisco:pnp:syslog</capability>
            <capability>cisco:pnp:tag</capability>
            <capability>cisco:pnp:token-auth</capability>
            <capability>cisco:pnp:topology</capability>
            <capability>cisco:pnp:work-info</capability>
          </supportedCapabilities>
          <supportedFeatures>
            <feature>cisco:pnp:certificate-checksum-filesize</feature>
            <feature>cisco:pnp:cco-backoff</feature>
            <feature>cisco:pnp:config-inline</feature>
            <feature>cisco:pnp:config-rollback</feature>
            <feature>cisco:pnp:config-upgrade-checksum-filesize</feature>
            <feature>cisco:pnp:device-mode-info</feature>
            <feature>cisco:pnp:filetransfer-checksum-filesize</feature>
            <feature>cisco:pnp:image-install-checksum-filesize</feature>
            <feature>cisco:pnp:monitor-ack-notifications</feature>
            <feature>cisco:pnp:monitor-clear-all-watches</feature>
            <feature>cisco:pnp:monitor-show-summary</feature>
            <feature>cisco:pnp:pnp-reset</feature>
            <feature>cisco:pnp:python-scripting</feature>
            <feature>cisco:pnp:script-arguments</feature>
            <feature>cisco:pnp:script-checksum-filesize</feature>
            <feature>cisco:pnp:script-inline</feature>
            <feature>cisco:pnp:script-service-log</feature>
            <feature>cisco:pnp:service-log</feature>
            <feature>cisco:pnp:smu-checksum-filesize</feature>
            <feature>cisco:pnp:tcl-scripting</feature>
            <feature>cisco:pnp:stack-info</feature>
            <feature>cisco:pnp:stack-renumbering</feature>
            <feature>cisco:pnp:beacon-info</feature>
            <feature>cisco:pnp:vbond-controller</feature>
            <feature>cisco:pnp:image-verify</feature>
            <feature>cisco:pnp:wlc-install-mode</feature>
            <feature>cisco:pnp:auto-mode-change-to-install-mode</feature>
            <feature>cisco:pnp:wlc-model-based-image-upgrade</feature>
            <feature>cisco:pnp:install-commit-remove</feature>
            <feature>cisco:pnp:file-transfer-notification-v3</feature>
            <feature>cisco:pnp:multi-redirection</feature>
            <feature>cisco:pnp:cco-device-auth-mitm-check</feature>
            <feature>cisco:pnp:hello-source-interface</feature>
            <feature>cisco:pnp:service-cli-enable-act2-sudi</feature>
          </supportedFeatures>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-22"></a>
## 22 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:47.814 (+28.299 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I22-P450-T767952-23` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `show pnp stack-info` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I22-P450-T767952-23">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>show pnp stack-info</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-23"></a>
## 23 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:20:47.859 (+28.344 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I22-P450-T767952-23` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I22-P450-T767952-23" success="1">
    <execLog>
      <dialogueLog>
        <sent>show pnp stack-info</sent>
        <received>
          <text>
                                   Current
Switch#   Role        Priority      State            SN             Model 
-----------------------------------------------------------------------------
*1       Active          1          Ready          REMOVED_SECRET_20     C9200CX-8P-2X2G
</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
```

<a id="msg-24"></a>
## 24 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:48.063 (+28.548 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I22-P450-T767952-23` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I22-P450-T767952-23">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-25"></a>
## 25 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:20:53.068 (+33.554 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I23-P450-T773388-24` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I23-P450-T773388-24">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I22-P450-T767952-23" success="1">
          <execLog>
            <dialogueLog>
              <sent>show pnp stack-info</sent>
              <received>
                <text>
                                   Current
Switch#   Role        Priority      State            SN             Model 
-----------------------------------------------------------------------------
*1       Active          1          Ready          REMOVED_SECRET_20     C9200CX-8P-2X2G
</text>
              </received>
            </dialogueLog>
          </execLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-26"></a>
## 26 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:53.252 (+33.737 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I23-P450-T773388-24` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `show version` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I23-P450-T773388-24">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>show version</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-27"></a>
## 27 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:20:53.304 (+33.789 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I23-P450-T773388-24` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I23-P450-T773388-24" success="1">
    <execLog>
      <dialogueLog>
        <sent>show version</sent>
        <received>
          <text>
Cisco IOS XE Software, Version 17.18.04
Cisco IOS Software [IOSXE], Catalyst L3 Switch Software (CAT9K_LITE_IOSXE), Version 17.18.4, RELEASE SOFTWARE (fc1)
Technical Support: http://www.cisco.com/techsupport
Copyright (c) 1986-2026 by Cisco Systems, Inc.
Compiled Sat 18-Jul-26 17:49 by mcpre
Cisco IOS-XE software, Copyright (c) 2005-2026 by cisco Systems, Inc.
All rights reserved.  Certain components of Cisco IOS-XE software are
licensed under the GNU General Public License ("GPL") Version 2.0.  The
software code licensed under GPL Version 2.0 is free software that comes
with ABSOLUTELY NO WARRANTY.  You can redistribute and/or modify such
GPL code under the terms of GPL Version 2.0.  For more details, see the
documentation or "License Notice" file accompanying the IOS-XE software,
or the applicable URL provided on the flyer accompanying the IOS-XE
software.
ROM: IOS-XE ROMMON
BOOTLDR: System Bootstrap, Version 17.18.1r [FC3], RELEASE SOFTWARE (P) 
Switch uptime is 13 minutes
Uptime for this control processor is 14 minutes
System returned to ROM by Reload Command at 14:05:10 UTC Sat Oct 17 2026
System restarted at 14:07:42 UTC Sat Oct 17 2026
System image file is "flash:packages.conf"
Last reload reason: Reload Command
This product contains cryptographic features and is subject to United
States and local country laws governing import, export, transfer and
use. Delivery of Cisco cryptographic products does not imply
third-party authority to import, export, distribute or use encryption.
Importers, exporters, distributors and users are responsible for
compliance with U.S. and local country laws. By using this product you
agree to comply with applicable laws and regulations. If you are unable
to comply with U.S. and local laws, return this product immediately.
A summary of U.S. laws governing Cisco cryptographic products may be found at:
http://www.cisco.com/wwl/export/crypto/tool/stqrg.html
If you require further assistance please contact us by sending email to
export@cisco.com.
Technology Package License Information: 
------------------------------------------------------------------------------
Technology-package                                     Technology-package
Current                        Type                       Next reboot  
------------------------------------------------------------------------------
network-essentials  	Smart License                 	 network-essentials  
dna-essentials      	Subscription Smart License    	 dna-essentials                
Smart Licensing Status: Smart Licensing Using Policy
cisco C9200CX-8P-2X2G (ARM64) processor with 629557K/3071K bytes of memory.
Processor board ID REMOVED_SECRET_20
1 Virtual Ethernet interface
10 Gigabit Ethernet interfaces
2 Ten Gigabit Ethernet interfaces
2048K bytes of non-volatile configuration memory.
4011224K bytes of physical memory.
819200K bytes of Crash Files at crashinfo:.
4928512K bytes of Flash at flash:.
Base Ethernet MAC Address          : 4c:01:f7:05:48:80
Motherboard Assembly Number        : 73-20986-04
Motherboard Serial Number          : FJZ2907TTYT
Model Revision Number              : D0
Motherboard Revision Number        : A0
Model Number                       : C9200CX-8P-2X2G
System Serial Number               : REMOVED_SECRET_20
CLEI Code Number                   : INMKK00BRB
Switch Ports Model              SW Version        SW Image              Mode   
------ ----- -----              ----------        ----------            ----   
*    1 12    C9200CX-8P-2X2G    17.18.04          CAT9K_LITE_IOSXE      INSTALL
Configuration register is 0x102
</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
```

<a id="msg-28"></a>
## 28 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:53.662 (+34.148 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I23-P450-T773388-24` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I23-P450-T773388-24">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-29"></a>
## 29 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:20:58.667 (+39.152 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I24-P450-T778988-25` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I24-P450-T778988-25">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I23-P450-T773388-24" success="1">
          <execLog>
            <dialogueLog>
              <sent>show version</sent>
              <received>
                <text>
Cisco IOS XE Software, Version 17.18.04
Cisco IOS Software [IOSXE], Catalyst L3 Switch Software (CAT9K_LITE_IOSXE), Version 17.18.4, RELEASE SOFTWARE (fc1)
Technical Support: http://www.cisco.com/techsupport
Copyright (c) 1986-2026 by Cisco Systems, Inc.
Compiled Sat 18-Jul-26 17:49 by mcpre
Cisco IOS-XE software, Copyright (c) 2005-2026 by cisco Systems, Inc.
All rights reserved.  Certain components of Cisco IOS-XE software are
licensed under the GNU General Public License ("GPL") Version 2.0.  The
software code licensed under GPL Version 2.0 is free software that comes
with ABSOLUTELY NO WARRANTY.  You can redistribute and/or modify such
GPL code under the terms of GPL Version 2.0.  For more details, see the
documentation or "License Notice" file accompanying the IOS-XE software,
or the applicable URL provided on the flyer accompanying the IOS-XE
software.
ROM: IOS-XE ROMMON
BOOTLDR: System Bootstrap, Version 17.18.1r [FC3], RELEASE SOFTWARE (P) 
Switch uptime is 13 minutes
Uptime for this control processor is 14 minutes
System returned to ROM by Reload Command at 14:05:10 UTC Sat Oct 17 2026
System restarted at 14:07:42 UTC Sat Oct 17 2026
System image file is "flash:packages.conf"
Last reload reason: Reload Command
This product contains cryptographic features and is subject to United
States and local country laws governing import, export, transfer and
use. Delivery of Cisco cryptographic products does not imply
third-party authority to import, export, distribute or use encryption.
Importers, exporters, distributors and users are responsible for
compliance with U.S. and local country laws. By using this product you
agree to comply with applicable laws and regulations. If you are unable
to comply with U.S. and local laws, return this product immediately.
A summary of U.S. laws governing Cisco cryptographic products may be found at:
http://www.cisco.com/wwl/export/crypto/tool/stqrg.html
If you require further assistance please contact us by sending email to
export@cisco.com.
Technology Package License Information: 
------------------------------------------------------------------------------
Technology-package                                     Technology-package
Current                        Type                       Next reboot  
------------------------------------------------------------------------------
network-essentials  	Smart License                 	 network-essentials  
dna-essentials      	Subscription Smart License    	 dna-essentials                
Smart Licensing Status: Smart Licensing Using Policy
cisco C9200CX-8P-2X2G (ARM64) processor with 629557K/3071K bytes of memory.
Processor board ID REMOVED_SECRET_20
1 Virtual Ethernet interface
10 Gigabit Ethernet interfaces
2 Ten Gigabit Ethernet interfaces
2048K bytes of non-volatile configuration memory.
4011224K bytes of physical memory.
819200K bytes of Crash Files at crashinfo:.
4928512K bytes of Flash at flash:.
Base Ethernet MAC Address          : 4c:01:f7:05:48:80
Motherboard Assembly Number        : 73-20986-04
Motherboard Serial Number          : FJZ2907TTYT
Model Revision Number              : D0
Motherboard Revision Number        : A0
Model Number                       : C9200CX-8P-2X2G
System Serial Number               : REMOVED_SECRET_20
CLEI Code Number                   : INMKK00BRB
Switch Ports Model              SW Version        SW Image              Mode   
------ ----- -----              ----------        ----------            ----   
*    1 12    C9200CX-8P-2X2G    17.18.04          CAT9K_LITE_IOSXE      INSTALL
Configuration register is 0x102
</text>
              </received>
            </dialogueLog>
          </execLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-30"></a>
## 30 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:58.851 (+39.336 s)*

| Info | Wert |
|---|---|
| Typ | `request:topology` |
| Correlator | `CiscoPnP-1.0-R35.201014-I24-P450-T778988-25` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I24-P450-T778988-25"/>
</pnp>
```

<a id="msg-31"></a>
## 31 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:20:58.856 (+39.341 s)*

| Info | Wert |
|---|---|
| Typ | `response:topology` |
| Correlator | `CiscoPnP-1.0-R35.201014-I24-P450-T778988-25` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I24-P450-T778988-25" success="1"/>
</pnp>
```

<a id="msg-32"></a>
## 32 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:20:59.045 (+39.530 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I24-P450-T778988-25` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I24-P450-T778988-25">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-33"></a>
## 33 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:21:04.052 (+44.537 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I25-P450-T784372-26` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I25-P450-T784372-26">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I24-P450-T778988-25" success="1"/>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-34"></a>
## 34 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:04.235 (+44.720 s)*

| Info | Wert |
|---|---|
| Typ | `request:interface-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I25-P450-T784372-26` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I25-P450-T784372-26">
    <interfaceInfo type="all" status="all" details="brief"/>
  </request>
</pnp>
```

<a id="msg-35"></a>
## 35 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:21:04.241 (+44.726 s)*

| Info | Wert |
|---|---|
| Typ | `response:interface-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I25-P450-T784372-26` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I25-P450-T784372-26" success="1">
    <interfaceList>
      <interface>
        <name>Vlan1</name>
        <status>up</status>
        <protocol>up</protocol>
        <ok>YES</ok>
        <method>DHCP</method>
        <address>
          <ipv4>192.168.178.92</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/1</name>
        <status>up</status>
        <protocol>up</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/2</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/3</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/4</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/5</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/6</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/7</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/8</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/1/1</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/1/2</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>TenGigabitEthernet1/1/3</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>TenGigabitEthernet1/1/4</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
    </interfaceList>
  </response>
</pnp>
```

<a id="msg-36"></a>
## 36 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:04.431 (+44.917 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I25-P450-T784372-26` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I25-P450-T784372-26">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-37"></a>
## 37 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:21:09.440 (+49.925 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I26-P450-T789760-27` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I26-P450-T789760-27">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I25-P450-T784372-26" success="1">
          <interfaceList>
            <interface>
              <name>Vlan1</name>
              <status>up</status>
              <protocol>up</protocol>
              <ok>YES</ok>
              <method>DHCP</method>
              <address>
                <ipv4>192.168.178.92</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/1</name>
              <status>up</status>
              <protocol>up</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/2</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/3</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/4</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/5</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/6</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/7</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/8</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/1/1</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/1/2</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>TenGigabitEthernet1/1/3</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>TenGigabitEthernet1/1/4</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
          </interfaceList>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-38"></a>
## 38 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:09.631 (+50.117 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I26-P450-T789760-27` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `show license summary` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I26-P450-T789760-27">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>show license summary</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-39"></a>
## 39 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:21:09.680 (+50.165 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I26-P450-T789760-27` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I26-P450-T789760-27" success="1">
    <execLog>
      <dialogueLog>
        <sent>show license summary</sent>
        <received>
          <text>
Account Information:
  Smart Account: Suedzucker AG As of May 27 16:35:23 2025 UTC
  Virtual Account: DEFAULT
License Usage:
  License                 Entitlement Tag               Count Status
  -----------------------------------------------------------------------------
  network-essentials      (C9200CX_NW_E_8)                  1 IN USE
  dna-essentials          (C9200CX_DNA_E_8)                 1 IN USE
</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
```

<a id="msg-40"></a>
## 40 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:09.876 (+50.361 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I26-P450-T789760-27` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I26-P450-T789760-27">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-41"></a>
## 41 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:21:14.878 (+55.363 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I27-P450-T795200-28` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I27-P450-T795200-28">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I26-P450-T789760-27" success="1">
          <execLog>
            <dialogueLog>
              <sent>show license summary</sent>
              <received>
                <text>
Account Information:
  Smart Account: Suedzucker AG As of May 27 16:35:23 2025 UTC
  Virtual Account: DEFAULT
License Usage:
  License                 Entitlement Tag               Count Status
  -----------------------------------------------------------------------------
  network-essentials      (C9200CX_NW_E_8)                  1 IN USE
  dna-essentials          (C9200CX_DNA_E_8)                 1 IN USE
</text>
              </received>
            </dialogueLog>
          </execLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-42"></a>
## 42 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:15.085 (+55.571 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I27-P450-T795200-28` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `dir flash: | include bin|pkg` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I27-P450-T795200-28">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>dir flash: | include bin|pkg</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-43"></a>
## 43 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:21:15.672 (+56.157 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I27-P450-T795200-28` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I27-P450-T795200-28" success="1">
    <execLog>
      <dialogueLog>
        <sent>dir flash: | include bin|pkg</sent>
        <received>
          <text>
275837  -rw-        437620736  Oct 11 2026 09:15:15 +00:00  cat9k_lite-rpbase.17.18.04.SPA.pkg
275836  -rw-          6705152  Oct 11 2026 09:15:12 +00:00  cat9k_lite-srdriver.17.18.04.SPA.pkg
275835  -rw-         12648448  Oct 11 2026 09:15:12 +00:00  cat9k_lite-webui.17.18.04.SPA.pkg
275832  -rw-         45483923  Oct 11 2026 09:14:57 +00:00  cat9k_lite-rpboot.17.18.04.SPA.pkg
170367  -rw-        501967787  Oct 11 2026 09:11:31 +00:00  cat9k_lite_iosxe.17.18.04.SPA.bin
235306  -rw-         45013795   Oct 9 2026 10:57:04 +00:00  cat9k_lite-rpboot.17.15.06.SPA.pkg
235305  -rw-         12255232   Oct 9 2026 10:55:22 +00:00  cat9k_lite-webui.17.15.06.SPA.pkg
235304  -rw-          6688768   Oct 9 2026 10:55:15 +00:00  cat9k_lite-srdriver.17.15.06.SPA.pkg
235303  -rw-        440586240   Oct 9 2026 10:55:14 +00:00  cat9k_lite-rpbase.17.15.06.SPA.pkg
</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
```

<a id="msg-44"></a>
## 44 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:15.865 (+56.350 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I27-P450-T795200-28` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I27-P450-T795200-28">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-45"></a>
## 45 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:21:20.872 (+61.357 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I28-P450-T801192-29` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I28-P450-T801192-29">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I27-P450-T795200-28" success="1">
          <execLog>
            <dialogueLog>
              <sent>dir flash: | include bin|pkg</sent>
              <received>
                <text>
275837  -rw-        437620736  Oct 11 2026 09:15:15 +00:00  cat9k_lite-rpbase.17.18.04.SPA.pkg
275836  -rw-          6705152  Oct 11 2026 09:15:12 +00:00  cat9k_lite-srdriver.17.18.04.SPA.pkg
275835  -rw-         12648448  Oct 11 2026 09:15:12 +00:00  cat9k_lite-webui.17.18.04.SPA.pkg
275832  -rw-         45483923  Oct 11 2026 09:14:57 +00:00  cat9k_lite-rpboot.17.18.04.SPA.pkg
170367  -rw-        501967787  Oct 11 2026 09:11:31 +00:00  cat9k_lite_iosxe.17.18.04.SPA.bin
235306  -rw-         45013795   Oct 9 2026 10:57:04 +00:00  cat9k_lite-rpboot.17.15.06.SPA.pkg
235305  -rw-         12255232   Oct 9 2026 10:55:22 +00:00  cat9k_lite-webui.17.15.06.SPA.pkg
235304  -rw-          6688768   Oct 9 2026 10:55:15 +00:00  cat9k_lite-srdriver.17.15.06.SPA.pkg
235303  -rw-        440586240   Oct 9 2026 10:55:14 +00:00  cat9k_lite-rpbase.17.15.06.SPA.pkg
</text>
              </received>
            </dialogueLog>
          </execLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-46"></a>
## 46 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:21.059 (+61.544 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I28-P450-T801192-29` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `delete /force flash:dir_copy` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I28-P450-T801192-29">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>delete /force flash:dir_copy</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-47"></a>
## 47 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:21:21.112 (+61.597 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I28-P450-T801192-29` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I28-P450-T801192-29" success="1">
    <execLog>
      <dialogueLog>
        <sent>delete /force flash:dir_copy</sent>
        <received>
          <text>
</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
```

<a id="msg-48"></a>
## 48 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:21.303 (+61.788 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I28-P450-T801192-29` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I28-P450-T801192-29">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-49"></a>
## 49 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:21:26.308 (+66.794 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I29-P450-T806628-30` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I29-P450-T806628-30">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I28-P450-T801192-29" success="1">
          <execLog>
            <dialogueLog>
              <sent>delete /force flash:dir_copy</sent>
              <received>
                <text>
</text>
              </received>
            </dialogueLog>
          </execLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-50"></a>
## 50 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:26.491 (+66.976 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I29-P450-T806628-30` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `dir flash: | redirect flash:dir_copy` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I29-P450-T806628-30">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>dir flash: | redirect flash:dir_copy</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-51"></a>
## 51 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:21:27.090 (+67.575 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I29-P450-T806628-30` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I29-P450-T806628-30" success="1">
    <execLog>
      <dialogueLog>
        <sent>dir flash: | redirect flash:dir_copy</sent>
        <received>
          <text>
</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
```

<a id="msg-52"></a>
## 52 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:27.288 (+67.774 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I29-P450-T806628-30` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I29-P450-T806628-30">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-53"></a>
## 53 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:21:32.296 (+72.781 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I30-P450-T812616-31` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I30-P450-T812616-31">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I29-P450-T806628-30" success="1">
          <execLog>
            <dialogueLog>
              <sent>dir flash: | redirect flash:dir_copy</sent>
              <received>
                <text>
</text>
              </received>
            </dialogueLog>
          </execLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-54"></a>
## 54 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:32.719 (+73.204 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I30-P450-T812616-31` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** **← ERSTMALS Credentials** |
| CLI-Befehle | `copy running-config startup-config` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I30-P450-T812616-31">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>copy running-config startup-config</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-55"></a>
## 55 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:21:35.028 (+75.514 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I30-P450-T812616-31` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I30-P450-T812616-31" success="1">
    <execLog>
      <dialogueLog>
        <sent>copy running-config startup-config</sent>
        <received>
          <text>
Destination filename [startup-config]? 
Building configuration...
[OK]
</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
```

<a id="msg-56"></a>
## 56 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:35.216 (+75.702 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I30-P450-T812616-31` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I30-P450-T812616-31">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-57"></a>
## 57 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:21:40.223 (+80.708 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I31-P450-T820544-32` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I31-P450-T820544-32">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I30-P450-T812616-31" success="1">
          <execLog>
            <dialogueLog>
              <sent>copy running-config startup-config</sent>
              <received>
                <text>
Destination filename [startup-config]? 
Building configuration...
[OK]
</text>
              </received>
            </dialogueLog>
          </execLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-58"></a>
## 58 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:40.412 (+80.898 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-config` |
| Correlator | `CiscoPnP-1.0-R35.201014-I31-P450-T820544-32` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** · `noCheckTime="180"` |
| CLI-Befehle | `hostname lkjljk` |
| HTTP-Auth-Header | keine |

> Hinweis: Quell-XML deklariert Namespace-Präfix(e) nicht (xsi) - nur zur Darstellung ergänzt

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test" noCheckTime="180">
  <request xmlns="urn:cisco:pnp:cli-config" correlator="CiscoPnP-1.0-R35.201014-I31-P450-T820544-32">
    <configApply action-on-fail="stop">
      <config-data>
        <cli-config-data>
          <cmd xsi:type="xs:string">hostname lkjljk</cmd>
        </cli-config-data>
      </config-data>
    </configApply>
  </request>
</pnp>
```

<a id="msg-59"></a>
## 59 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:21:40.588 (+81.073 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-config` |
| Correlator | `CiscoPnP-1.0-R35.201014-I31-P450-T820544-32` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:cli-config" correlator="CiscoPnP-1.0-R35.201014-I31-P450-T820544-32" success="1"/>
</pnp>
```

<a id="msg-60"></a>
## 60 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:41.537 (+82.022 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I31-P450-T820544-32` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I31-P450-T820544-32">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-61"></a>
## 61 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:21:46.542 (+87.027 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I32-P450-T826864-33` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `true` ⚠️ **Änderung false → true** |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I32-P450-T826864-33">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjljk</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:cli-config" correlator="CiscoPnP-1.0-R35.201014-I31-P450-T820544-32" success="1"/>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-62"></a>
## 62 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:46.736 (+87.222 s)*

| Info | Wert |
|---|---|
| Typ | `request:config-upgrade` |
| Correlator | `CiscoPnP-1.0-R35.201014-I32-P450-T826864-33` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** · `noCheckTime="60"` · `postReloadPriv="ztd"` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test" noCheckTime="60" postReloadPriv="ztd">
  <request xmlns="urn:cisco:pnp:config-upgrade" correlator="CiscoPnP-1.0-R35.201014-I32-P450-T826864-33">
    <config details="errors" rollback="all">
      <copy>
        <source>
          <uri>api/v1/file/onetimedownload/a3615f92-358f-44b3-907c-48f55782895b</uri>
        </source>
        <applyTo>running</applyTo>
      </copy>
    </config>
    <noReload/>
  </request>
</pnp>
```

<a id="msg-63"></a>
## 63 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:21:54.615 (+95.100 s)*

| Info | Wert |
|---|---|
| Typ | `response:config-upgrade` |
| Correlator | `CiscoPnP-1.0-R35.201014-I32-P450-T826864-33` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:config-upgrade" correlator="CiscoPnP-1.0-R35.201014-I32-P450-T826864-33" success="1">
    <serviceLog>
%This command is deprecated.  Use the command in exec mode insteadThe name for the keys will be: dnac-sda
% The key modulus size is 2048 bits
% Generating 2048 bit RSA keys, keys will be non-exportable...
[OK] (elapsed time was 1 seconds)
 SECURITY WARNING - Module: SNMP, Command: snmp-server community * ro , Reason: Legacy protocol poses data confidentiality and integrity risks due to lack of encryption and authentication, Description: SNMP community string configured - uses insecure SNMPv1/v2c protocol vulnerable to eavesdropping, Remediation: Configure snmp v3 user
</serviceLog>
  </response>
</pnp>
```

<a id="msg-64"></a>
## 64 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:21:54.807 (+95.292 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I32-P450-T826864-33` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I32-P450-T826864-33">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-65"></a>
## 65 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:21:59.824 (+100.309 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I33-P450-T840144-34` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I33-P450-T840144-34">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:config-upgrade" correlator="CiscoPnP-1.0-R35.201014-I32-P450-T826864-33" success="1">
          <serviceLog>
%This command is deprecated.  Use the command in exec mode insteadThe name for the keys will be: dnac-sda
% The key modulus size is 2048 bits
% Generating 2048 bit RSA keys, keys will be non-exportable...
[OK] (elapsed time was 1 seconds)
 SECURITY WARNING - Module: SNMP, Command: snmp-server community * ro , Reason: Legacy protocol poses data confidentiality and integrity risks due to lack of encryption and authentication, Description: SNMP community string configured - uses insecure SNMPv1/v2c protocol vulnerable to eavesdropping, Remediation: Configure snmp v3 user
</serviceLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-66"></a>
## 66 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:01.537 (+102.023 s)*

| Info | Wert |
|---|---|
| Typ | `request:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I33-P450-T840144-34` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I33-P450-T840144-34">
    <deviceInfo type="all"/>
  </request>
</pnp>
```

<a id="msg-67"></a>
## 67 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:22:01.736 (+102.221 s)*

| Info | Wert |
|---|---|
| Typ | `response:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I33-P450-T840144-34` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I33-P450-T840144-34" success="1">
    <thisProfileName>test</thisProfileName>
    <udi>
      <primary-chassis>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</primary-chassis>
    </udi>
    <imageInfo>
      <versionString>17.18.4</versionString>
      <imageFile>flash:packages.conf</imageFile>
      <imageHash/>
      <returnToRomReason>Reload Command</returnToRomReason>
      <bootVariable>flash:packages.conf;</bootVariable>
      <bootLdrVariable/>
      <configVariable/>
      <configReg>0x102</configReg>
      <configRegNext/>
    </imageInfo>
    <hardwareInfo>
      <hostname>lkjlkj</hostname>
      <vendor>cisco</vendor>
      <platformName>C9200CX-8P-2X2G</platformName>
      <processorType>ARM64</processorType>
      <hwRevision/>
      <mainMemSize>644666856</mainMemSize>
      <ioMemSize>3145264</ioMemSize>
      <boardId>REMOVED_SECRET_20</boardId>
      <boardReworkId/>
      <processorRev/>
      <midplaneVersion/>
      <location/>
      <deviceType/>
    </hardwareInfo>
    <fileSystemList>
      <fileSystem name="crashinfo" type="disk" size="825638912" freespace="745353216" readable="true" writable="false"/>
      <fileSystem name="flash" type="disk" size="4967505920" freespace="2608414720" readable="true" writable="true"/>
      <fileSystem name="webui" type="disk" size="1319133184" freespace="1224339456" readable="true" writable="false"/>
      <fileSystem name="nvram" type="nvram" size="2097152" freespace="2076606" readable="true" writable="false"/>
    </fileSystemList>
    <profileInfo>
      <profile profile-name="test" discovery-created="false" created-by="User">
        <primary-server>
          <protocol>https</protocol>
          <server-address>
            <ipv4>192.168.178.70</ipv4>
            <port>443</port>
          </server-address>
        </primary-server>
      </profile>
    </profileInfo>
    <stackInfo>
      <stackable>false</stackable>
    </stackInfo>
    <deviceModeInfo>
      <isControllerManaged>false</isControllerManaged>
      <mustReloadToChange>false</mustReloadToChange>
      <initialDeviceMode>autonomous</initialDeviceMode>
      <newDeviceMode>autonomous</newDeviceMode>
    </deviceModeInfo>
  </response>
</pnp>
```

<a id="msg-68"></a>
## 68 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:01.938 (+102.424 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I33-P450-T840144-34` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I33-P450-T840144-34">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-69"></a>
## 69 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:22:06.946 (+107.432 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I34-P450-T847268-35` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I34-P450-T847268-35">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I33-P450-T840144-34" success="1">
          <thisProfileName>test</thisProfileName>
          <udi>
            <primary-chassis>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</primary-chassis>
          </udi>
          <imageInfo>
            <versionString>17.18.4</versionString>
            <imageFile>flash:packages.conf</imageFile>
            <imageHash/>
            <returnToRomReason>Reload Command</returnToRomReason>
            <bootVariable>flash:packages.conf;</bootVariable>
            <bootLdrVariable/>
            <configVariable/>
            <configReg>0x102</configReg>
            <configRegNext/>
          </imageInfo>
          <hardwareInfo>
            <hostname>lkjlkj</hostname>
            <vendor>cisco</vendor>
            <platformName>C9200CX-8P-2X2G</platformName>
            <processorType>ARM64</processorType>
            <hwRevision/>
            <mainMemSize>644666856</mainMemSize>
            <ioMemSize>3145264</ioMemSize>
            <boardId>REMOVED_SECRET_20</boardId>
            <boardReworkId/>
            <processorRev/>
            <midplaneVersion/>
            <location/>
            <deviceType/>
          </hardwareInfo>
          <fileSystemList>
            <fileSystem name="crashinfo" type="disk" size="825638912" freespace="745353216" readable="true" writable="false"/>
            <fileSystem name="flash" type="disk" size="4967505920" freespace="2608414720" readable="true" writable="true"/>
            <fileSystem name="webui" type="disk" size="1319133184" freespace="1224339456" readable="true" writable="false"/>
            <fileSystem name="nvram" type="nvram" size="2097152" freespace="2076606" readable="true" writable="false"/>
          </fileSystemList>
          <profileInfo>
            <profile profile-name="test" discovery-created="false" created-by="User">
              <primary-server>
                <protocol>https</protocol>
                <server-address>
                  <ipv4>192.168.178.70</ipv4>
                  <port>443</port>
                </server-address>
              </primary-server>
            </profile>
          </profileInfo>
          <stackInfo>
            <stackable>false</stackable>
          </stackInfo>
          <deviceModeInfo>
            <isControllerManaged>false</isControllerManaged>
            <mustReloadToChange>false</mustReloadToChange>
            <initialDeviceMode>autonomous</initialDeviceMode>
            <newDeviceMode>autonomous</newDeviceMode>
          </deviceModeInfo>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-70"></a>
## 70 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:07.181 (+107.667 s)*

| Info | Wert |
|---|---|
| Typ | `request:interface-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I34-P450-T847268-35` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I34-P450-T847268-35">
    <interfaceInfo type="all" status="all" details="brief"/>
  </request>
</pnp>
```

<a id="msg-71"></a>
## 71 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:22:07.325 (+107.810 s)*

| Info | Wert |
|---|---|
| Typ | `response:interface-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I34-P450-T847268-35` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I34-P450-T847268-35" success="1">
    <interfaceList>
      <interface>
        <name>Vlan1</name>
        <status>up</status>
        <protocol>up</protocol>
        <ok>YES</ok>
        <method>DHCP</method>
        <address>
          <ipv4>192.168.178.92</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/1</name>
        <status>up</status>
        <protocol>up</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/2</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/3</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/4</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/5</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/6</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/7</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/0/8</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/1/1</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>GigabitEthernet1/1/2</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>TenGigabitEthernet1/1/3</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
      <interface>
        <name>TenGigabitEthernet1/1/4</name>
        <status>down</status>
        <protocol>down</protocol>
        <ok>YES</ok>
        <method>unset</method>
        <address>
          <ipv4>unassigned</ipv4>
        </address>
      </interface>
    </interfaceList>
  </response>
</pnp>
```

<a id="msg-72"></a>
## 72 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:07.522 (+108.008 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I34-P450-T847268-35` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I34-P450-T847268-35">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-73"></a>
## 73 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:22:12.531 (+113.016 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I35-P450-T852852-36` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I35-P450-T852852-36">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I34-P450-T847268-35" success="1">
          <interfaceList>
            <interface>
              <name>Vlan1</name>
              <status>up</status>
              <protocol>up</protocol>
              <ok>YES</ok>
              <method>DHCP</method>
              <address>
                <ipv4>192.168.178.92</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/1</name>
              <status>up</status>
              <protocol>up</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/2</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/3</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/4</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/5</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/6</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/7</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/0/8</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/1/1</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>GigabitEthernet1/1/2</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>TenGigabitEthernet1/1/3</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
            <interface>
              <name>TenGigabitEthernet1/1/4</name>
              <status>down</status>
              <protocol>down</protocol>
              <ok>YES</ok>
              <method>unset</method>
              <address>
                <ipv4>unassigned</ipv4>
              </address>
            </interface>
          </interfaceList>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-74"></a>
## 74 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:12.717 (+113.202 s)*

| Info | Wert |
|---|---|
| Typ | `request:topology` |
| Correlator | `CiscoPnP-1.0-R35.201014-I35-P450-T852852-36` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I35-P450-T852852-36"/>
</pnp>
```

<a id="msg-75"></a>
## 75 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:22:12.863 (+113.349 s)*

| Info | Wert |
|---|---|
| Typ | `response:topology` |
| Correlator | `CiscoPnP-1.0-R35.201014-I35-P450-T852852-36` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I35-P450-T852852-36" success="1"/>
</pnp>
```

<a id="msg-76"></a>
## 76 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:13.050 (+113.535 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I35-P450-T852852-36` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I35-P450-T852852-36">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-77"></a>
## 77 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:22:18.056 (+118.541 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I36-P450-T858376-37` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I36-P450-T858376-37">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I35-P450-T852852-36" success="1"/>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-78"></a>
## 78 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:18.242 (+118.727 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I36-P450-T858376-37` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| CLI-Befehle | `show platform software yang-management process` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I36-P450-T858376-37">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>show platform software yang-management process</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-79"></a>
## 79 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:22:18.931 (+119.416 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I36-P450-T858376-37` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I36-P450-T858376-37" success="1">
    <execLog>
      <dialogueLog>
        <sent>show platform software yang-management process</sent>
        <received>
          <text>
confd            : Running    
nesd             : Running    
syncfd           : Running    
ncsshd           : Running    
dmiauthd         : Running    
nginx            : Not Running
ndbmand          : Running    
pubd             : Running    
gnmib            : Not Running
</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
```

<a id="msg-80"></a>
## 80 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:19.119 (+119.604 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I36-P450-T858376-37` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I36-P450-T858376-37">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-81"></a>
## 81 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:22:24.128 (+124.613 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I37-P450-T864448-38` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I37-P450-T864448-38">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I36-P450-T858376-37" success="1">
          <execLog>
            <dialogueLog>
              <sent>show platform software yang-management process</sent>
              <received>
                <text>
confd            : Running    
nesd             : Running    
syncfd           : Running    
ncsshd           : Running    
dmiauthd         : Running    
nginx            : Not Running
ndbmand          : Running    
pubd             : Running    
gnmib            : Not Running
</text>
              </received>
            </dialogueLog>
          </execLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-82"></a>
## 82 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:24.310 (+124.795 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I37-P450-T864448-38` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| CLI-Befehle | `copy running-config startup-config` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I37-P450-T864448-38">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>copy running-config startup-config</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-83"></a>
## 83 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:22:25.320 (+125.805 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I37-P450-T864448-38` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I37-P450-T864448-38" success="1">
    <execLog>
      <dialogueLog>
        <sent>copy running-config startup-config</sent>
        <received>
          <text>
Destination filename [startup-config]? 
Building configuration...
[OK]
</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
```

<a id="msg-84"></a>
## 84 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:26.000 (+126.485 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I37-P450-T864448-38` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I37-P450-T864448-38">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-85"></a>
## 85 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*16:22:31.009 (+131.494 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I38-P450-T871328-39` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I38-P450-T871328-39">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I37-P450-T864448-38" success="1">
          <execLog>
            <dialogueLog>
              <sent>copy running-config startup-config</sent>
              <received>
                <text>
Destination filename [startup-config]? 
Building configuration...
[OK]
</text>
              </received>
            </dialogueLog>
          </execLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-86"></a>
## 86 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:31.399 (+131.884 s)*

| Info | Wert |
|---|---|
| Typ | `request:backoff` |
| Correlator | `CiscoPnP-1.0-R35.201014-I38-P450-T871328-39` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:backoff" correlator="CiscoPnP-1.0-R35.201014-I38-P450-T871328-39">
    <backoff>
      <reason>Backoff request</reason>
      <callbackAfter>
        <hours>47</hours>
        <minutes>0</minutes>
        <seconds>0</seconds>
      </callbackAfter>
    </backoff>
  </request>
</pnp>
```

<a id="msg-87"></a>
## 87 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*16:22:31.543 (+132.028 s)*

| Info | Wert |
|---|---|
| Typ | `response:backoff` |
| Correlator | `CiscoPnP-1.0-R35.201014-I38-P450-T871328-39` |
| 🔄 sid | Attribut `sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="aa5bd170-84b6-49f3-b6e7-3d27bf912976">
  <response xmlns="urn:cisco:pnp:backoff" correlator="CiscoPnP-1.0-R35.201014-I38-P450-T871328-39" success="1"/>
</pnp>
```

<a id="msg-88"></a>
## 88 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*16:22:31.716 (+132.201 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I38-P450-T871328-39` |
| 🔄 sid | Element `<sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I38-P450-T871328-39">
    <workInfo>
      <bye/>
      <sid>aa5bd170-84b6-49f3-b6e7-3d27bf912976</sid>
    </workInfo>
  </info>
</pnp>
```

# PnP-Mitschnitt 2 (Start nach Reload)

Quelle: `9dfc30ae-test.pcapng` · 104 Nachrichten (52 Requests, 52 Responses) · nur XML-Bodies, IP/TCP/HTTP-Header weggelassen

**SEND** = Request (Gerät → Server) · **RECEIVE** = Response (Server → Gerät)

Legende: 🔑 Credentials (`usr`/`pwd`) · 🔄 sid neu/gewechselt · 🛡️ Geräte-Authentifizierung (device-auth) · ⚠️ `authRequired` wechselt

## Auswertung

### HTTP-Auth-Header

**Keine** `Authorization`-, `Proxy-Authorization`-, `Cookie`-, `Set-Cookie`- oder `WWW-Authenticate`-Header in allen Requests und Responses.
Der Mitschnitt liegt zwischen Caddy (Reverse Proxy) und Jetty auf Loopback – TLS ist dort bereits terminiert, TLS-Client-Zertifikate wären hier nicht sichtbar.

### 🔑 Credentials (wichtig)

Die Credentials stehen **nicht im HTTP-Header**, sondern als Attribute `usr` / `pwd` im Root-Element `<pnp …>` der **Server-Antworten** (Server → Gerät). Das Gerät sendet sie nie zurück. Es sind die Zugangsdaten, die das Gerät für die vom Server geschickten CLI-/Config-Aktionen verwenden soll. Im Mitschnitt stehen sie im **Klartext**.

- Werte: `usr="test"` / `pwd="test"`
- **Erstmals** in Nachricht **[70](#msg-70)** (17:02:03, `request:cli-exec`, Befehl: `copy running-config startup-config`)
- Davor kamen alle Server-Aktionen **ohne** Credentials (z. B. `show crypto pki certificates | inc Trustpoint`, `show pnp stack-info`, `show version`, `show license summary`, `dir flash: | include bin|pkg`, `delete /force flash:dir_copy`, `dir flash: | redirect f)
- Ab Nachricht 70 tragen **alle** weiteren Server-Responses `usr`/`pwd` (außer den reinen `work-info`-Antworten mit `bye`): 70, 74, 78, 82, 86, 90, 94, 98, 102
- Nachricht 74 zusätzlich: `noCheckTime="180"` (`request:cli-config`: `hostname lkjlkjlkj`)
- Nachricht 78 zusätzlich: `noCheckTime="60"`, `postReloadPriv="ztd"` (`request:config-upgrade`)

- Das Gerät meldet `<authRequired>` in `deviceId`: zuerst `false`, ab Nachricht **77** `true` (17:02:16), direkt nach dem `cli-config` in Nachricht 74 (hostname lkjlkjlkj).

### 🔄 sid (Session-ID)

Der Server vergibt die sid in `<workInfo><sid>` der Antwort auf jeden `WORK-REQUEST`; das Gerät setzt sie danach als Attribut `sid="…"` am Root-Element `<pnp>` jeder Folgenachricht.

- Nachricht [04](#msg-04): sid vergeben: `b73b74e7-d795-4ec2-a7e4-1a957627cdbf`
- Nachricht [20](#msg-20): sid gewechselt: `a23fd281-0066-435e-9ec8-7772fb1a24ee`

### Zusammenhang sid ↔ Credentials

- Die **sid wechselt nur nach der `device-auth`-Challenge** (SUDI-Zertifikat, Challenge/Response im Body).
- Beim Start der Credentials (Nachricht 70) und beim Wechsel von `authRequired` (Nachricht 77) bleibt die sid **unverändert**. Beide Mechanismen sind voneinander unabhängig: sid = Session/Geräte-Identität, `usr`/`pwd` = CLI-Zugang.

## Übersicht

| # | Richtung | Zeit | Typ | Pfad/Status | sid | Credentials | Flags |
|---|---|---|---|---|---|---|---|
| [01](#msg-01) | SEND → | 17:00:26 | info:work-info | `POST /pnp/WORK-REQUEST` | – | – |  |
| [02](#msg-02) | ← RECEIVE | 17:00:27 | request:device-info | `HTTP/1.1 200 OK` | – | – |  |
| [03](#msg-03) | SEND → | 17:00:27 | response:device-info | `POST /pnp/WORK-RESPONSE` | – | – |  |
| [04](#msg-04) | ← RECEIVE | 17:00:27 | info:work-info | `HTTP/1.1 200 OK` | → b73b74e7… | – | 🔄 |
| [05](#msg-05) | SEND → | 17:00:32 | info:work-info | `POST /pnp/WORK-REQUEST` | b73b74e7… | – | 🔄 |
| [06](#msg-06) | ← RECEIVE | 17:00:32 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [07](#msg-07) | SEND → | 17:00:32 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | b73b74e7… | – |  |
| [08](#msg-08) | ← RECEIVE | 17:00:32 | info:work-info | `HTTP/1.1 200 OK` | → b73b74e7… | – |  |
| [09](#msg-09) | SEND → | 17:00:37 | info:work-info | `POST /pnp/WORK-REQUEST` | b73b74e7… | – |  |
| [10](#msg-10) | ← RECEIVE | 17:00:37 | request:certificate-install | `HTTP/1.1 200 OK` | – | – |  |
| [11](#msg-11) | SEND → | 17:00:38 | response:certificate-install | `POST /pnp/WORK-RESPONSE` | b73b74e7… | – |  |
| [12](#msg-12) | ← RECEIVE | 17:00:38 | info:work-info | `HTTP/1.1 200 OK` | → b73b74e7… | – |  |
| [13](#msg-13) | SEND → | 17:00:43 | info:work-info | `POST /pnp/WORK-REQUEST` | b73b74e7… | – |  |
| [14](#msg-14) | ← RECEIVE | 17:00:43 | request:capability | `HTTP/1.1 200 OK` | – | – |  |
| [15](#msg-15) | SEND → | 17:00:43 | response:capability | `POST /pnp/WORK-RESPONSE` | b73b74e7… | – |  |
| [16](#msg-16) | ← RECEIVE | 17:00:43 | info:work-info | `HTTP/1.1 200 OK` | → b73b74e7… | – |  |
| [17](#msg-17) | SEND → | 17:00:48 | info:work-info | `POST /pnp/WORK-REQUEST` | b73b74e7… | – |  |
| [18](#msg-18) | ← RECEIVE | 17:00:48 | request:device-auth | `HTTP/1.1 200 OK` | – | – | 🛡️ |
| [19](#msg-19) | SEND → | 17:00:48 | response:device-auth | `POST /pnp/WORK-RESPONSE` | b73b74e7… | – | 🛡️ |
| [20](#msg-20) | ← RECEIVE | 17:00:49 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – | 🔄 |
| [21](#msg-21) | SEND → | 17:00:54 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – | 🔄🛡️ |
| [22](#msg-22) | ← RECEIVE | 17:00:54 | request:capability | `HTTP/1.1 200 OK` | – | – |  |
| [23](#msg-23) | SEND → | 17:00:54 | response:capability | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [24](#msg-24) | ← RECEIVE | 17:00:54 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [25](#msg-25) | SEND → | 17:00:59 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [26](#msg-26) | ← RECEIVE | 17:01:02 | request:device-info | `HTTP/1.1 200 OK` | – | – |  |
| [27](#msg-27) | SEND → | 17:01:02 | response:device-info | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [28](#msg-28) | ← RECEIVE | 17:01:02 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [29](#msg-29) | SEND → | 17:01:07 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [30](#msg-30) | ← RECEIVE | 17:01:07 | request:device-info | `HTTP/1.1 200 OK` | – | – |  |
| [31](#msg-31) | SEND → | 17:01:07 | response:device-info | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [32](#msg-32) | ← RECEIVE | 17:01:07 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [33](#msg-33) | SEND → | 17:01:12 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [34](#msg-34) | ← RECEIVE | 17:01:13 | request:capability | `HTTP/1.1 200 OK` | – | – |  |
| [35](#msg-35) | SEND → | 17:01:13 | response:capability | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [36](#msg-36) | ← RECEIVE | 17:01:13 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [37](#msg-37) | SEND → | 17:01:18 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [38](#msg-38) | ← RECEIVE | 17:01:18 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [39](#msg-39) | SEND → | 17:01:18 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [40](#msg-40) | ← RECEIVE | 17:01:18 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [41](#msg-41) | SEND → | 17:01:23 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [42](#msg-42) | ← RECEIVE | 17:01:23 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [43](#msg-43) | SEND → | 17:01:23 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [44](#msg-44) | ← RECEIVE | 17:01:24 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [45](#msg-45) | SEND → | 17:01:29 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [46](#msg-46) | ← RECEIVE | 17:01:29 | request:topology | `HTTP/1.1 200 OK` | – | – |  |
| [47](#msg-47) | SEND → | 17:01:29 | response:topology | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [48](#msg-48) | ← RECEIVE | 17:01:29 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [49](#msg-49) | SEND → | 17:01:34 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [50](#msg-50) | ← RECEIVE | 17:01:34 | request:interface-info | `HTTP/1.1 200 OK` | – | – |  |
| [51](#msg-51) | SEND → | 17:01:34 | response:interface-info | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [52](#msg-52) | ← RECEIVE | 17:01:34 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [53](#msg-53) | SEND → | 17:01:39 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [54](#msg-54) | ← RECEIVE | 17:01:40 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [55](#msg-55) | SEND → | 17:01:40 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [56](#msg-56) | ← RECEIVE | 17:01:40 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [57](#msg-57) | SEND → | 17:01:45 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [58](#msg-58) | ← RECEIVE | 17:01:45 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [59](#msg-59) | SEND → | 17:01:46 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [60](#msg-60) | ← RECEIVE | 17:01:46 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [61](#msg-61) | SEND → | 17:01:51 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [62](#msg-62) | ← RECEIVE | 17:01:51 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [63](#msg-63) | SEND → | 17:01:51 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [64](#msg-64) | ← RECEIVE | 17:01:51 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [65](#msg-65) | SEND → | 17:01:56 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [66](#msg-66) | ← RECEIVE | 17:01:57 | request:cli-exec | `HTTP/1.1 200 OK` | – | – |  |
| [67](#msg-67) | SEND → | 17:01:57 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [68](#msg-68) | ← RECEIVE | 17:01:57 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [69](#msg-69) | SEND → | 17:02:02 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [70](#msg-70) | ← RECEIVE | 17:02:03 | request:cli-exec | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [71](#msg-71) | SEND → | 17:02:05 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [72](#msg-72) | ← RECEIVE | 17:02:05 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [73](#msg-73) | SEND → | 17:02:10 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [74](#msg-74) | ← RECEIVE | 17:02:10 | request:cli-config | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [75](#msg-75) | SEND → | 17:02:10 | response:cli-config | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [76](#msg-76) | ← RECEIVE | 17:02:11 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [77](#msg-77) | SEND → | 17:02:16 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – | ⚠️ |
| [78](#msg-78) | ← RECEIVE | 17:02:16 | request:config-upgrade | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [79](#msg-79) | SEND → | 17:02:24 | response:config-upgrade | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [80](#msg-80) | ← RECEIVE | 17:02:25 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [81](#msg-81) | SEND → | 17:02:30 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [82](#msg-82) | ← RECEIVE | 17:02:32 | request:device-info | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [83](#msg-83) | SEND → | 17:02:32 | response:device-info | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [84](#msg-84) | ← RECEIVE | 17:02:32 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [85](#msg-85) | SEND → | 17:02:37 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [86](#msg-86) | ← RECEIVE | 17:02:37 | request:interface-info | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [87](#msg-87) | SEND → | 17:02:38 | response:interface-info | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [88](#msg-88) | ← RECEIVE | 17:02:38 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [89](#msg-89) | SEND → | 17:02:43 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [90](#msg-90) | ← RECEIVE | 17:02:43 | request:topology | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [91](#msg-91) | SEND → | 17:02:43 | response:topology | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [92](#msg-92) | ← RECEIVE | 17:02:43 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [93](#msg-93) | SEND → | 17:02:48 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [94](#msg-94) | ← RECEIVE | 17:02:49 | request:cli-exec | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [95](#msg-95) | SEND → | 17:02:49 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [96](#msg-96) | ← RECEIVE | 17:02:49 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [97](#msg-97) | SEND → | 17:02:54 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [98](#msg-98) | ← RECEIVE | 17:02:55 | request:cli-exec | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [99](#msg-99) | SEND → | 17:02:56 | response:cli-exec | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [100](#msg-100) | ← RECEIVE | 17:02:56 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |
| [101](#msg-101) | SEND → | 17:03:01 | info:work-info | `POST /pnp/WORK-REQUEST` | a23fd281… | – |  |
| [102](#msg-102) | ← RECEIVE | 17:03:02 | request:backoff | `HTTP/1.1 200 OK` | – | `test`/`test` | 🔑 |
| [103](#msg-103) | SEND → | 17:03:02 | response:backoff | `POST /pnp/WORK-RESPONSE` | a23fd281… | – |  |
| [104](#msg-104) | ← RECEIVE | 17:03:02 | info:work-info | `HTTP/1.1 200 OK` | → a23fd281… | – |  |

---

<a id="msg-01"></a>
## 01 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:00:26.594 (+0.000 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I1-P3-T11176-2` |
| 🔄 sid | keine sid (noch keine Session) |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I1-P3-T11176-2">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <reason>
      <reload>
        <message>Reload Command</message>
        <code>PnP Service Info 2408</code>
        <startupConfigPresent>true</startupConfigPresent>
      </reload>
    </reason>
  </info>
</pnp>
```

<a id="msg-02"></a>
## 02 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:27.123 (+0.529 s)*

| Info | Wert |
|---|---|
| Typ | `request:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I1-P3-T11176-2` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I1-P3-T11176-2">
    <deviceInfo type="all"/>
  </request>
</pnp>
```

<a id="msg-03"></a>
## 03 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:00:27.179 (+0.585 s)*

| Info | Wert |
|---|---|
| Typ | `response:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I1-P3-T11176-2` |
| 🔄 sid | keine sid (noch keine Session) |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I1-P3-T11176-2" success="1">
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
      <mainMemSize>644593128</mainMemSize>
      <ioMemSize>3145264</ioMemSize>
      <boardId>REMOVED_SECRET_20</boardId>
      <boardReworkId/>
      <processorRev/>
      <midplaneVersion/>
      <location/>
      <deviceType/>
    </hardwareInfo>
    <fileSystemList>
      <fileSystem name="crashinfo" type="disk" size="825638912" freespace="744820736" readable="true" writable="false"/>
      <fileSystem name="flash" type="disk" size="4967505920" freespace="2673790976" readable="true" writable="true"/>
      <fileSystem name="webui" type="disk" size="1319133184" freespace="1224937472" readable="true" writable="false"/>
      <fileSystem name="nvram" type="nvram" size="2097152" freespace="2071830" readable="true" writable="false"/>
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

<a id="msg-04"></a>
## 04 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:27.351 (+0.757 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I1-P3-T11176-2` |
| 🔄 sid | Element `<sid>b73b74e7-d795-4ec2-a7e4-1a957627cdbf</sid>` – Server VERGIBT erste sid |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I1-P3-T11176-2">
    <workInfo>
      <bye/>
      <sid>b73b74e7-d795-4ec2-a7e4-1a957627cdbf</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-05"></a>
## 05 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:00:32.358 (+5.764 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I2-P455-T79196-3` |
| 🔄 sid | Attribut `sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf"` – sid ERSTMALS verwendet – übernommen aus vorheriger Server-Antwort |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I2-P455-T79196-3">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
        <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I1-P3-T11176-2" success="1">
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
            <mainMemSize>644593128</mainMemSize>
            <ioMemSize>3145264</ioMemSize>
            <boardId>REMOVED_SECRET_20</boardId>
            <boardReworkId/>
            <processorRev/>
            <midplaneVersion/>
            <location/>
            <deviceType/>
          </hardwareInfo>
          <fileSystemList>
            <fileSystem name="crashinfo" type="disk" size="825638912" freespace="744820736" readable="true" writable="false"/>
            <fileSystem name="flash" type="disk" size="4967505920" freespace="2673790976" readable="true" writable="true"/>
            <fileSystem name="webui" type="disk" size="1319133184" freespace="1224937472" readable="true" writable="false"/>
            <fileSystem name="nvram" type="nvram" size="2097152" freespace="2071830" readable="true" writable="false"/>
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

<a id="msg-06"></a>
## 06 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:32.530 (+5.936 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I2-P455-T79196-3` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `show crypto pki certificates | inc Trustpoint` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I2-P455-T79196-3">
    <execCLI maxResponseSize="0">
      <cmd>show crypto pki certificates | inc Trustpoint</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-07"></a>
## 07 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:00:32.626 (+6.032 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I2-P455-T79196-3` |
| 🔄 sid | Attribut `sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I2-P455-T79196-3" success="1">
    <execLog>
      <dialogueLog>
        <sent>show crypto pki certificates | inc Trustpoint</sent>
        <received>
          <text>
  Associated Trustpoints: CISCO_IDEVID_SUDI 
  Associated Trustpoints: CISCO_IDEVID_SUDI Trustpool 
  Associated Trustpoints: CISCO_IDEVID_SUDI0 Trustpool 
  Associated Trustpoints: pnplabel MYCA 
  Associated Trustpoints: Trustpool SLA-TrustPoint 
  Associated Trustpoints: TP-self-signed-977988545 
</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
```

<a id="msg-08"></a>
## 08 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:32.796 (+6.202 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I2-P455-T79196-3` |
| 🔄 sid | Element `<sid>b73b74e7-d795-4ec2-a7e4-1a957627cdbf</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I2-P455-T79196-3">
    <workInfo>
      <bye/>
      <sid>b73b74e7-d795-4ec2-a7e4-1a957627cdbf</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-09"></a>
## 09 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:00:37.802 (+11.208 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I3-P455-T84640-4` |
| 🔄 sid | Attribut `sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I3-P455-T84640-4">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I2-P455-T79196-3" success="1">
          <execLog>
            <dialogueLog>
              <sent>show crypto pki certificates | inc Trustpoint</sent>
              <received>
                <text>
  Associated Trustpoints: CISCO_IDEVID_SUDI 
  Associated Trustpoints: CISCO_IDEVID_SUDI Trustpool 
  Associated Trustpoints: CISCO_IDEVID_SUDI0 Trustpool 
  Associated Trustpoints: pnplabel MYCA 
  Associated Trustpoints: Trustpool SLA-TrustPoint 
  Associated Trustpoints: TP-self-signed-977988545 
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

<a id="msg-10"></a>
## 10 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:37.971 (+11.378 s)*

| Info | Wert |
|---|---|
| Typ | `request:certificate-install` |
| Correlator | `CiscoPnP-1.0-R35.201014-I3-P455-T84640-4` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

> Hinweis: Quell-XML deklariert Namespace-Präfix(e) nicht (xsi) - nur zur Darstellung ergänzt

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:certificate-install" correlator="CiscoPnP-1.0-R35.201014-I3-P455-T84640-4">
    <certificateInstall>
      <cert>
        <uninstall>
          <trustpool xsi:type="xs:string"/>
        </uninstall>
      </cert>
    </certificateInstall>
  </request>
</pnp>
```

<a id="msg-11"></a>
## 11 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:00:38.029 (+11.436 s)*

| Info | Wert |
|---|---|
| Typ | `response:certificate-install` |
| Correlator | `CiscoPnP-1.0-R35.201014-I3-P455-T84640-4` |
| 🔄 sid | Attribut `sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
  <response xmlns="urn:cisco:pnp:certificate-install" correlator="CiscoPnP-1.0-R35.201014-I3-P455-T84640-4" success="1"/>
</pnp>
```

<a id="msg-12"></a>
## 12 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:38.199 (+11.605 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I3-P455-T84640-4` |
| 🔄 sid | Element `<sid>b73b74e7-d795-4ec2-a7e4-1a957627cdbf</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I3-P455-T84640-4">
    <workInfo>
      <bye/>
      <sid>b73b74e7-d795-4ec2-a7e4-1a957627cdbf</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-13"></a>
## 13 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:00:43.208 (+16.614 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I4-P455-T90044-5` |
| 🔄 sid | Attribut `sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I4-P455-T90044-5">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
        <response xmlns="urn:cisco:pnp:certificate-install" correlator="CiscoPnP-1.0-R35.201014-I3-P455-T84640-4" success="1"/>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-14"></a>
## 14 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:43.379 (+16.785 s)*

| Info | Wert |
|---|---|
| Typ | `request:capability` |
| Correlator | `CiscoPnP-1.0-R35.201014-I4-P455-T90044-5` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I4-P455-T90044-5"/>
</pnp>
```

<a id="msg-15"></a>
## 15 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:00:43.384 (+16.790 s)*

| Info | Wert |
|---|---|
| Typ | `response:capability` |
| Correlator | `CiscoPnP-1.0-R35.201014-I4-P455-T90044-5` |
| 🔄 sid | Attribut `sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
  <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I4-P455-T90044-5" success="1">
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

<a id="msg-16"></a>
## 16 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:43.556 (+16.963 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I4-P455-T90044-5` |
| 🔄 sid | Element `<sid>b73b74e7-d795-4ec2-a7e4-1a957627cdbf</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I4-P455-T90044-5">
    <workInfo>
      <bye/>
      <sid>b73b74e7-d795-4ec2-a7e4-1a957627cdbf</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-17"></a>
## 17 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:00:48.561 (+21.968 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I5-P455-T95400-6` |
| 🔄 sid | Attribut `sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I5-P455-T95400-6">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
        <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I4-P455-T90044-5" success="1">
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

<a id="msg-18"></a>
## 18 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:48.735 (+22.141 s)*

| Info | Wert |
|---|---|
| Typ | `request:device-auth` |
| Correlator | `CiscoPnP-1.0-R35.201014-I5-P455-T95400-6` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| 🛡️ Challenge | `e6eea5d8-8ae8-4202-8929-cab2477c15c6` (Server fordert device-auth an) |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:device-auth" correlator="CiscoPnP-1.0-R35.201014-I5-P455-T95400-6">
    <deviceAuth>
      <challenge-request>e6eea5d8-8ae8-4202-8929-cab2477c15c6</challenge-request>
      <encryption-method>RSA</encryption-method>
      <hash-method>SHA256</hash-method>
    </deviceAuth>
  </request>
</pnp>
```

<a id="msg-19"></a>
## 19 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:00:48.999 (+22.405 s)*

| Info | Wert |
|---|---|
| Typ | `response:device-auth` |
| Correlator | `CiscoPnP-1.0-R35.201014-I5-P455-T95400-6` |
| 🔄 sid | Attribut `sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf"` – sid unverändert |
| 🛡️ Challenge-Response | 344 Zeichen, SUDI-Zertifikat mitgesendet: ja |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
  <response xmlns="urn:cisco:pnp:device-auth" correlator="CiscoPnP-1.0-R35.201014-I5-P455-T95400-6" success="1">
    <auth>
      <challenge-response>lEymkGWgVyHC9ArAqNvPSuaOKnz7niMcazy0ZAK42Qgl03QWOWuSC2/HPFAwJq/Z5QH9IuW2ZAMCw0eQyqwMFw+KR82o8Z47jN/A1MgqKwHeM8JDd6dMDIDz+mZ3YLX0BZZSoUX25okGmdq6Z543R1m09FL7LyH89LEkpiXOE+NBYdjHt5DphadnqsBdOm16v3AWWFvAKmNW8bKufoGaI2f5Zwa626Z8OIr26RxQvXmfHR8PwLO6BF3uqHE9zGDrktbhzBsAjQ3brUfsYGkzjZoTRkyvQyCnwhvAdyVUgUEK0AW9I907O8FUxAYbkt7IUhToqNdBVR1tKGqCneP+Qg==</challenge-response>
      <sudi-cert>LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCk1JSUQyVENDQXNHZ0F3SUJBZ0lLQ0FpUU4zQkVLSmhlcHpBTkJna3Foa2lHOXcwQkFRc0ZBREF4TVI4d0hRWUQKVlFRREV4WklhV2RvSUVGemMzVnlZVzVqWlNCVFZVUkpJRU5CTVE0d0RBWURWUVFLRXdWRGFYTmpiekFnRncweQpOVEF5TWpBeE9ERXlORGhhR0E4eU1EazVNRGd3T1RJd05UZ3lObG93Y1RFck1Da0dBMVVFQlJNaVVFbEVPa001Ck1qQXdRMWd0T0ZBdE1sZ3lSeUJUVGpwR1NrTXlPVEE0TVVjeVdERU9NQXdHQTFVRUNoTUZRMmx6WTI4eEdEQVcKQmdOVkJBc1REMEZEVkMweUlFeHBkR1VnVTFWRVNURVlNQllHQTFVRUF4TVBRemt5TURCRFdDMDRVQzB5V0RKSApNSUlCSWpBTkJna3Foa2lHOXcwQkFRRUZBQU9DQVE4QU1JSUJDZ0tDQVFFQXFXZDFPSUxZUm1QbXpDTEU1QnhHCnNJSFlra3ZuTlZ6VURyc2Y1OFo1VCsvSlRvK09Yb3VDZU9EdUwwaDJUc0xueGJWNkdSY28zbmRGWUhjYWt1REgKUjA2eUtucDR2aEtraWthdXY4emhoU25ZR3JhU2xaYU1LMUNUY0RhOCtqdURUMDVhbThLaEJURDErbGhNS3BkTQpLWWpSM0FESWNadXhMUXBLUE1xV2FlM2Zpb29WU3lYZlpHVW1neTRxdGJSRmJwc0c3MEdyTjc3WGw5YUtCeUNZCjl4VDl1OFFKR3pyL0htbHBVTThKOEorZDhOblJXcFBXNXRRb002bVZYLy9DRFlBU2ZiVjRXYlR3RklhajBiYjMKZHpFVHBVYlVsZEk5VW91MXZSbkx5ZjRWYUEwVm9semFKWHJLNGdDTEJxMWgrZERUejlmTyt5VTk0SUNZM3E0WAp6UUlEQVFBQm80R3dNSUd0TUE0R0ExVWREd0VCL3dRRUF3SUY0REFNQmdOVkhSTUJBZjhFQWpBQU1COEdBMVVkCkl3UVlNQmFBRk9wcm83bkJFNWQrRy9zNmpXaGdCemxmaDBqNk1FMEdBMVVkRVFSR01FU2dRZ1lKS3dZQkJBRUoKRlFJRG9EVVRNME5vYVhCSlJEMUZWWE40VG1kWmFITXdSVEpKUlZGRlFVRmpRVUZCUVVGQlFVRkJRVUZCUVVGQgpRVUZCUVVGQlFVRkJQVEFkQmdOVkhRNEVGZ1FVcHFrVDg1MGFHVEkzNDVWUkpHVld1Mk9vQnlrd0RRWUpLb1pJCmh2Y05BUUVMQlFBRGdnRUJBRG9oQUEwQTBhOXNqUlhLWGR2NmVJMXVraEsxUytUL3BiRnFqcXEvZTlTWVhFQy8KNkNiNTJjU3c2OWs0N1JLWW83VHB3S0pTTFZXaHV0c3hzZk15REFHMERoWmRubWV6djlKMVhESWZwL1RGckphZwpSOGRYbjdtUUlnUzE5bVZCd1E5QStwbU1uOWY0Q0tOMXNDNTFjMzJzeE91OVFWbGR1RjJlUmZtYnAzZFppSGwxCjJ5VVdVcFlGaCtsZ240YzNOeDMvSW84NFVmK0xsbThTZFZoNmttVmVCdE1weDQvNkFQMHFqV2p1cnRoZUthYzIKQ1dXTHgzeG9GWGNSSFl5YXhOcnZWUVZTOG9hZGdVbXY2NWdRRUhyblk5WlZNRS9JN3M1VXlxY0JtZHM4am1CRgorRDAra0V2SWxhYk5sR3BnVWlhaE9YS2l0a3FETEU1MmkvUVFUdnc9Ci0tLS0tRU5EIENFUlRJRklDQVRFLS0tLS0K</sudi-cert>
      <encryption-method>RSA</encryption-method>
      <hashing-method>SHA256</hashing-method>
    </auth>
  </response>
</pnp>
```

<a id="msg-20"></a>
## 20 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:49.177 (+22.583 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I5-P455-T95400-6` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server vergibt NEUE sid (vorher b73b74e7…) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I5-P455-T95400-6">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-21"></a>
## 21 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:00:54.185 (+27.591 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I6-P455-T101024-7` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid ERSTMALS verwendet – übernommen aus vorheriger Server-Antwort |
| authRequired (Gerät) | `false` |
| 🛡️ Challenge-Response | 344 Zeichen, SUDI-Zertifikat mitgesendet: ja |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I6-P455-T101024-7">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="b73b74e7-d795-4ec2-a7e4-1a957627cdbf">
        <response xmlns="urn:cisco:pnp:device-auth" correlator="CiscoPnP-1.0-R35.201014-I5-P455-T95400-6" success="1">
          <auth>
            <challenge-response>lEymkGWgVyHC9ArAqNvPSuaOKnz7niMcazy0ZAK42Qgl03QWOWuSC2/HPFAwJq/Z5QH9IuW2ZAMCw0eQyqwMFw+KR82o8Z47jN/A1MgqKwHeM8JDd6dMDIDz+mZ3YLX0BZZSoUX25okGmdq6Z543R1m09FL7LyH89LEkpiXOE+NBYdjHt5DphadnqsBdOm16v3AWWFvAKmNW8bKufoGaI2f5Zwa626Z8OIr26RxQvXmfHR8PwLO6BF3uqHE9zGDrktbhzBsAjQ3brUfsYGkzjZoTRkyvQyCnwhvAdyVUgUEK0AW9I907O8FUxAYbkt7IUhToqNdBVR1tKGqCneP+Qg==</challenge-response>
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

<a id="msg-22"></a>
## 22 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:54.358 (+27.764 s)*

| Info | Wert |
|---|---|
| Typ | `request:capability` |
| Correlator | `CiscoPnP-1.0-R35.201014-I6-P455-T101024-7` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I6-P455-T101024-7"/>
</pnp>
```

<a id="msg-23"></a>
## 23 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:00:54.363 (+27.770 s)*

| Info | Wert |
|---|---|
| Typ | `response:capability` |
| Correlator | `CiscoPnP-1.0-R35.201014-I6-P455-T101024-7` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I6-P455-T101024-7" success="1">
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

<a id="msg-24"></a>
## 24 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:00:54.535 (+27.941 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I6-P455-T101024-7` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I6-P455-T101024-7">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-25"></a>
## 25 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:00:59.542 (+32.948 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I7-P455-T106380-8` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I7-P455-T106380-8">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I6-P455-T101024-7" success="1">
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

<a id="msg-26"></a>
## 26 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:02.205 (+35.611 s)*

| Info | Wert |
|---|---|
| Typ | `request:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I7-P455-T106380-8` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I7-P455-T106380-8">
    <deviceInfo type="all"/>
  </request>
</pnp>
```

<a id="msg-27"></a>
## 27 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:02.260 (+35.666 s)*

| Info | Wert |
|---|---|
| Typ | `response:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I7-P455-T106380-8` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I7-P455-T106380-8" success="1">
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
      <mainMemSize>644593128</mainMemSize>
      <ioMemSize>3145264</ioMemSize>
      <boardId>REMOVED_SECRET_20</boardId>
      <boardReworkId/>
      <processorRev/>
      <midplaneVersion/>
      <location/>
      <deviceType/>
    </hardwareInfo>
    <fileSystemList>
      <fileSystem name="crashinfo" type="disk" size="825638912" freespace="744820736" readable="true" writable="false"/>
      <fileSystem name="flash" type="disk" size="4967505920" freespace="2673790976" readable="true" writable="true"/>
      <fileSystem name="webui" type="disk" size="1319133184" freespace="1224466432" readable="true" writable="false"/>
      <fileSystem name="nvram" type="nvram" size="2097152" freespace="2071830" readable="true" writable="false"/>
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

<a id="msg-28"></a>
## 28 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:02.443 (+35.849 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I7-P455-T106380-8` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I7-P455-T106380-8">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-29"></a>
## 29 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:01:07.449 (+40.855 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I8-P455-T114288-9` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I8-P455-T114288-9">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I7-P455-T106380-8" success="1">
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
            <mainMemSize>644593128</mainMemSize>
            <ioMemSize>3145264</ioMemSize>
            <boardId>REMOVED_SECRET_20</boardId>
            <boardReworkId/>
            <processorRev/>
            <midplaneVersion/>
            <location/>
            <deviceType/>
          </hardwareInfo>
          <fileSystemList>
            <fileSystem name="crashinfo" type="disk" size="825638912" freespace="744820736" readable="true" writable="false"/>
            <fileSystem name="flash" type="disk" size="4967505920" freespace="2673790976" readable="true" writable="true"/>
            <fileSystem name="webui" type="disk" size="1319133184" freespace="1224466432" readable="true" writable="false"/>
            <fileSystem name="nvram" type="nvram" size="2097152" freespace="2071830" readable="true" writable="false"/>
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

<a id="msg-30"></a>
## 30 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:07.640 (+41.046 s)*

| Info | Wert |
|---|---|
| Typ | `request:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I8-P455-T114288-9` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I8-P455-T114288-9">
    <deviceInfo type="all"/>
  </request>
</pnp>
```

<a id="msg-31"></a>
## 31 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:07.696 (+41.103 s)*

| Info | Wert |
|---|---|
| Typ | `response:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I8-P455-T114288-9` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I8-P455-T114288-9" success="1">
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
      <mainMemSize>644593128</mainMemSize>
      <ioMemSize>3145264</ioMemSize>
      <boardId>REMOVED_SECRET_20</boardId>
      <boardReworkId/>
      <processorRev/>
      <midplaneVersion/>
      <location/>
      <deviceType/>
    </hardwareInfo>
    <fileSystemList>
      <fileSystem name="crashinfo" type="disk" size="825638912" freespace="744820736" readable="true" writable="false"/>
      <fileSystem name="flash" type="disk" size="4967505920" freespace="2673790976" readable="true" writable="true"/>
      <fileSystem name="webui" type="disk" size="1319133184" freespace="1224269824" readable="true" writable="false"/>
      <fileSystem name="nvram" type="nvram" size="2097152" freespace="2071830" readable="true" writable="false"/>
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

<a id="msg-32"></a>
## 32 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:07.923 (+41.329 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I8-P455-T114288-9` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I8-P455-T114288-9">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-33"></a>
## 33 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:01:12.929 (+46.336 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I9-P455-T119768-10` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I9-P455-T119768-10">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I8-P455-T114288-9" success="1">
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
            <mainMemSize>644593128</mainMemSize>
            <ioMemSize>3145264</ioMemSize>
            <boardId>REMOVED_SECRET_20</boardId>
            <boardReworkId/>
            <processorRev/>
            <midplaneVersion/>
            <location/>
            <deviceType/>
          </hardwareInfo>
          <fileSystemList>
            <fileSystem name="crashinfo" type="disk" size="825638912" freespace="744820736" readable="true" writable="false"/>
            <fileSystem name="flash" type="disk" size="4967505920" freespace="2673790976" readable="true" writable="true"/>
            <fileSystem name="webui" type="disk" size="1319133184" freespace="1224269824" readable="true" writable="false"/>
            <fileSystem name="nvram" type="nvram" size="2097152" freespace="2071830" readable="true" writable="false"/>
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

<a id="msg-34"></a>
## 34 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:13.112 (+46.518 s)*

| Info | Wert |
|---|---|
| Typ | `request:capability` |
| Correlator | `CiscoPnP-1.0-R35.201014-I9-P455-T119768-10` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I9-P455-T119768-10"/>
</pnp>
```

<a id="msg-35"></a>
## 35 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:13.118 (+46.525 s)*

| Info | Wert |
|---|---|
| Typ | `response:capability` |
| Correlator | `CiscoPnP-1.0-R35.201014-I9-P455-T119768-10` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I9-P455-T119768-10" success="1">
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

<a id="msg-36"></a>
## 36 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:13.306 (+46.712 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I9-P455-T119768-10` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I9-P455-T119768-10">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-37"></a>
## 37 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:01:18.312 (+51.718 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I10-P455-T125152-11` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I10-P455-T125152-11">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:capability" correlator="CiscoPnP-1.0-R35.201014-I9-P455-T119768-10" success="1">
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

<a id="msg-38"></a>
## 38 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:18.502 (+51.908 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I10-P455-T125152-11` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `show pnp stack-info` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I10-P455-T125152-11">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>show pnp stack-info</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-39"></a>
## 39 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:18.556 (+51.962 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I10-P455-T125152-11` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I10-P455-T125152-11" success="1">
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

<a id="msg-40"></a>
## 40 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:18.748 (+52.155 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I10-P455-T125152-11` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I10-P455-T125152-11">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-41"></a>
## 41 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:01:23.755 (+57.162 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I11-P455-T130592-12` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I11-P455-T130592-12">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I10-P455-T125152-11" success="1">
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

<a id="msg-42"></a>
## 42 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:23.936 (+57.342 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I11-P455-T130592-12` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `show version` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I11-P455-T130592-12">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>show version</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-43"></a>
## 43 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:23.989 (+57.395 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I11-P455-T130592-12` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I11-P455-T130592-12" success="1">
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
lkjlkj uptime is 2 minutes
Uptime for this control processor is 4 minutes
System returned to ROM by Reload Command at 14:56:22 UTC Sat Oct 17 2026
System restarted at 14:58:54 UTC Sat Oct 17 2026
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
cisco C9200CX-8P-2X2G (ARM64) processor with 629485K/3071K bytes of memory.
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

<a id="msg-44"></a>
## 44 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:24.185 (+57.591 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I11-P455-T130592-12` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I11-P455-T130592-12">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-45"></a>
## 45 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:01:29.189 (+62.595 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I12-P455-T136028-13` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I12-P455-T136028-13">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I11-P455-T130592-12" success="1">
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
lkjlkj uptime is 2 minutes
Uptime for this control processor is 4 minutes
System returned to ROM by Reload Command at 14:56:22 UTC Sat Oct 17 2026
System restarted at 14:58:54 UTC Sat Oct 17 2026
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
cisco C9200CX-8P-2X2G (ARM64) processor with 629485K/3071K bytes of memory.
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

<a id="msg-46"></a>
## 46 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:29.372 (+62.778 s)*

| Info | Wert |
|---|---|
| Typ | `request:topology` |
| Correlator | `CiscoPnP-1.0-R35.201014-I12-P455-T136028-13` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I12-P455-T136028-13"/>
</pnp>
```

<a id="msg-47"></a>
## 47 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:29.378 (+62.784 s)*

| Info | Wert |
|---|---|
| Typ | `response:topology` |
| Correlator | `CiscoPnP-1.0-R35.201014-I12-P455-T136028-13` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I12-P455-T136028-13" success="1"/>
</pnp>
```

<a id="msg-48"></a>
## 48 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:29.564 (+62.970 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I12-P455-T136028-13` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I12-P455-T136028-13">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-49"></a>
## 49 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:01:34.571 (+67.977 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I13-P455-T141408-14` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I13-P455-T141408-14">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I12-P455-T136028-13" success="1"/>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-50"></a>
## 50 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:34.755 (+68.161 s)*

| Info | Wert |
|---|---|
| Typ | `request:interface-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I13-P455-T141408-14` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I13-P455-T141408-14">
    <interfaceInfo type="all" status="all" details="brief"/>
  </request>
</pnp>
```

<a id="msg-51"></a>
## 51 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:34.762 (+68.168 s)*

| Info | Wert |
|---|---|
| Typ | `response:interface-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I13-P455-T141408-14` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I13-P455-T141408-14" success="1">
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

<a id="msg-52"></a>
## 52 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:34.952 (+68.358 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I13-P455-T141408-14` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I13-P455-T141408-14">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-53"></a>
## 53 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:01:39.957 (+73.363 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I14-P455-T146796-15` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I14-P455-T146796-15">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I13-P455-T141408-14" success="1">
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

<a id="msg-54"></a>
## 54 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:40.143 (+73.549 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I14-P455-T146796-15` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `show license summary` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I14-P455-T146796-15">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>show license summary</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-55"></a>
## 55 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:40.198 (+73.604 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I14-P455-T146796-15` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I14-P455-T146796-15" success="1">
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

<a id="msg-56"></a>
## 56 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:40.390 (+73.796 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I14-P455-T146796-15` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I14-P455-T146796-15">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-57"></a>
## 57 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:01:45.419 (+78.825 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I15-P455-T152260-16` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I15-P455-T152260-16">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I14-P455-T146796-15" success="1">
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

<a id="msg-58"></a>
## 58 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:45.607 (+79.013 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I15-P455-T152260-16` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `dir flash: | include bin|pkg` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I15-P455-T152260-16">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>dir flash: | include bin|pkg</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-59"></a>
## 59 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:46.220 (+79.626 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I15-P455-T152260-16` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I15-P455-T152260-16" success="1">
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

<a id="msg-60"></a>
## 60 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:46.408 (+79.814 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I15-P455-T152260-16` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I15-P455-T152260-16">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-61"></a>
## 61 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:01:51.416 (+84.822 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I16-P455-T158256-17` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I16-P455-T158256-17">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I15-P455-T152260-16" success="1">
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

<a id="msg-62"></a>
## 62 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:51.603 (+85.009 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I16-P455-T158256-17` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `delete /force flash:dir_copy` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I16-P455-T158256-17">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>delete /force flash:dir_copy</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-63"></a>
## 63 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:51.661 (+85.067 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I16-P455-T158256-17` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I16-P455-T158256-17" success="1">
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

<a id="msg-64"></a>
## 64 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:51.852 (+85.258 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I16-P455-T158256-17` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I16-P455-T158256-17">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-65"></a>
## 65 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:01:56.857 (+90.263 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I17-P455-T163696-18` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I17-P455-T163696-18">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I16-P455-T158256-17" success="1">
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

<a id="msg-66"></a>
## 66 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:57.041 (+90.447 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I17-P455-T163696-18` |
| 🔄 sid | keine sid im Body |
| 🔑 Credentials | keine im Root-Element |
| CLI-Befehle | `dir flash: | redirect flash:dir_copy` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I17-P455-T163696-18">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>dir flash: | redirect flash:dir_copy</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-67"></a>
## 67 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:01:57.679 (+91.085 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I17-P455-T163696-18` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I17-P455-T163696-18" success="1">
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

<a id="msg-68"></a>
## 68 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:01:57.869 (+91.275 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I17-P455-T163696-18` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I17-P455-T163696-18">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-69"></a>
## 69 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:02:02.877 (+96.283 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I18-P455-T169716-19` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I18-P455-T169716-19">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I17-P455-T163696-18" success="1">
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

<a id="msg-70"></a>
## 70 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:03.131 (+96.537 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I18-P455-T169716-19` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** **← ERSTMALS Credentials** |
| CLI-Befehle | `copy running-config startup-config` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I18-P455-T169716-19">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>copy running-config startup-config</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-71"></a>
## 71 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:02:05.377 (+98.783 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I18-P455-T169716-19` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I18-P455-T169716-19" success="1">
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

<a id="msg-72"></a>
## 72 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:05.563 (+98.969 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I18-P455-T169716-19` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I18-P455-T169716-19">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-73"></a>
## 73 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:02:10.570 (+103.976 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I19-P455-T177408-20` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `false` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I19-P455-T177408-20">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I18-P455-T169716-19" success="1">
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

<a id="msg-74"></a>
## 74 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:10.752 (+104.158 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-config` |
| Correlator | `CiscoPnP-1.0-R35.201014-I19-P455-T177408-20` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** · `noCheckTime="180"` |
| CLI-Befehle | `hostname lkjlkjlkj` |
| HTTP-Auth-Header | keine |

> Hinweis: Quell-XML deklariert Namespace-Präfix(e) nicht (xsi) - nur zur Darstellung ergänzt

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test" noCheckTime="180">
  <request xmlns="urn:cisco:pnp:cli-config" correlator="CiscoPnP-1.0-R35.201014-I19-P455-T177408-20">
    <configApply action-on-fail="stop">
      <config-data>
        <cli-config-data>
          <cmd xsi:type="xs:string">hostname lkjlkjlkj</cmd>
        </cli-config-data>
      </config-data>
    </configApply>
  </request>
</pnp>
```

<a id="msg-75"></a>
## 75 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:02:10.940 (+104.346 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-config` |
| Correlator | `CiscoPnP-1.0-R35.201014-I19-P455-T177408-20` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:cli-config" correlator="CiscoPnP-1.0-R35.201014-I19-P455-T177408-20" success="1"/>
</pnp>
```

<a id="msg-76"></a>
## 76 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:11.405 (+104.811 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I19-P455-T177408-20` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I19-P455-T177408-20">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-77"></a>
## 77 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:02:16.411 (+109.817 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I20-P455-T183252-21` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `true` ⚠️ **Änderung false → true** |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I20-P455-T183252-21">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:cli-config" correlator="CiscoPnP-1.0-R35.201014-I19-P455-T177408-20" success="1"/>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-78"></a>
## 78 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:16.605 (+110.012 s)*

| Info | Wert |
|---|---|
| Typ | `request:config-upgrade` |
| Correlator | `CiscoPnP-1.0-R35.201014-I20-P455-T183252-21` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** · `noCheckTime="60"` · `postReloadPriv="ztd"` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test" noCheckTime="60" postReloadPriv="ztd">
  <request xmlns="urn:cisco:pnp:config-upgrade" correlator="CiscoPnP-1.0-R35.201014-I20-P455-T183252-21">
    <config details="errors" rollback="all">
      <copy>
        <source>
          <uri>api/v1/file/onetimedownload/fce47ab9-daff-4478-a2ae-34ec58ada638</uri>
        </source>
        <applyTo>running</applyTo>
      </copy>
    </config>
    <noReload/>
  </request>
</pnp>
```

<a id="msg-79"></a>
## 79 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:02:24.815 (+118.221 s)*

| Info | Wert |
|---|---|
| Typ | `response:config-upgrade` |
| Correlator | `CiscoPnP-1.0-R35.201014-I20-P455-T183252-21` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:config-upgrade" correlator="CiscoPnP-1.0-R35.201014-I20-P455-T183252-21" success="1">
    <serviceLog>
%This command is deprecated.  Use the command in exec mode instead% You already have RSA keys defined named dnac-sda.
% They will be replaced.
% The key modulus size is 2048 bits
% Generating 2048 bit RSA keys, keys will be non-exportable...
[OK] (elapsed time was 2 seconds)
 SECURITY WARNING - Module: SNMP, Command: snmp-server community * ro , Reason: Legacy protocol poses data confidentiality and integrity risks due to lack of encryption and authentication, Description: SNMP community string configured - uses insecure SNMPv1/v2c protocol vulnerable to eavesdropping, Remediation: Configure snmp v3 user
</serviceLog>
  </response>
</pnp>
```

<a id="msg-80"></a>
## 80 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:25.002 (+118.408 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I20-P455-T183252-21` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I20-P455-T183252-21">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-81"></a>
## 81 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:02:30.008 (+123.414 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I21-P455-T196848-22` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I21-P455-T196848-22">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:config-upgrade" correlator="CiscoPnP-1.0-R35.201014-I20-P455-T183252-21" success="1">
          <serviceLog>
%This command is deprecated.  Use the command in exec mode instead% You already have RSA keys defined named dnac-sda.
% They will be replaced.
% The key modulus size is 2048 bits
% Generating 2048 bit RSA keys, keys will be non-exportable...
[OK] (elapsed time was 2 seconds)
 SECURITY WARNING - Module: SNMP, Command: snmp-server community * ro , Reason: Legacy protocol poses data confidentiality and integrity risks due to lack of encryption and authentication, Description: SNMP community string configured - uses insecure SNMPv1/v2c protocol vulnerable to eavesdropping, Remediation: Configure snmp v3 user
</serviceLog>
        </response>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-82"></a>
## 82 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:32.310 (+125.716 s)*

| Info | Wert |
|---|---|
| Typ | `request:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I21-P455-T196848-22` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I21-P455-T196848-22">
    <deviceInfo type="all"/>
  </request>
</pnp>
```

<a id="msg-83"></a>
## 83 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:02:32.505 (+125.911 s)*

| Info | Wert |
|---|---|
| Typ | `response:device-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I21-P455-T196848-22` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I21-P455-T196848-22" success="1">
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
      <mainMemSize>644593128</mainMemSize>
      <ioMemSize>3145264</ioMemSize>
      <boardId>REMOVED_SECRET_20</boardId>
      <boardReworkId/>
      <processorRev/>
      <midplaneVersion/>
      <location/>
      <deviceType/>
    </hardwareInfo>
    <fileSystemList>
      <fileSystem name="crashinfo" type="disk" size="825638912" freespace="744865792" readable="true" writable="false"/>
      <fileSystem name="flash" type="disk" size="4967505920" freespace="2620993536" readable="true" writable="true"/>
      <fileSystem name="webui" type="disk" size="1319133184" freespace="1224794112" readable="true" writable="false"/>
      <fileSystem name="nvram" type="nvram" size="2097152" freespace="2071828" readable="true" writable="false"/>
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

<a id="msg-84"></a>
## 84 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:32.694 (+126.100 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I21-P455-T196848-22` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I21-P455-T196848-22">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-85"></a>
## 85 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:02:37.698 (+131.105 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I22-P455-T204540-23` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I22-P455-T204540-23">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:device-info" correlator="CiscoPnP-1.0-R35.201014-I21-P455-T196848-22" success="1">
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
            <mainMemSize>644593128</mainMemSize>
            <ioMemSize>3145264</ioMemSize>
            <boardId>REMOVED_SECRET_20</boardId>
            <boardReworkId/>
            <processorRev/>
            <midplaneVersion/>
            <location/>
            <deviceType/>
          </hardwareInfo>
          <fileSystemList>
            <fileSystem name="crashinfo" type="disk" size="825638912" freespace="744865792" readable="true" writable="false"/>
            <fileSystem name="flash" type="disk" size="4967505920" freespace="2620993536" readable="true" writable="true"/>
            <fileSystem name="webui" type="disk" size="1319133184" freespace="1224794112" readable="true" writable="false"/>
            <fileSystem name="nvram" type="nvram" size="2097152" freespace="2071828" readable="true" writable="false"/>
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

<a id="msg-86"></a>
## 86 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:37.942 (+131.348 s)*

| Info | Wert |
|---|---|
| Typ | `request:interface-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I22-P455-T204540-23` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I22-P455-T204540-23">
    <interfaceInfo type="all" status="all" details="brief"/>
  </request>
</pnp>
```

<a id="msg-87"></a>
## 87 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:02:38.086 (+131.492 s)*

| Info | Wert |
|---|---|
| Typ | `response:interface-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I22-P455-T204540-23` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I22-P455-T204540-23" success="1">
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

<a id="msg-88"></a>
## 88 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:38.276 (+131.682 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I22-P455-T204540-23` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I22-P455-T204540-23">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-89"></a>
## 89 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:02:43.283 (+136.690 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I23-P455-T210124-24` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I23-P455-T210124-24">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:interface-info" correlator="CiscoPnP-1.0-R35.201014-I22-P455-T204540-23" success="1">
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

<a id="msg-90"></a>
## 90 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:43.468 (+136.874 s)*

| Info | Wert |
|---|---|
| Typ | `request:topology` |
| Correlator | `CiscoPnP-1.0-R35.201014-I23-P455-T210124-24` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I23-P455-T210124-24"/>
</pnp>
```

<a id="msg-91"></a>
## 91 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:02:43.612 (+137.018 s)*

| Info | Wert |
|---|---|
| Typ | `response:topology` |
| Correlator | `CiscoPnP-1.0-R35.201014-I23-P455-T210124-24` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I23-P455-T210124-24" success="1"/>
</pnp>
```

<a id="msg-92"></a>
## 92 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:43.801 (+137.207 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I23-P455-T210124-24` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I23-P455-T210124-24">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-93"></a>
## 93 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:02:48.807 (+142.214 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I24-P455-T215648-25` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I24-P455-T215648-25">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:topology" correlator="CiscoPnP-1.0-R35.201014-I23-P455-T210124-24" success="1"/>
      </pnp>
    </lastResponse>
  </info>
</pnp>
```

<a id="msg-94"></a>
## 94 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:49.007 (+142.413 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I24-P455-T215648-25` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| CLI-Befehle | `show platform software yang-management process` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I24-P455-T215648-25">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>show platform software yang-management process</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-95"></a>
## 95 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:02:49.711 (+143.117 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I24-P455-T215648-25` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I24-P455-T215648-25" success="1">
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

<a id="msg-96"></a>
## 96 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:49.909 (+143.315 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I24-P455-T215648-25` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I24-P455-T215648-25">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-97"></a>
## 97 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:02:54.915 (+148.321 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I25-P455-T221756-26` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I25-P455-T221756-26">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I24-P455-T215648-25" success="1">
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

<a id="msg-98"></a>
## 98 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:55.102 (+148.508 s)*

| Info | Wert |
|---|---|
| Typ | `request:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I25-P455-T221756-26` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| CLI-Befehle | `copy running-config startup-config` |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I25-P455-T221756-26">
    <execCLI maxResponseSize="10000" xsd="false">
      <cmd>copy running-config startup-config</cmd>
    </execCLI>
  </request>
</pnp>
```

<a id="msg-99"></a>
## 99 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:02:56.028 (+149.434 s)*

| Info | Wert |
|---|---|
| Typ | `response:cli-exec` |
| Correlator | `CiscoPnP-1.0-R35.201014-I25-P455-T221756-26` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I25-P455-T221756-26" success="1">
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

<a id="msg-100"></a>
## 100 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:02:56.613 (+150.019 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I25-P455-T221756-26` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I25-P455-T221756-26">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

<a id="msg-101"></a>
## 101 · 🟦 SEND → · `POST /pnp/WORK-REQUEST`

*17:03:01.619 (+155.025 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I26-P455-T228460-27` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| authRequired (Gerät) | `true` |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I26-P455-T228460-27">
    <deviceId>
      <udi>PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20</udi>
      <SUDI>PID:C9200CX-8P-2X2G,SN:REMOVED_SECRET_20</SUDI>
      <macAddress/>
      <hostname>lkjlkj</hostname>
      <authRequired>true</authRequired>
      <viaProxy>false</viaProxy>
    </deviceId>
    <lastResponse>
      <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
        <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R35.201014-I25-P455-T221756-26" success="1">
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

<a id="msg-102"></a>
## 102 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:03:02.226 (+155.633 s)*

| Info | Wert |
|---|---|
| Typ | `request:backoff` |
| Correlator | `CiscoPnP-1.0-R35.201014-I26-P455-T228460-27` |
| 🔄 sid | keine sid im Body |
| 🔑 **Credentials** | **`usr="test"` `pwd="test"`** |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" usr="test" pwd="test">
  <request xmlns="urn:cisco:pnp:backoff" correlator="CiscoPnP-1.0-R35.201014-I26-P455-T228460-27">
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

<a id="msg-103"></a>
## 103 · 🟦 SEND → · `POST /pnp/WORK-RESPONSE`

*17:03:02.373 (+155.779 s)*

| Info | Wert |
|---|---|
| Typ | `response:backoff` |
| Correlator | `CiscoPnP-1.0-R35.201014-I26-P455-T228460-27` |
| 🔄 sid | Attribut `sid="a23fd281-0066-435e-9ec8-7772fb1a24ee"` – sid unverändert |
| HTTP-Auth-Header | keine |

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="a23fd281-0066-435e-9ec8-7772fb1a24ee">
  <response xmlns="urn:cisco:pnp:backoff" correlator="CiscoPnP-1.0-R35.201014-I26-P455-T228460-27" success="1"/>
</pnp>
```

<a id="msg-104"></a>
## 104 · 🟩 ← RECEIVE · `HTTP/1.1 200 OK`

*17:03:02.549 (+155.956 s)*

| Info | Wert |
|---|---|
| Typ | `info:work-info` |
| Correlator | `CiscoPnP-1.0-R35.201014-I26-P455-T228460-27` |
| 🔄 sid | Element `<sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>` – Server bestätigt sid (unverändert) |
| 🔑 Credentials | keine im Root-Element |
| HTTP-Auth-Header | keine |

```xml
<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20">
  <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I26-P455-T228460-27">
    <workInfo>
      <bye/>
      <sid>a23fd281-0066-435e-9ec8-7772fb1a24ee</sid>
    </workInfo>
  </info>
</pnp>
```

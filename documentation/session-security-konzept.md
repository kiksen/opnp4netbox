# Session- und Device-Auth-Konzept für PnP

Status: Konzept. Umgesetzt: serverseitige `sid` pro Device (Spalte `device.sid`) und Wechsel nach erfolgreicher Device-Auth.

## Kernidee

Die `sid` ist nur ein Bearer-Token und beweist keine Identität. Identität beweist allein die Signatur der Challenge (device-auth, SUDI-Zertifikat). Die Session ist der Zustand, den wir nach so einem Beweis eine begrenzte Zeit lang glauben.

Der Server merkt nicht, wenn ein Switch ausgeschaltet oder abgezogen wird (alles ist zustandslos). Deshalb muss das Vertrauen von selbst auslaufen und bei jedem Widerspruch sofort verfallen.

## Bedrohungen

1. **Fremdes Gerät gibt sich als anderes aus** (gefälschte UDI/Serial) und bekommt usr/pwd.
2. **Session-Klau**: Die `sid` wird im Klartext-HTTP mitgelesen oder per MITM gestohlen.
3. **Replay**: Eine aufgezeichnete Challenge-Response wird erneut gesendet.
4. **Austausch nach der Auth**: Der Switch wird abgezogen und ein Angreifer übernimmt mit der `sid` weiter.
5. **Gestohlener echter Switch**: Er hat ein gültiges SUDI. Die Device-Auth kann das nicht erkennen.
6. **Falschen Angaben des Geräts glauben**: Der Angreifer kontrolliert das XML selbst, auch `securityAdvise` (Basis von `is_encrypted`) und `viaProxy`.

## Konzept

### 1. Session als Zustandsautomat

Der Server vergibt die `sid` mit einem CSPRNG (mindestens 128 Bit). Zustände:

- `anonymous`: Das Gerät hat sich gemeldet, aber nichts bewiesen.
- `challenged`: Wir haben eine Challenge gesendet.
- `authenticated`: Die Signatur wurde erfolgreich geprüft.

Eine `authenticated`-Session gehört genau einem Device (UDI) und einer Transportart.

### 2. `sid` bei der Auth wechseln

Nach erfolgreicher Prüfung vergeben wir eine neue `sid`. Eine vorher abgegriffene `sid` (Session Fixation) ist damit wertlos, die alte verfällt sofort.

### 3. Challenge-Regeln

- Pro Session zufällig (UUID4) und nur einmal gültig.
- Kurze Lebensdauer, etwa 30–60 Sekunden.
- An die Session gebunden: Eine Antwort auf eine andere Challenge wird abgelehnt.
- Nach der Prüfung gelöscht, egal ob die Prüfung gut oder schlecht ausging.

### 4. Zertifikatsprüfung

Die Signatur allein reicht nicht, sonst kann jedes echte Cisco-Gerät behaupten, ein anderes zu sein.

- Die Seriennummer im Zertifikat (Subject `serialNumber: PID:… SN:…`) muss zur UDI aus dem Request passen. Das ist der wichtigste Punkt gegen Bedrohung 1.
- Die Kette muss zur Cisco-SUDI-CA führen.
- Die Gültigkeit muss stimmen.
- Signatur: RSA PKCS#1 v1.5 mit SHA-256 (`encryption-method` RSA, `hash-method` SHA256). Andere Methoden werden abgelehnt.

Für den ersten Schritt reicht Signatur plus Serial-Abgleich. Die Kettenprüfung kommt danach.

### 5. Wie lange glaubt man der Auth?

- **Idle-Timeout**: Der Switch pollt regelmäßig. Bleibt das Polling mehrere Intervalle aus, verfällt die Session. Das fängt Ausschalten und Abziehen ab.
- **Absolute Lebensdauer**: Zum Beispiel 15–30 Minuten, unabhängig von der Aktivität. Danach ist eine neue Auth nötig.
- **Step-up bei Sensibilität**: Direkt vor dem Schritt, der usr/pwd ausliefert, kommt eine frische Challenge. Dann muss man keiner Auth von vor Minuten trauen. Das ist die stärkste Maßnahme gegen Bedrohung 4.

### 6. Sofortiges Ende der Session

Der Server kann diese Widersprüche erkennen:

- Ein Request kommt ohne `sid` (Gerät hat neu gestartet): alter Zustand wird verworfen.
- Die Quell-IP ändert sich: weiches Signal wegen NAT/DHCP, Re-Auth erzwingen statt hart ablehnen.
- Der Transport wechselt, z. B. von TLS auf Klartext.
- Die Correlator-Kette passt nicht, das Gerät antwortet also nicht auf das, was wir zuletzt gesendet haben. Das schützt auch gegen Replay und Reihenfolgefehler.
- Das Work ist beendet oder fehlgeschlagen: die Session wird aktiv geschlossen.

### 7. Bindungen: was taugt und was nicht

- Der Quellport gilt nur pro TCP-Verbindung und ist nutzlos.
- Die TCP-Verbindung selbst taugt nicht, weil Proxys sie auftrennen.
- Brauchbar sind UDI, IP (weich), Transport (TLS ja/nein) und `sid` zusammen.
- TLS-Information darf nur aus dem kommen, was der Server selbst sieht (Schema, vertrauenswürdiger Proxy-Header), nie aus dem XML des Geräts.

### 8. Credentials sparsam ausliefern

Aktuell tragen die Templates usr/pwd in jeder Nachricht. Besser:

- usr/pwd nur in `authenticated`-Sessions, nur über echtes TLS und nur in dem Work, das sie braucht.
- Provisioning-spezifische, kurzlebige Credentials, die nach dem Provisioning rotiert oder deaktiviert werden.
- Abgleich mit dem Soll-Zustand gegen Bedrohung 5: Die Seriennummer muss in NetBox bekannt sein (Status „staged"). Nach erfolgreichem Provisioning wird das Gerät als „fertig" markiert, eine erneute Provisionierung braucht Freigabe durch einen Menschen. Auffälligkeiten werden alarmiert.

### 9. Speicherung

- Eine `session`-JSON-Spalte am Device ist als erster Schritt vertretbar (`udi` ist unique, also gibt es pro Device nur eine aktive Session).
- `state` und `expires_at` sollten echte Spalten sein, damit Ablaufprüfung und Abfragen einfach sind.
- Später ist eine eigene Session-Tabelle sauberer (Historie, mehrere Worker).
- Die `sid` darf im Klartext liegen, wer die DB lesen kann, hat ohnehin größere Möglichkeiten.

## Restrisiko

- Zwischen dem Abziehen des Switches und dem Idle-Timeout bleibt ein kleines Zeitfenster. Wir können es nur verkürzen.
- Ein gestohlenes, nicht zurückgesetztes Gerät kann sich als es selbst ausweisen. Die Gegenmaßnahme ist organisatorisch (Soll-Abgleich, Freigabe), nicht kryptografisch.
- Ohne TLS sind alle Zusagen nur Best Effort. Deshalb gilt: ohne TLS keine Credentials.

## Zertifikate auf dem Gerät (Catalyst Center)

Zwei getrennte Mechanismen, nur der erste gehört zum PnP-Ablauf:

1. **CA-Zertifikat als Trustpoint** über das PnP-Workitem `urn:cisco:pnp:certificate-install`. Im Projekt: `CERT_INSTALL` / `CERT_REMOVE`, Label aus `config.CA_TRUSTPOINT_LABEL`. Das Gerät vertraut danach dieser CA (Richtung Gerät → Server).
2. **Geräte-Identitätszertifikat von der Catalyst-Center-CA** für spätere Verbindungen zwischen Gerät und Controller. Das läuft über einen eigenen PKI-Prozess, nicht als PnP-Workitem.

Für die erste Authentifizierung beim PnP-Kontakt gibt es nur das werkseitige SUDI, also die Device-Auth per Challenge. Ein später ausgestelltes Zertifikat existiert zu diesem Zeitpunkt noch nicht.

Hinweis: Dieser Abschnitt stammt aus dem Gedächtnis und ist nicht gegen die Cisco-Doku geprüft. Offen ist, ob ein selbst ausgestelltes Identitätszertifikat später mTLS statt `sid` und usr/pwd erlauben würde.

## Offene Fragen

1. Ist TLS im Zielbetrieb Pflicht, sodass ohne TLS nie Credentials gesendet werden?
2. Wie lange darf ein Provisioning-Lauf maximal dauern und wie oft pollt der Switch? Daraus ergeben sich Idle-Timeout und Absolutlaufzeit.
3. Soll vor dem Credential-Schritt immer neu challenged werden?
4. Wird die Cisco-CA-Kette gleich geprüft oder zuerst nur Signatur und Serial-Abgleich?

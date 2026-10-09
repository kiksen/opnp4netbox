# Cisco PnP – Beispielnachrichten pro Namespace

Abgeleitet aus dem `show pnp schema`-Output (Profil `test`). Alle Beispiele sind
Illustrationen auf Basis der Schema-Struktur (Elemente, Kardinalitäten) – die genauen
Wertebereiche (z. B. erlaubte `type`-/`severity`-Werte) liefert der Output nicht.

Konventionen:
- `correlator` verknüpft Request und Response.
- `udi` ist die Unique Device Identifier des Geräts.
- Der `<auth>`-Block (`Security/UsernameToken`) ist im Schema optional (`[0,1]`) und hier weggelassen.

---

## 1. urn:cisco:pnp:capability

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-1" xmlns="urn:cisco:pnp:capability"/>
</pnp>
```

## 2. urn:cisco:pnp:device-info

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-2" xmlns="urn:cisco:pnp:device-info">
    <deviceInfo type="all"/>
  </request>
</pnp>
```

## 3. urn:cisco:pnp:file-transfer

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-3" xmlns="urn:cisco:pnp:file-transfer">
    <fileTransfer>
      <copy>
        <source>
          <uri>http://10.0.0.10/files/banner.txt</uri>
          <filesize>1024</filesize>
          <checksum>d41d8cd98f00b204e9800998ecf8427e</checksum>
        </source>
        <destination>
          <location>flash:</location>
          <uri>flash:banner.txt</uri>
        </destination>
      </copy>
    </fileTransfer>
  </request>
</pnp>
```

## 4. urn:cisco:pnp:reload

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-4" xmlns="urn:cisco:pnp:reload">
    <reload>
      <reason>Config change</reason>
      <delayIn>1</delayIn>
      <user>pnp-server</user>
      <saveConfig>true</saveConfig>
      <pnpReset>false</pnpReset>
      <eraseConfig>false</eraseConfig>
    </reload>
  </request>
</pnp>
```

## 5. urn:cisco:pnp:backoff

Request (Server → Gerät):

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-5" xmlns="urn:cisco:pnp:backoff">
    <backoff>
      <reason>Server busy</reason>
      <terminate>false</terminate>
      <defaultMinutes>10</defaultMinutes>
      <callbackAfter>
        <hours>0</hours>
        <minutes>15</minutes>
        <seconds>0</seconds>
      </callbackAfter>
    </backoff>
  </request>
</pnp>
```

Response (Gerät → Server, mit `errorInfo`):

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <response correlator="CiscoPnP-5" success="0" xmlns="urn:cisco:pnp:backoff">
    <errorInfo>
      <errorSeverity>1</errorSeverity>
      <errorCode>2001</errorCode>
      <errorMessage>Backoff not supported</errorMessage>
    </errorInfo>
  </response>
</pnp>
```

## 6. urn:cisco:pnp:config-upgrade

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-6" xmlns="urn:cisco:pnp:config-upgrade">
    <config>
      <copy>
        <source>
          <uri>http://10.0.0.10/configs/sw01.cfg</uri>
          <filesize>4096</filesize>
          <checksum>d41d8cd98f00b204e9800998ecf8427e</checksum>
        </source>
        <applyTo>startup</applyTo>
        <abortOnSyntaxFault>true</abortOnSyntaxFault>
      </copy>
    </config>
    <reload>
      <reason>Apply startup config</reason>
      <delayIn>0</delayIn>
      <user>pnp-server</user>
      <saveConfig>false</saveConfig>
    </reload>
  </request>
</pnp>
```

Variante mit Inline-Config und ohne Reload:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-6b" xmlns="urn:cisco:pnp:config-upgrade">
    <config>
      <copy>
        <source>
          <inline>hostname sw01&#10;ip domain name example.local</inline>
        </source>
        <applyTo>running</applyTo>
      </copy>
    </config>
    <noReload/>
  </request>
</pnp>
```

## 7. urn:cisco:pnp:image-install

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-7" xmlns="urn:cisco:pnp:image-install">
    <image>
      <copy>
        <source>
          <uri>http://10.0.0.10/images/cat9k_iosxe.17.09.04a.SPA.bin</uri>
          <filesize>1234567890</filesize>
          <checksum>d41d8cd98f00b204e9800998ecf8427e</checksum>
        </source>
        <destination>
          <location>flash:</location>
        </destination>
      </copy>
    </image>
    <reload>
      <reason>Image upgrade</reason>
      <delayIn>0</delayIn>
      <user>pnp-server</user>
      <saveConfig>true</saveConfig>
    </reload>
    <commit/>
    <removeInactive/>
  </request>
</pnp>
```

## 8. urn:cisco:pnp:smu

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-8" xmlns="urn:cisco:pnp:smu">
    <smu>
      <smuManagement>
        <smuBundle>
          <name>cat9k_iosxe.17.09.04a.CSCxx12345.SPA.smu.bin</name>
          <filesize>2048000</filesize>
          <checksum>d41d8cd98f00b204e9800998ecf8427e</checksum>
          <add>
            <location>flash:</location>
            <uri>http://10.0.0.10/smu/cat9k_iosxe.17.09.04a.CSCxx12345.SPA.smu.bin</uri>
          </add>
          <activate/>
        </smuBundle>
      </smuManagement>
      <commit/>
      <reload>
        <reason>SMU activation</reason>
        <delayIn>0</delayIn>
        <user>pnp-server</user>
        <saveConfig>true</saveConfig>
      </reload>
    </smu>
  </request>
</pnp>
```

Rollback-Variante:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-8b" xmlns="urn:cisco:pnp:smu">
    <smu>
      <rollback>
        <lastCommitted/>
      </rollback>
      <noReload/>
    </smu>
  </request>
</pnp>
```

## 9. urn:cisco:pnp:script

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-9" xmlns="urn:cisco:pnp:script">
    <script>
      <copy>
        <source>
          <uri>http://10.0.0.10/scripts/provision.tcl</uri>
          <filesize>512</filesize>
          <checksum>d41d8cd98f00b204e9800998ecf8427e</checksum>
        </source>
      </copy>
      <arguments>--site berlin --role access</arguments>
    </script>
  </request>
</pnp>
```

## 10. urn:cisco:pnp:syslog

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-10" xmlns="urn:cisco:pnp:syslog">
    <notification>
      <type>syslog</type>
      <severity>6</severity>
      <recipient>10.0.0.10</recipient>
      <enable>true</enable>
    </notification>
  </request>
</pnp>
```

## 11. urn:cisco:pnp:snmp

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-11" xmlns="urn:cisco:pnp:snmp">
    <snmp>
      <rawFormat>snmp-server community public RO</rawFormat>
    </snmp>
  </request>
</pnp>
```

## 12. urn:cisco:pnp:licensing

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-12" xmlns="urn:cisco:pnp:licensing">
    <licensing>
      <EULA>true</EULA>
      <copy>
        <source>
          <location>flash:</location>
          <uri>http://10.0.0.10/licenses/license.lic</uri>
        </source>
      </copy>
      <level>network-advantage</level>
      <apply>
        <feature>ipservices</feature>
      </apply>
    </licensing>
    <reload>
      <reason>License activation</reason>
      <delayIn>0</delayIn>
      <user>pnp-server</user>
      <saveConfig>true</saveConfig>
    </reload>
  </request>
</pnp>
```

## 13. urn:cisco:pnp:snooping

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-13" xmlns="urn:cisco:pnp:snooping">
    <snooping>
      <enableSnooping>
        <op43Str>5A1N;B2;K4;I10.0.0.10;J80</op43Str>
        <trustedInterfaces>
          <interfaces>GigabitEthernet1/0/1</interfaces>
          <interfaces>GigabitEthernet1/0/2</interfaces>
        </trustedInterfaces>
        <vlanId>1</vlanId>
        <mustOverwrite>false</mustOverwrite>
      </enableSnooping>
    </snooping>
  </request>
</pnp>
```

Disable-Variante:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-13b" xmlns="urn:cisco:pnp:snooping">
    <snooping>
      <disableSnooping>
        <unTrustedInterfaces>
          <interfaces>GigabitEthernet1/0/3</interfaces>
        </unTrustedInterfaces>
        <vlanId>1</vlanId>
      </disableSnooping>
    </snooping>
  </request>
</pnp>
```

## 14. urn:cisco:pnp:topology

Request:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-14" xmlns="urn:cisco:pnp:topology"/>
</pnp>
```

Response:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <response correlator="CiscoPnP-14" success="1" xmlns="urn:cisco:pnp:topology">
    <topology>
      <element>
        <local>
          <interface>GigabitEthernet1/0/24</interface>
          <shortInterface>Gi1/0/24</shortInterface>
          <macAddress>aa:bb:cc:00:00:01</macAddress>
        </local>
        <remote>
          <interface>GigabitEthernet1/0/1</interface>
          <shortInterface>Gi1/0/1</shortInterface>
          <macAddress>aa:bb:cc:00:00:02</macAddress>
          <deviceName>core01</deviceName>
          <platform>cisco C9500-24Q</platform>
          <version>17.9.4a</version>
          <udi>PID:C9500-24Q,VID:V01,SN:REMOVED_SECRET_31</udi>
        </remote>
      </element>
    </topology>
  </response>
</pnp>
```

## 15. urn:cisco:pnp:cli-exec  (Exec-Schema)

Schema-Auszug:

```
<request> [0,1]
  <execCLI> [0,1]
    <cmd> 1
    <dialogue> 0+
      <expect> 1
      <reply> 1
  <execTest> [0,1]
    <exec-data> 1
      <cli-exec-data> [0,1]
        <cmd> 1
      <cli-exec-data-block> [0,1]
      <xml-exec-data> [0,1]
        <Device-Configuration> [0,1]
          <>  any subtree allowed
```

Einfacher Befehl:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-15" xmlns="urn:cisco:pnp:cli-exec">
    <execCLI>
      <cmd>show version</cmd>
    </execCLI>
  </request>
</pnp>
```

Befehl mit interaktivem Dialog (`dialogue` ist 0..n mal erlaubt):

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-15b" xmlns="urn:cisco:pnp:cli-exec">
    <execCLI>
      <cmd>delete flash:old.bin</cmd>
      <dialogue>
        <expect>Delete filename</expect>
        <reply>&#10;</reply>
      </dialogue>
      <dialogue>
        <expect>[confirm]</expect>
        <reply>y</reply>
      </dialogue>
    </execCLI>
  </request>
</pnp>
```

`execTest` mit CLI-Daten:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-15c" xmlns="urn:cisco:pnp:cli-exec">
    <execTest>
      <exec-data>
        <cli-exec-data>
          <cmd>show ip interface brief</cmd>
        </cli-exec-data>
      </exec-data>
    </execTest>
  </request>
</pnp>
```

`execTest` mit XML-Daten (`any subtree`):

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-15d" xmlns="urn:cisco:pnp:cli-exec">
    <execTest>
      <exec-data>
        <xml-exec-data>
          <Device-Configuration>
            <show>
              <version/>
            </show>
          </Device-Configuration>
        </xml-exec-data>
      </exec-data>
    </execTest>
  </request>
</pnp>
```

## 16. urn:cisco:pnp:cli-config

`configTest` (prüft nur, wendet nicht an):

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-16" xmlns="urn:cisco:pnp:cli-config">
    <configTest>
      <config-data>
        <cli-config-data>
          <cmd>hostname sw01</cmd>
          <cmd>ip domain name example.local</cmd>
        </cli-config-data>
      </config-data>
    </configTest>
  </request>
</pnp>
```

`configApply` mit anschließendem `configPersist`:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-16b" xmlns="urn:cisco:pnp:cli-config">
    <configApply>
      <config-data>
        <cli-config-data>
          <cmd>interface Vlan1</cmd>
          <cmd>ip address dhcp</cmd>
          <cmd>no shutdown</cmd>
        </cli-config-data>
      </config-data>
    </configApply>
    <configPersist/>
  </request>
</pnp>
```

`configApply` mit XML-Daten:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-16c" xmlns="urn:cisco:pnp:cli-config">
    <configApply>
      <config-data>
        <xml-config-data>
          <Device-Configuration>
            <hostname>sw01</hostname>
          </Device-Configuration>
        </xml-config-data>
      </config-data>
    </configApply>
  </request>
</pnp>
```

## 17. urn:cisco:pnp:napp

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-17" xmlns="urn:cisco:pnp:napp">
    <napp>
      <napp-device-info>
        <udi>PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26</udi>
      </napp-device-info>
      <query>
        <configlet>day0</configlet>
      </query>
    </napp>
  </request>
</pnp>
```

## 18. urn:cisco:pnp:napp-server

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-18" xmlns="urn:cisco:pnp:napp-server">
    <napp-server>
      <enable-napp/>
    </napp-server>
  </request>
</pnp>
```

## 19. urn:cisco:pnp:tag

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-19" xmlns="urn:cisco:pnp:tag">
    <tag>
      <set>site</set>
      <tagValue>berlin</tagValue>
    </tag>
  </request>
</pnp>
```

## 20. urn:cisco:pnp:redirection

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-20" xmlns="urn:cisco:pnp:redirection">
    <redirection>
      <callback>true</callback>
      <organization-name>Example GmbH</organization-name>
      <primary-server>
        <protocol>https</protocol>
        <server-address>
          <host>pnp.example.local</host>
          <port>443</port>
        </server-address>
        <encryption>
          <remotecert>true</remotecert>
        </encryption>
        <authentication>
          <username>pnp</username>
          <password-type>0</password-type>
          <password>changeme</password>
        </authentication>
        <source-interface>Vlan1</source-interface>
        <reconnect-timer>
          <pause-in-seconds>30</pause-in-seconds>
          <exponential-reconnect-factor>2</exponential-reconnect-factor>
          <random>true</random>
        </reconnect-timer>
      </primary-server>
      <backup-server>
        <protocol>https</protocol>
        <server-address>
          <ipv4>10.0.0.20</ipv4>
          <port>443</port>
        </server-address>
        <reconnect-timer>
          <pause-in-seconds>60</pause-in-seconds>
        </reconnect-timer>
      </backup-server>
    </redirection>
  </request>
</pnp>
```

## 21. urn:cisco:pnp:work-info

Info-Nachricht mit `workInfo` (Session beenden):

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <info correlator="CiscoPnP-21" xmlns="urn:cisco:pnp:work-info">
    <workInfo>
      <bye/>
      <sid>session-0001</sid>
    </workInfo>
  </info>
</pnp>
```

Info-Nachricht mit `deviceId` (Hello des Geräts):

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <info correlator="CiscoPnP-21b" xmlns="urn:cisco:pnp:work-info">
    <deviceId>
      <udi>PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26</udi>
      <SUDI>true</SUDI>
      <macAddress>aa:bb:cc:00:00:01</macAddress>
      <hostname>Switch</hostname>
      <authRequired>false</authRequired>
      <viaProxy>false</viaProxy>
      <securityAdvise>none</securityAdvise>
    </deviceId>
  </info>
</pnp>
```

## 22. urn:cisco:pnp:certificate-install

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-22" xmlns="urn:cisco:pnp:certificate-install">
    <certificateInstall>
      <cert>
        <set>
          <ntp>
            <ip-address>10.0.0.1</ip-address>
          </ntp>
        </set>
        <install>
          <trustpool>
            <copy>
              <source>
                <uri>http://10.0.0.10/certs/ca-bundle.p7b</uri>
                <filesize>8192</filesize>
                <checksum>d41d8cd98f00b204e9800998ecf8427e</checksum>
              </source>
            </copy>
          </trustpool>
        </install>
      </cert>
    </certificateInstall>
  </request>
</pnp>
```

Mit `clock` statt `ntp` und anschließendem `reconnect`:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-22b" xmlns="urn:cisco:pnp:certificate-install">
    <certificateInstall>
      <cert>
        <set>
          <clock>
            <year>2026</year>
            <month>10</month>
            <day>9</day>
            <hour>13</hour>
            <min>46</min>
            <sec>0</sec>
          </clock>
        </set>
        <install>
          <trustpoint>
            <label>pnp-ca</label>
            <copy>
              <source>
                <uri>http://10.0.0.10/certs/ca.pem</uri>
              </source>
            </copy>
          </trustpoint>
        </install>
      </cert>
      <reconnect>
        <primary-server>
          <protocol>https</protocol>
          <server-address>
            <host>pnp.example.local</host>
            <port>443</port>
          </server-address>
        </primary-server>
      </reconnect>
    </certificateInstall>
  </request>
</pnp>
```

## 23. urn:cisco:pnp:device-auth

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-23" xmlns="urn:cisco:pnp:device-auth">
    <deviceAuth>
      <challenge-request>8f3a1c9e22b04d7a</challenge-request>
      <encryption-method>rsa</encryption-method>
      <hash-method>sha256</hash-method>
    </deviceAuth>
  </request>
</pnp>
```

## 24. urn:cisco:pnp:eem-proxy

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-24" xmlns="urn:cisco:pnp:eem-proxy">
    <eemProxy>
      <EEM-Data-Format>xml</EEM-Data-Format>
      <EEM-Data-Block>event manager applet PNP_TEST</EEM-Data-Block>
    </eemProxy>
  </request>
</pnp>
```

## 25. urn:cisco:pnp:device-id-cert

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-25" xmlns="urn:cisco:pnp:device-id-cert">
    <deviceIdCert>
      <install>
        <source>
          <uri>http://10.0.0.10/certs/device.p12</uri>
        </source>
        <destination>
          <location>nvram:</location>
        </destination>
        <ntp-server>10.0.0.1</ntp-server>
        <label>pnp-id-cert</label>
        <pwd>changeme</pwd>
        <enrollment-url>http://ca.example.local/certsrv/mscep/mscep.dll</enrollment-url>
        <fqdn>sw01.example.local</fqdn>
        <subject-name>CN=sw01.example.local</subject-name>
        <revocation-check>none</revocation-check>
        <auto-enroll>true</auto-enroll>
      </install>
      <overwrite/>
    </deviceIdCert>
  </request>
</pnp>
```

## 26. urn:cisco:pnp:interface-info

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-26" xmlns="urn:cisco:pnp:interface-info">
    <interfaceInfo/>
  </request>
</pnp>
```

## 27. urn:cisco:pnp:monitor

Event beobachten:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-27" xmlns="urn:cisco:pnp:monitor">
    <monitor>
      <eventWatch>
        <watchId>watch-1</watchId>
        <eventToWatch>interface-down</eventToWatch>
        <eventParamStr>interface</eventParamStr>
        <eventParamValue>GigabitEthernet1/0/1</eventParamValue>
        <actionToTake>notify</actionToTake>
        <actionParamStr>message</actionParamStr>
        <actionParamValue>Uplink down</actionParamValue>
        <actionDelayInSec>5</actionDelayInSec>
        <actionIntervalInSec>60</actionIntervalInSec>
      </eventWatch>
    </monitor>
  </request>
</pnp>
```

Watch entfernen:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-27b" xmlns="urn:cisco:pnp:monitor">
    <monitor>
      <eventUnwatch>
        <unwatchId>watch-1</unwatchId>
        <eventToUnwatch>interface-down</eventToUnwatch>
      </eventUnwatch>
    </monitor>
  </request>
</pnp>
```

Zusammenfassung / Quittieren / Alles löschen:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-27c" xmlns="urn:cisco:pnp:monitor">
    <monitor>
      <showSummary/>
    </monitor>
  </request>
</pnp>
```

## 28. urn:cisco:pnp:device-setup

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-28" xmlns="urn:cisco:pnp:device-setup">
    <deviceSetup>
      <doWriteMemory/>
    </deviceSetup>
  </request>
</pnp>
```

Erase-Variante:

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-28b" xmlns="urn:cisco:pnp:device-setup">
    <deviceSetup>
      <doWriteErase/>
    </deviceSetup>
  </request>
</pnp>
```

## 29. urn:cisco:pnp:token-auth

```xml
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9300-24P,VID:V01,SN:REMOVED_SECRET_26">
  <request correlator="CiscoPnP-29" xmlns="urn:cisco:pnp:token-auth">
    <tokenAuth/>
  </request>
</pnp>
```

# Certificates

This document describes which certificate files opnp4netbox needs, what they are used for and where they are stored. All files are stored in `backend/opnp4nb/static/` by default.

| File                           | Setting             | Purpose                                                             |
| ------------------------------ | ------------------- | ------------------------------------------------------------------- |
| `ca.pem`                       | `CA_PEM_FILE`       | Root CA of the reverse proxy, delivered to the device               |
| `ca.p7b`                       | `CA_TRUSTPOOL_FILE` | Optional trustpool (PKCS#7), delivered to the device                |
| `sudi_certs/cisco_sudi_ca.pem` | `SUDI_CA_DIR`       | Cisco SUDI CAs, imported into the table `trusted_ca` at every start |

## 1. Root CA of the reverse proxy (`ca.pem`)

The PnP connection runs over HTTPS through a reverse proxy (see `caddy-cisco-pnp-setup.md`). So that the device trusts the proxy, it receives the **root CA that issued the proxy certificate**.

- Delivery: `GET /ca/pem` (only used by the device). The file name in the download is `CA_PEM_DOWNLOAD_FILENAME`, because the device expects the Catalyst Center name.
- The file must be a PEM certificate. A chain with several certificates is delivered, but with a warning in the log.
- Installation on the device: The work `CERT_INSTALL` creates a trustpoint with the label `CA_TRUSTPOINT_LABEL` (default `opnp`). `CERT_REMOVE` removes it again.
- When the proxy CA is changed, `ca.pem` has to be replaced.

### Optional: trustpool (`ca.p7b`)

`GET /ca/trustpool` delivers a PKCS#7 bundle (DER or PEM) unchanged. The download name is `CA_TRUSTPOOL_DOWNLOAD_FILENAME`.

## 2. Cisco SUDI CAs (table `trusted_ca`)

For `DEVICE_AUTH` the server sends a challenge. The device signs it with the key of its SUDI certificate (Secure Unique Device Identifier) and sends the certificate and the signature back. The server checks:

1. The device certificate is valid and signed by a trusted CA from the table `trusted_ca`.
2. The serial number in the certificate (`SN:`) matches the UDI of the device.
3. The signature over the challenge is correct (RSA, SHA256).

On an error the flow is aborted (step FAILED, the rest CANCELLED).

The validity period check of the **device SUDI certificate** is controlled by
`SUDI_CERT_VALIDITY_CHECK`. It is disabled by default, to be able to handle
Cisco device certificates that are known to be expired. With
`true`, `not_valid_before` and `not_valid_after` are checked. The check of the
trusted CA, the UDI serial number and the challenge signature stays active
with both settings. This setting does not change the
validity check when trusted CA certificates are imported.

`cisco_sudi_ca.pem` is a PEM bundle, i.e. several `-----BEGIN CERTIFICATE-----` blocks one after the other. It contains:

| Certificate                          | Issuer             | Valid until |
| ------------------------------------ | ------------------ | ----------- |
| `CN=Cisco Root CA 2099, O=Cisco`     | self-signed        | 2099-08-09  |
| `CN=High Assurance SUDI CA, O=Cisco` | Cisco Root CA 2099 | 2099-08-09  |

The certificates are obtained from Cisco (PKI downloads). If the table is empty, every check fails.

### Managing the trusted CAs

Everything in the table is used for the check; deleting an entry removes the trust.

- **Import:** At every start every `*.pem` in `SUDI_CA_DIR` (default `sudi_certs/`) is imported. Known certificates are skipped by fingerprint, every certificate is reported on the console (imported, already present, skipped).
- **API** (role Admin): `GET /api/v1/trusted-cas`, `POST /api/v1/trusted-cas` (body `{"pem": "...", "name": "..."}`, one certificate or a bundle; `name` only applies to a single certificate), `DELETE /api/v1/trusted-cas/{id}`. Only CA certificates (BasicConstraints) that are not expired are accepted.

### Certificates on the device

`show platform sudi certificate` shows the SUDI certificate chain of the device, i.e. the device certificate and the related root certificates.

`show crypto pki trustpoints` shows the trustpoints in which the Cisco CAs are stored on the device:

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

| Trustpoint           | Certificate            | Corresponds in `cisco_sudi_ca.pem` to |
| -------------------- | ---------------------- | ------------------------------------- |
| `CISCO_IDEVID_SUDI`  | High Assurance SUDI CA | Intermediate CA                       |
| `CISCO_IDEVID_SUDI0` | Cisco Root CA 2099     | Root                                  |

These are the same CAs as in `cisco_sudi_ca.pem`.

## Notes

- The device certificate in the example (`example_data/response-devi-auth-C9200CX.xml`) is signed by the High Assurance SUDI CA and can therefore be verified with `cisco_sudi_ca.pem`.
- Whether the challenge is signed as a UTF-8 string with PKCS1v15 still has to be confirmed with a real device.
- `crypto pki trustpool import url` only accepts a PKCS#7 bundle that is signed by Cisco. PEM files can not be imported from a URL, but still by copy and paste in the terminal ([CSCvf16269](https://www.findbugzero.com/operational-defect-database/vendors/cisco/defects/CSCvf16269)). A bundle that you build yourself is therefore probably rejected from a URL, see `cisco-p7b-bundle.md`.

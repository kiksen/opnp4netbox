import base64
import binascii
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID

from .udi_parser import parse_udi_or_none

# Methods announced in the device-auth request (templates/device_auth.xml) and
# accepted again when the device answers.
DEVICE_AUTH_ENCRYPTION = "RSA"
DEVICE_AUTH_HASH = "SHA256"

_HASHES: dict[str, hashes.HashAlgorithm] = {
    "SHA256": hashes.SHA256(),
    "SHA384": hashes.SHA384(),
    "SHA512": hashes.SHA512(),
}

RE_SUDI_SERIAL = re.compile(r"SN:(?P<serial>[^\s,]+)")


def _load_ca_bundle(ca_pem: bytes) -> list[x509.Certificate]:
    try:
        return x509.load_pem_x509_certificates(ca_pem)
    except ValueError:
        return []


def _is_issued_by_any(
    cert: x509.Certificate, anchors: list[x509.Certificate]
) -> bool:
    for anchor in anchors:
        try:
            cert.verify_directly_issued_by(anchor)
            return True
        except (ValueError, TypeError, InvalidSignature):
            continue
    return False


def _sudi_serial(cert: x509.Certificate) -> str | None:
    """The serial number attribute of a SUDI looks like 'PID:C9200CX-8P-2X2G SN:REMOVED_SECRET_20'."""
    attrs = cert.subject.get_attributes_for_oid(NameOID.SERIAL_NUMBER)
    if not attrs:
        return None
    value = attrs[0].value
    text = value if isinstance(value, str) else value.decode()
    match = RE_SUDI_SERIAL.search(text)
    return match.group("serial") if match else None


def _challenge_candidates(challenge: str) -> list[bytes]:
    """The signed bytes are not documented: the challenge string itself, or its hex decoded form."""
    candidates = [challenge.encode()]
    try:
        candidates.append(bytes.fromhex(challenge))
    except ValueError:
        pass
    return candidates


def verify_device_auth(
    challenge: str,
    sudi_cert_b64: str,
    challenge_response_b64: str,
    encryption_method: str,
    hashing_method: str,
    udi: str,
    ca_pem: bytes,
    check_certificate_validity: bool = True,
) -> str | None:
    """
    Verifies the answer of a device to a device-auth challenge.

    Returns None if everything is fine, otherwise a short reason why the check failed.

    Checks: method, SUDI certificate (optionally validity, issued by a CA of the bundle, serial
    number == serial number of the udi) and the signature of the challenge.
    """
    if not challenge:
        return "no challenge stored for this step"
    if encryption_method.upper() != DEVICE_AUTH_ENCRYPTION:
        return f"unsupported encryption method '{encryption_method}'"
    hash_algorithm = _HASHES.get(hashing_method.upper())
    if hash_algorithm is None or hashing_method.upper() != DEVICE_AUTH_HASH:
        return f"unsupported hashing method '{hashing_method}'"
    if not sudi_cert_b64 or not challenge_response_b64:
        return "sudi-cert or challenge-response missing"

    try:
        cert_pem = base64.b64decode("".join(sudi_cert_b64.split()), validate=True)
        signature = base64.b64decode(
            "".join(challenge_response_b64.split()), validate=True
        )
        cert = x509.load_pem_x509_certificate(cert_pem)
    except (binascii.Error, ValueError):
        return "sudi-cert or challenge-response could not be decoded"

    if check_certificate_validity:
        now = datetime.now(timezone.utc)
        if not (cert.not_valid_before_utc <= now <= cert.not_valid_after_utc):
            return "sudi certificate is not valid (expired or not yet valid)"

    anchors = _load_ca_bundle(ca_pem)
    if not anchors:
        return "no trusted SUDI CA certificates available"
    if not _is_issued_by_any(cert, anchors):
        return "sudi certificate was not issued by a trusted SUDI CA"

    cert_serial = _sudi_serial(cert)
    udi_serial = parse_udi_or_none(udi, "serial_number")
    if not cert_serial or cert_serial != udi_serial:
        return f"serial number of sudi certificate ({cert_serial}) does not match udi ({udi_serial})"

    public_key = cert.public_key()
    if not isinstance(public_key, rsa.RSAPublicKey):
        return "sudi certificate does not contain an RSA key"

    for data in _challenge_candidates(challenge):
        try:
            public_key.verify(signature, data, padding.PKCS1v15(), hash_algorithm)
            return None
        except InvalidSignature:
            continue
    return "signature of the challenge is invalid"


@dataclass(frozen=True)
class CaInfo:
    pem: str
    fingerprint_sha256: str
    subject: str
    issuer: str
    not_after: datetime
    is_ca: bool
    cn: str


def parse_ca_bundle(pem: bytes) -> list[CaInfo]:
    """All certificates of a PEM bundle; empty if there is none or it is not parseable."""
    result = []
    for cert in _load_ca_bundle(pem):
        try:
            ca = cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
        except x509.ExtensionNotFound:
            ca = False
        cns = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
        subject = cert.subject.rfc4514_string()
        result.append(
            CaInfo(
                pem=cert.public_bytes(serialization.Encoding.PEM).decode(),
                fingerprint_sha256=cert.fingerprint(hashes.SHA256()).hex(),
                subject=subject,
                issuer=cert.issuer.rfc4514_string(),
                not_after=cert.not_valid_after_utc,
                is_ca=ca,
                cn=str(cns[0].value) if cns else subject,
            )
        )
    return result

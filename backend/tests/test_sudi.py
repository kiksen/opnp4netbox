import base64
from datetime import datetime, timedelta, timezone

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID

from opnp4nb.helper.sudi import verify_device_auth

UDI = "PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20"
SERIAL = UDI.split("SN:")[1]
CHALLENGE = "ab" * 32


def _name(cn: str, serial: str | None = None) -> x509.Name:
    attrs = [x509.NameAttribute(NameOID.COMMON_NAME, cn)]
    if serial:
        attrs.append(x509.NameAttribute(NameOID.SERIAL_NUMBER, serial))
    return x509.Name(attrs)


def _cert(subject, issuer, key, signer, days=365):
    now = datetime.now(timezone.utc)
    return (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=10))
        .not_valid_after(now + timedelta(days=days))
        .sign(signer, hashes.SHA256())
    )


def _pem(cert) -> bytes:
    return cert.public_bytes(serialization.Encoding.PEM)


@pytest.fixture(scope="module")
def pki():
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca = _cert(_name("Test SUDI CA"), _name("Test SUDI CA"), ca_key, ca_key)
    dev_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    dev = _cert(
        _name("C9200CX", "PID:C9200CX-8P-2X2G SN:REMOVED_SECRET_20"),
        ca.subject,
        dev_key,
        ca_key,
    )
    return {"ca_key": ca_key, "ca": ca, "dev_key": dev_key, "dev": dev}


def _answer(pki, challenge=CHALLENGE, data=None):
    sig = pki["dev_key"].sign(
        data if data is not None else challenge.encode(),
        padding.PKCS1v15(),
        hashes.SHA256(),
    )
    return base64.b64encode(_pem(pki["dev"])).decode(), base64.b64encode(sig).decode()


def _verify(pki, cert_b64, resp_b64, **kw):
    args = dict(
        challenge=CHALLENGE,
        sudi_cert_b64=cert_b64,
        challenge_response_b64=resp_b64,
        encryption_method="RSA",
        hashing_method="SHA256",
        serial=SERIAL,
        ca_pem=_pem(pki["ca"]),
    )
    args.update(kw)
    return verify_device_auth(**args)


def test_valid(pki):
    assert _verify(pki, *_answer(pki)) is None


def test_valid_hex_decoded_challenge(pki):
    assert _verify(pki, *_answer(pki, data=bytes.fromhex(CHALLENGE))) is None


def test_wrong_challenge(pki):
    assert "signature" in _verify(pki, *_answer(pki, challenge="cd" * 32))


def test_untrusted_ca(pki):
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    other_ca = _cert(_name("Other CA"), _name("Other CA"), other, other)
    assert "trusted" in _verify(pki, *_answer(pki), ca_pem=_pem(other_ca))


def test_no_ca_bundle(pki):
    assert "no trusted" in _verify(pki, *_answer(pki), ca_pem=b"")


def test_serial_mismatch(pki):
    r = _verify(pki, *_answer(pki), serial="REMOVED_SECRET_42")
    assert "serial" in r


def test_expired(pki):
    dev = _cert(
        _name("C9200CX", "PID:C9200CX-8P-2X2G SN:REMOVED_SECRET_20"),
        pki["ca"].subject,
        pki["dev_key"],
        pki["ca_key"],
        days=-5,
    )
    sig = pki["dev_key"].sign(CHALLENGE.encode(), padding.PKCS1v15(), hashes.SHA256())
    r = _verify(
        pki,
        base64.b64encode(_pem(dev)).decode(),
        base64.b64encode(sig).decode(),
        check_certificate_validity=True,
    )
    assert "valid" in r


def test_expired_certificate_allowed_when_time_check_disabled(pki):
    dev = _cert(
        _name("C9200CX", "PID:C9200CX-8P-2X2G SN:REMOVED_SECRET_20"),
        pki["ca"].subject,
        pki["dev_key"],
        pki["ca_key"],
        days=-5,
    )
    sig = pki["dev_key"].sign(CHALLENGE.encode(), padding.PKCS1v15(), hashes.SHA256())
    result = _verify(
        pki,
        base64.b64encode(_pem(dev)).decode(),
        base64.b64encode(sig).decode(),
        check_certificate_validity=False,
    )
    assert result is None


def test_expired_certificate_still_checks_signature_when_time_check_disabled(pki):
    dev = _cert(
        _name("C9200CX", "PID:C9200CX-8P-2X2G SN:REMOVED_SECRET_20"),
        pki["ca"].subject,
        pki["dev_key"],
        pki["ca_key"],
        days=-5,
    )
    wrong_sig = base64.b64encode(b"not a valid signature").decode()
    result = _verify(
        pki,
        base64.b64encode(_pem(dev)).decode(),
        wrong_sig,
        check_certificate_validity=False,
    )
    assert "signature" in result


@pytest.mark.parametrize(
    "kw", [{"encryption_method": "EC"}, {"hashing_method": "MD5"}, {"challenge": ""}]
)
def test_rejected_inputs(pki, kw):
    assert _verify(pki, *_answer(pki), **kw) is not None


def test_garbage_base64(pki):
    assert "decoded" in _verify(pki, "!!!", "!!!")


class _Flow:
    def __init__(self):
        self.failed = False
        self.running = object()

    def fail_current(self):
        self.failed = True


@pytest.mark.parametrize("valid", [True, False])
@pytest.mark.asyncio(loop_scope="session")
async def test_handle_device_auth(monkeypatch, pki, valid):
    from types import SimpleNamespace

    from opnp4nb.pnp import work_response_handler as H

    logged: list[str] = []

    async def fake_log(db, device_id, message, **kwargs):
        logged.append(message)

    monkeypatch.setattr(H.devlog, "add_log_device_id", fake_log)

    async def fake_bundle(db):
        return _pem(pki["ca"])

    monkeypatch.setattr(H.TC, "get_ca_bundle", fake_bundle)
    cert_b64, resp_b64 = _answer(pki, challenge=CHALLENGE if valid else "ff" * 32)
    flow = _Flow()
    ctx = SimpleNamespace(
        db=None,
        device=SimpleNamespace(
            id=1,
            serial_number=SERIAL,
            work_parameters={"challenge": CHALLENGE},
            flow_run=flow,
        ),
        data=SimpleNamespace(
            success=True,
            response_result="",
            sudi_cert=cert_b64,
            challenge_response=resp_b64,
            encryption_method="RSA",
            hashing_method="SHA256",
        ),
    )

    await H.handle_device_auth(ctx)

    assert len(logged) == 1
    assert flow.failed is (not valid)

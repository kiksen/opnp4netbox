from pathlib import Path

import anyio
from fastapi import APIRouter, Response

from ..config import config
from ..helper.logging_config import logger

ca = APIRouter(prefix="/ca")

PEM_MARKER = b"-----BEGIN CERTIFICATE-----"
PKCS7_PEM_MARKER = b"-----BEGIN PKCS7-----"
# DER encoded PKCS#7 starts with an ASN.1 SEQUENCE tag
DER_SEQUENCE_TAG = 0x30


async def _read_file(path: Path, route: str) -> bytes | None:
    # read on every request, so a replaced file is used without restart
    try:
        return await anyio.Path(path).read_bytes()
    except OSError as e:
        logger.warning(f"{route}: could not read {path}: {e}")
        return None


def _not_found(text: str) -> Response:
    return Response(text, status_code=404, media_type="text/plain")


def _download_response(content: bytes, filename: str) -> Response:
    return Response(
        content,
        media_type="application/octet-stream",
        headers={
            "Access-Control-Allow-Methods": "HEAD,GET,PUT,POST,DELETE,PATCH",
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Filename": filename,
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "Deny",
            "X-Xss-Protection": "1; mode=block",
        },
    )


@ca.get(
    "/pem",
    summary="Download the root-ca certificate. Only used by a device!",
    description="Only used by device! Delivers the PEM file configured in CA_PEM_FILE.",
)
async def get_ca_pem():
    pem = await _read_file(config.CA_PEM_FILE, "/ca/pem")
    if pem is None:
        return _not_found("CA certificate not found")

    if PEM_MARKER not in pem:
        logger.warning(f"/ca/pem: {config.CA_PEM_FILE} is not a PEM certificate")
        return _not_found("CA certificate not found")
    if pem.count(PEM_MARKER) > 1:
        logger.warning(
            f"/ca/pem: {config.CA_PEM_FILE} contains more than one certificate (chain)"
        )

    return _download_response(pem, config.CA_PEM_DOWNLOAD_FILENAME)


@ca.get(
    "/trustpool",
    summary="Download the ca trustpool (PKCS#7 bundle). Only used by a device!",
    description="Only used by device! Delivers the p7b file configured in CA_TRUSTPOOL_FILE.",
)
async def get_ca_trustpool():
    p7b = await _read_file(config.CA_TRUSTPOOL_FILE, "/ca/trustpool")
    if p7b is None:
        return _not_found("CA trustpool not found")

    # accept DER and PEM armored PKCS#7, delivered unchanged
    if not p7b or (p7b[0] != DER_SEQUENCE_TAG and PKCS7_PEM_MARKER not in p7b):
        logger.warning(
            f"/ca/trustpool: {config.CA_TRUSTPOOL_FILE} is not a PKCS#7 file"
        )
        return _not_found("CA trustpool not found")

    return _download_response(p7b, config.CA_TRUSTPOOL_DOWNLOAD_FILENAME)

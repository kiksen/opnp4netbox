import anyio
from fastapi import APIRouter, Response

from ..config import config
from ..helper.logging_config import logger

ca = APIRouter(prefix="/ca")

PEM_MARKER = b"-----BEGIN CERTIFICATE-----"


@ca.get(
    "/pem",
    summary="Download the root-ca certificate. Only used by a device!",
    description="Only used by device! Delivers the PEM file configured in CA_PEM_FILE.",
)
async def get_ca_pem():
    # read on every request, so a replaced certificate is used without restart
    try:
        pem = await anyio.Path(config.CA_PEM_FILE).read_bytes()
    except OSError as e:
        logger.warning(f"/ca/pem: could not read {config.CA_PEM_FILE}: {e}")
        return Response(
            "CA certificate not found", status_code=404, media_type="text/plain"
        )

    if PEM_MARKER not in pem:
        logger.warning(f"/ca/pem: {config.CA_PEM_FILE} is not a PEM certificate")
        return Response(
            "CA certificate not found", status_code=404, media_type="text/plain"
        )
    if pem.count(PEM_MARKER) > 1:
        logger.warning(
            f"/ca/pem: {config.CA_PEM_FILE} contains more than one certificate (chain)"
        )

    filename = config.CA_PEM_DOWNLOAD_FILENAME
    return Response(
        pem,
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

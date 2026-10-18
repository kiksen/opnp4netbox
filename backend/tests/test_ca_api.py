from pathlib import Path

import pytest
from httpx import AsyncClient

from opnp4nb.config import config

pytestmark = pytest.mark.asyncio(loop_scope="session")

PEM = b"-----BEGIN CERTIFICATE-----\nMIIBdummy\n-----END CERTIFICATE-----\n"


async def test_ca_pem_download(
    create_client: AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pem_file = tmp_path / "ca.pem"
    pem_file.write_bytes(PEM)
    monkeypatch.setattr(config, "CA_PEM_FILE", pem_file)

    response = await create_client.get("/ca/pem")

    assert response.status_code == 200
    assert response.content == PEM
    assert response.headers["content-type"] == "application/octet-stream"
    filename = config.CA_PEM_DOWNLOAD_FILENAME
    assert (
        response.headers["content-disposition"] == f'attachment; filename="{filename}"'
    )
    assert response.headers["filename"] == filename
    assert response.headers["content-length"] == str(len(PEM))


async def test_ca_pem_missing(
    create_client: AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "CA_PEM_FILE", tmp_path / "missing.pem")

    response = await create_client.get("/ca/pem")

    assert response.status_code == 404

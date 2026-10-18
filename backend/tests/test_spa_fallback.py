from pathlib import Path

import pytest
from httpx import AsyncClient

from opnp4nb.config import config

pytestmark = pytest.mark.asyncio(loop_scope="session")


@pytest.mark.parametrize("path", ["/ca/pnp", "/pnp/unknown", "/api/v1/unknown", "/ca"])
async def test_unknown_backend_path_is_404(
    create_client: AsyncClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    path: str,
) -> None:
    (tmp_path / "index.html").write_text("<html></html>")
    monkeypatch.setattr(config, "SPA_PATH", tmp_path)

    response = await create_client.get(path)

    assert response.status_code == 404
    assert "text/html" not in response.headers["content-type"]


async def test_client_route_serves_index(
    create_client: AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "index.html").write_text("<html></html>")
    monkeypatch.setattr(config, "SPA_PATH", tmp_path)

    response = await create_client.get("/configs")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


async def test_missing_index_is_404(
    create_client: AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "SPA_PATH", tmp_path)

    assert (await create_client.get("/configs")).status_code == 404
    assert (await create_client.get("/")).status_code == 404

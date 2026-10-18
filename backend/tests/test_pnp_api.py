import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def test_pnp_hello(create_client: AsyncClient) -> None:
    response = await create_client.get("/pnp/HELLO")

    assert response.status_code == 200
    assert response.content == b""

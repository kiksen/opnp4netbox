from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

import pytest
import xmltodict
from httpx import AsyncClient

from opnp4nb import constants as C
from opnp4nb.config import config
from opnp4nb.models.pnp_models import (
    PnpCertificateInstallResponse,
    PnpEnvelope,
    PnpWorkRequest,
)
from opnp4nb.pnp import work_response_handler
from opnp4nb.pnp.render_work_request import (
    get_clock,
    get_reconnect,
    render_jinja_template,
)
from opnp4nb.pnp.work_response_handler import (
    get_work_response_handler,
    handle_cert_install,
)

EXAMPLE_DATA = config.BASE_DIR / "example_data"


@pytest.mark.asyncio(loop_scope="session")
async def test_pnp_hello(create_client: AsyncClient) -> None:
    response = await create_client.get("/pnp/HELLO")

    assert response.status_code == 200
    assert response.content == b""


def test_get_clock_uses_english_month_abbreviation() -> None:
    clock = get_clock(datetime(2026, 10, 18, 7, 5, 9, tzinfo=timezone.utc))

    assert clock == {
        "year": 2026,
        "month": "Oct",
        "day": 18,
        "hour": 7,
        "min": 5,
        "sec": 9,
    }


@pytest.mark.asyncio(loop_scope="session")
async def test_render_cert_install() -> None:
    jinja_data = {
        "udi": "PID:C9200,VID:V01,SN:ABC",
        "correlator": "corr-1",
        "label": "opnp",
        "uri": "ca/pem",
        "clock": get_clock(datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)),
        "reconnect": get_reconnect("http://192.168.178.70:5173"),
    }

    response = await render_jinja_template(C.PnpWork.CERT_INSTALL, jinja_data)
    xml = xmltodict.parse(response.body)

    request = xml["pnp"]["request"]
    assert request["@xmlns"] == C.URN_CERT_INSTALL
    assert request["@correlator"] == "corr-1"
    cert = request["certificateInstall"]["cert"]
    assert cert["set"]["clock"] == {
        "year": "2026",
        "month": "Jan",
        "day": "2",
        "hour": "3",
        "min": "4",
        "sec": "5",
    }
    assert "uninstall" not in cert
    trustpoint = cert["install"]["trustpoint"]
    assert trustpoint["label"] == "opnp"
    assert trustpoint["copy"]["source"]["uri"] == "ca/pem"
    server = request["certificateInstall"]["reconnect"]["primary-server"]
    assert server == {
        "protocol": "https",
        "server-address": {"ipv4": "192.168.178.70", "port": "443"},
    }


@pytest.mark.asyncio(loop_scope="session")
async def test_render_cert_remove() -> None:
    jinja_data = {
        "udi": "PID:C9200,VID:V01,SN:ABC",
        "correlator": "corr-2",
        "label": "opnp",
        "uninstall": True,
        "reconnect": get_reconnect("http://192.168.178.70:5173", https=False),
    }

    response = await render_jinja_template(C.PnpWork.CERT_REMOVE, jinja_data)
    xml = xmltodict.parse(response.body)

    request = xml["pnp"]["request"]
    assert request["@xmlns"] == C.URN_CERT_INSTALL
    certificate_install = request["certificateInstall"]
    # without the trustpoint https fails, so the device goes back to http/80
    assert certificate_install["reconnect"]["primary-server"] == {
        "protocol": "http",
        "server-address": {"ipv4": "192.168.178.70", "port": "80"},
    }
    assert certificate_install["cert"] == {
        "uninstall": {"trustpoint": {"label": "opnp"}}
    }


@pytest.mark.parametrize(
    ("work", "success", "expected"),
    [
        (C.PnpWork.CERT_INSTALL, True, "Device installed CA certificate"),
        (C.PnpWork.CERT_INSTALL, False, "Certificate install failed"),
        (C.PnpWork.CERT_REMOVE, True, "Device removed trustpoint"),
        (C.PnpWork.CERT_REMOVE, False, "Trustpoint removal failed"),
    ],
)
@pytest.mark.asyncio(loop_scope="session")
async def test_handle_cert_install_message_per_work(
    monkeypatch: pytest.MonkeyPatch, work: C.PnpWork, success: bool, expected: str
) -> None:
    logged: list[str] = []

    async def fake_log(db: Any, device_id: int, message: str, **kwargs: Any) -> None:
        logged.append(message)

    monkeypatch.setattr(work_response_handler.devlog, "add_log_device_id", fake_log)
    ctx: Any = SimpleNamespace(
        db=None,
        device=SimpleNamespace(id=1, work=work),
        data=SimpleNamespace(success=success, response_result="error"),
    )

    await handle_cert_install(ctx)

    assert len(logged) == 1
    assert logged[0].startswith(expected)


@pytest.mark.parametrize(
    ("endpoint_url", "addr_type", "host"),
    [
        ("http://192.168.178.70:5173", "ipv4", "192.168.178.70"),
        ("http://pnp.example.com/", "host", "pnp.example.com"),
        ("http://[2001:db8::1]:8080", "ipv6", "2001:db8::1"),
    ],
)
def test_get_reconnect_uses_endpoint_host(
    endpoint_url: str, addr_type: str, host: str
) -> None:
    assert get_reconnect(endpoint_url) == {
        "protocol": "https",
        "addr_type": addr_type,
        "host": host,
        "port": 443,
    }


@pytest.mark.parametrize(
    ("filename", "success", "result"),
    [
        ("response-certificate-install-success.xml", True, "success"),
        (
            "response-certificate-install-error.xml",
            False,
            "Clock not set (PnP Service Error 3309)",
        ),
    ],
)
def test_parse_cert_install_response(filename: str, success: bool, result: str) -> None:
    data = xmltodict.parse((EXAMPLE_DATA / filename).read_text())

    response = PnpEnvelope.model_validate(data).root

    assert isinstance(response, PnpCertificateInstallResponse)
    assert response.success is success
    assert response.response_result == result
    # errors are logged by the own handler, not by handle_response_error
    assert get_work_response_handler(C.URN_CERT_INSTALL, success) is handle_cert_install


def test_get_reconnect_http_for_uninstall() -> None:
    reconnect = get_reconnect("https://pnp.example.com", https=False)

    assert (reconnect["protocol"], reconnect["port"]) == ("http", 80)


@pytest.mark.parametrize(
    "work",
    [
        C.PnpWork.DEVICEINFO,
        C.PnpWork.EXEC,
        C.PnpWork.NETBOX_CONFIG,
        C.PnpWork.TOPOLOGY,
        C.PnpWork.IMAGE,
        C.PnpWork.RELOAD,
        C.PnpWork.WRITE_MEM,
        C.PnpWork.WRITE_ERASE,
        C.PnpWork.FILETRANSFER,
        C.PnpWork.TERMINATE,
        C.PnpWork.TOKEN_AUTH,
        C.PnpWork.BACKOFF,
    ],
)
@pytest.mark.asyncio(loop_scope="session")
async def test_render_pnp_credentials(
    monkeypatch: pytest.MonkeyPatch, work: C.PnpWork
) -> None:
    async def render(auth_required: bool) -> dict[str, Any]:
        jinja_data = {
            "udi": "PID:C9200,VID:V01,SN:ABC",
            "correlator": "corr-3",
            "auth_required": auth_required,
        }
        response = await render_jinja_template(work, jinja_data)
        return xmltodict.parse(response.body)["pnp"]

    monkeypatch.setattr(config, "PNP_USER", "test")
    monkeypatch.setattr(config, "PNP_PASSWORD", "secret")
    pnp = await render(auth_required=True)
    assert (pnp["@usr"], pnp["@pwd"]) == ("test", "secret")

    # device didn't ask for authentication -> no credentials
    pnp = await render(auth_required=False)
    assert "@usr" not in pnp and "@pwd" not in pnp

    monkeypatch.setattr(config, "PNP_USER", None)
    monkeypatch.setattr(config, "PNP_PASSWORD", None)
    pnp = await render(auth_required=True)
    assert "@usr" not in pnp and "@pwd" not in pnp


@pytest.mark.parametrize("auth_required", [True, False])
def test_create_device_takes_auth_required(auth_required: bool) -> None:
    data = xmltodict.parse((EXAMPLE_DATA / "work-request.xml").read_text())
    data["pnp"]["info"]["deviceId"]["authRequired"] = str(auth_required).lower()

    device = PnpWorkRequest.model_validate(data).create_device()

    assert device.auth_required is auth_required


def test_work_request_pnp_info_contains_auth_required() -> None:
    data = xmltodict.parse((EXAMPLE_DATA / "work-request.xml").read_text())
    data["pnp"]["info"]["deviceId"]["authRequired"] = "true"

    assert PnpWorkRequest.model_validate(data).get_pnp_info["auth_required"] is True

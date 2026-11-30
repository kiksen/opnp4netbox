from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

import pytest
import xmltodict
from httpx import AsyncClient
from sqlalchemy import select

from opnp4nb import constants as C
from opnp4nb.config import config
from opnp4nb.crud import flow as crud_flow
from opnp4nb.models import database_models as D
from opnp4nb.models import flow_models as FM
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
from opnp4nb.routers import pnp as pnp_router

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
    assert request["@xmlns"] == C.URN.CERT_INSTALL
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
    assert request["@xmlns"] == C.URN.CERT_INSTALL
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
    assert get_work_response_handler(C.URN.CERT_INSTALL, success) is handle_cert_install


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
    async def render(auth_required: bool, is_https: bool = True) -> dict[str, Any]:
        jinja_data = {
            "udi": "PID:C9200,VID:V01,SN:ABC",
            "correlator": "corr-3",
            "auth_required": auth_required,
            "is_https": is_https,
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

    # plain http -> never send credentials
    pnp = await render(auth_required=True, is_https=False)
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


def test_work_request_pnp_info_contains_is_https() -> None:
    data = xmltodict.parse((EXAMPLE_DATA / "work-request.xml").read_text())
    request = PnpWorkRequest.model_validate(data)
    assert request.get_pnp_info["is_https"] is False
    request.is_https = True
    assert request.get_pnp_info["is_https"] is True


# --------------------------------------------------------------------------- #
# Flow über WORK-REQUEST / WORK-RESPONSE                                       #
# --------------------------------------------------------------------------- #

FLOW_UDI = "PID:WS-C2960CX-8PC-L,VID:V04,SN:REMOVED_SECRET_28"  # aus work-request.xml
RESPONSE_UDI = (
    "PID:CISCO3945-CHASSIS,VID:V02,SN:REMOVED_SECRET_32"  # aus den response-*.xml
)


@pytest.fixture
async def flow_device(db_session):
    """Device mit einem Flow aus zwei Schritten: CERT_INSTALL, CERT_REMOVE."""
    device = D.Device(
        udi=FLOW_UDI,
        serial_number="REMOVED_SECRET_28",
        model_type="WS-C2960CX-8PC-L",
        hostname="flow-pnp",
        ip_address="10.0.0.9",
        exists_in_netbox=True,
    )
    db_session.add(device)
    await db_session.commit()

    await crud_flow.set_device_flow(db_session, device, FM.FlowName.CERT_INSTALL)
    device.flow_run.append(C.PnpWork.CERT_REMOVE)
    await db_session.commit()

    yield device

    await db_session.delete(device)
    await db_session.commit()


async def _send_work_request(client: AsyncClient) -> None:
    xml = (EXAMPLE_DATA / "work-request.xml").read_text()
    response = await client.post("/pnp/WORK-REQUEST", content=xml)
    assert response.status_code == 200


async def _send_work_response(client: AsyncClient, filename: str) -> None:
    xml = (EXAMPLE_DATA / filename).read_text().replace(RESPONSE_UDI, FLOW_UDI)
    response = await client.post("/pnp/WORK-RESPONSE", content=xml)
    assert response.status_code == 200


@pytest.mark.asyncio(loop_scope="session")
async def test_flow_steps_follow_request_and_response(
    create_client: AsyncClient, flow_device: D.Device
) -> None:
    flow = flow_device.flow_run
    assert flow.status == C.FlowStatus.PENDING

    # Request: erster Schritt wird gestartet
    await _send_work_request(create_client)
    assert flow_device.work == C.PnpWork.CERT_INSTALL
    assert flow_device.work_status == C.PnpWorkStatus.WORKING
    assert [e.status for e in flow.entries] == [
        C.FlowStatus.RUNNING,
        C.FlowStatus.PENDING,
    ]

    # Response (success): Schritt fertig, Gerät wartet wieder
    await _send_work_response(create_client, "response-certificate-install-success.xml")
    assert flow_device.work_status == C.PnpWorkStatus.WAITING
    assert [e.status for e in flow.entries] == [
        C.FlowStatus.FINISHED,
        C.FlowStatus.PENDING,
    ]

    # nächster Request: zweiter Schritt
    await _send_work_request(create_client)
    assert flow_device.work == C.PnpWork.CERT_REMOVE
    assert flow.entries[1].status == C.FlowStatus.RUNNING

    await _send_work_response(create_client, "response-certificate-install-success.xml")
    assert flow.status == C.FlowStatus.FINISHED


@pytest.mark.asyncio(loop_scope="session")
async def test_flow_failed_response_cancels_rest(
    create_client: AsyncClient, flow_device: D.Device
) -> None:
    await _send_work_request(create_client)
    await _send_work_response(create_client, "response-certificate-install-error.xml")

    assert [e.status for e in flow_device.flow_run.entries] == [
        C.FlowStatus.FAILED,
        C.FlowStatus.CANCELLED,
    ]
    assert flow_device.flow_run.status == C.FlowStatus.FAILED
    assert flow_device.work_status == C.PnpWorkStatus.WAITING


@pytest.mark.asyncio(loop_scope="session")
async def test_request_while_working_releases_step_for_retry(
    create_client: AsyncClient, flow_device: D.Device
) -> None:
    await _send_work_request(create_client)
    assert flow_device.work_status == C.PnpWorkStatus.WORKING

    # device asks again without answering: BYE, the step is handed out again later
    await _send_work_request(create_client)
    assert flow_device.work_status == C.PnpWorkStatus.WAITING
    assert flow_device.flow_run.entries[0].status == C.FlowStatus.PENDING

    await _send_work_request(create_client)
    assert flow_device.work == C.PnpWork.CERT_INSTALL
    assert flow_device.work_status == C.PnpWorkStatus.WORKING


@pytest.mark.asyncio(loop_scope="session")
@pytest.mark.parametrize(
    ("flow", "work", "status"),
    [
        (FM.FlowName.GET_RUNNING, C.PnpWork.GET_RUNNING, C.PnpWorkStatus.WAITING),
        (FM.FlowName.TOPOLOGY, C.PnpWork.TOPOLOGY, C.PnpWorkStatus.WORKING),
    ],
)
async def test_flow_needs_netbox_decides_pickup(
    create_client: AsyncClient,
    flow_device: D.Device,
    db_session,
    flow: FM.FlowName,
    work: C.PnpWork,
    status: C.PnpWorkStatus,
) -> None:
    """Without netbox only flows with needs_netbox=False are handed out."""
    flow_device.exists_in_netbox = False
    await crud_flow.set_device_flow(db_session, flow_device, flow)

    await _send_work_request(create_client)

    assert flow_device.work_status == status
    assert flow_device.work == work


@pytest.mark.asyncio(loop_scope="session")
async def test_new_device_gets_day0_flow(
    create_client: AsyncClient, db_session, monkeypatch: pytest.MonkeyPatch
) -> None:
    new_udi = "PID:WS-C2960CX-8PC-L,VID:V04,SN:REMOVED_SECRET_22"

    async def no_netbox_scope(ctx: Any) -> None:
        pass

    # the test client has no netbox adapter
    monkeypatch.setattr(pnp_router, "determine_netbox_scope", no_netbox_scope)

    xml = (EXAMPLE_DATA / "work-request.xml").read_text().replace(FLOW_UDI, new_udi)
    response = await create_client.post("/pnp/WORK-REQUEST", content=xml)
    assert response.status_code == 200

    device = (
        await db_session.execute(select(D.Device).where(D.Device.udi == new_udi))
    ).scalar_one()
    try:
        flow = device.flow_run
        assert flow.name == "DAY0"
        assert device.work == C.PnpWork.DEVICEINFO
        assert [e.status for e in flow.entries] == [C.FlowStatus.RUNNING] + [
            C.FlowStatus.PENDING
        ] * (len(flow.entries) - 1)

        # any successful response finishes the running step
        response_xml = (
            (EXAMPLE_DATA / "response-certificate-install-success.xml")
            .read_text()
            .replace(RESPONSE_UDI, new_udi)
        )
        response = await create_client.post("/pnp/WORK-RESPONSE", content=response_xml)
        assert response.status_code == 200
        assert flow.entries[0].status == C.FlowStatus.FINISHED

        # next request takes the second DAY0 step
        await create_client.post("/pnp/WORK-REQUEST", content=xml)
        assert device.work == FM.FLOWS[FM.FlowName.DAY0].steps[1]
        assert flow.entries[1].status == C.FlowStatus.RUNNING
    finally:
        await db_session.delete(device)
        await db_session.commit()


@pytest.mark.asyncio(loop_scope="session")
async def test_known_device_over_http_gets_day0_without_flow(
    create_client: AsyncClient,
    flow_device: D.Device,
    db_session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def no_netbox_scope(ctx: Any) -> None:
        pass

    monkeypatch.setattr(pnp_router, "determine_netbox_scope", no_netbox_scope)

    # flow of the fixture is done -> http device is switched to DAY0
    for entry in flow_device.flow_run.entries:
        entry.status = C.FlowStatus.FINISHED
    await db_session.commit()

    await _send_work_request(create_client)
    assert flow_device.flow_run.name == "DAY0"
    assert flow_device.work == C.PnpWork.DEVICEINFO


@pytest.mark.parametrize(
    "headers, expected",
    [
        ({}, False),
        ({"x-forwarded-proto": "https"}, True),
        ({"x-forwarded-proto": "https, http"}, True),
        ({"x-forwarded-proto": "http"}, False),
    ],
)
def test_is_https_prefers_forwarded_proto(
    headers: dict[str, str], expected: bool
) -> None:
    request = SimpleNamespace(headers=headers, url=SimpleNamespace(scheme="http"))
    assert pnp_router._is_https(request) is expected  # type: ignore[arg-type]


async def test_device_stores_is_https(
    create_client: AsyncClient, db_session, monkeypatch: pytest.MonkeyPatch
) -> None:
    new_udi = "PID:WS-C2960CX-8PC-L,VID:V04,SN:REMOVED_SECRET_38"

    async def no_netbox_scope(ctx: Any) -> None:
        pass

    monkeypatch.setattr(pnp_router, "determine_netbox_scope", no_netbox_scope)

    xml = (EXAMPLE_DATA / "work-request.xml").read_text().replace(FLOW_UDI, new_udi)
    response = await create_client.post(
        "/pnp/WORK-REQUEST", content=xml, headers={"x-forwarded-proto": "https"}
    )
    assert response.status_code == 200

    device = (
        await db_session.execute(select(D.Device).where(D.Device.udi == new_udi))
    ).scalar_one()
    try:
        assert device.is_https is True

        response_xml = (
            (EXAMPLE_DATA / "response-certificate-install-success.xml")
            .read_text()
            .replace(RESPONSE_UDI, new_udi)
        )
        await create_client.post("/pnp/WORK-RESPONSE", content=response_xml)
        await db_session.refresh(device)
        assert device.is_https is False
    finally:
        await db_session.delete(device)
        await db_session.commit()


@pytest.mark.asyncio(loop_scope="session")
async def test_backoff_confirmation_only_touches_the_device(
    create_client: AsyncClient, flow_device: D.Device
) -> None:
    await _send_work_request(create_client)
    assert flow_device.work_status == C.PnpWorkStatus.WORKING
    seen_before = flow_device.last_seen
    idle_before = flow_device.idle_since

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="{FLOW_UDI}">
  <response xmlns="urn:cisco:pnp:backoff" correlator="CiscoPnP-1.0-1" success="1"/>
</pnp>"""
    response = await create_client.post("/pnp/WORK-RESPONSE", content=xml)

    assert response.status_code == 200
    assert "<bye" in response.text
    # no step is finished and the backoff ramp is not restarted
    assert flow_device.work_status == C.PnpWorkStatus.WORKING
    assert flow_device.idle_since == idle_before
    assert flow_device.last_seen >= seen_before


@pytest.mark.asyncio(loop_scope="session")
async def test_sid_is_assigned_by_server_and_stays_stable(
    create_client: AsyncClient, db_session, flow_device
) -> None:
    xml = (
        (EXAMPLE_DATA / "work-request.xml").read_text().replace(RESPONSE_UDI, FLOW_UDI)
    )
    first = await create_client.post("/pnp/WORK-REQUEST", content=xml)
    assert first.status_code == 200
    await db_session.refresh(flow_device)
    sid = flow_device.sid
    assert sid

    # a foreign sid from the device never overwrites the server sid
    foreign = xml.replace("<pnp ", '<pnp sid="foreign" ', 1)
    await create_client.post("/pnp/WORK-REQUEST", content=foreign)
    await db_session.refresh(flow_device)
    assert flow_device.sid == sid


@pytest.mark.asyncio(loop_scope="session")
async def test_bye_template_carries_sid_in_work_info() -> None:
    response = await render_jinja_template(
        C.PnpWork.BYE, {"udi": FLOW_UDI, "correlator": "c1", "sid": "abc"}
    )
    parsed = xmltodict.parse(response.body)
    assert parsed["pnp"]["@sid"] == "abc"
    assert parsed["pnp"]["info"]["workInfo"]["sid"] == "abc"

import pytest
from httpx import AsyncClient

from opnp4nb import constants as C
from opnp4nb.config import config
from opnp4nb.crud import flow as crud_flow
from opnp4nb.helper.trustpoints import parse_trustpoints
from opnp4nb.models import database_models as D
from opnp4nb.models import flow_models as FM

EXAMPLE_DATA = config.BASE_DIR / "example_data"
UDI = "PID:WS-C2960CX-8PC-L,VID:V04,SN:REMOVED_SECRET_28"  # from work-request.xml

OUTPUT_WITH_LABEL = """
Switch#show crypto pki trustpoints | inc Trustpoint
Trustpoint CISCO_IDEVID_SUDI:
Trustpoint CISCO_IDEVID_SUDI0:
Trustpoint TP-self-signed-977988545:
Trustpoint SLA-TrustPoint:
Trustpoint opnp:
Switch#
"""

OUTPUT_WITHOUT_LABEL = OUTPUT_WITH_LABEL.replace("Trustpoint opnp:\n", "")


def _exec_response(text: str) -> str:
    return f"""<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="{UDI}">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="corr-1" success="1">
    <execLog>
      <dialogueLog>
        <sent>show crypto pki trustpoints | inc Trustpoint</sent>
        <received>
          <text>{text}</text>
        </received>
      </dialogueLog>
    </execLog>
  </response>
</pnp>
"""


def test_parse_trustpoints() -> None:
    assert parse_trustpoints(OUTPUT_WITH_LABEL) == [
        "CISCO_IDEVID_SUDI",
        "CISCO_IDEVID_SUDI0",
        "TP-self-signed-977988545",
        "SLA-TrustPoint",
        "opnp",
    ]
    assert "opnp" not in parse_trustpoints(OUTPUT_WITHOUT_LABEL)
    assert parse_trustpoints("") == []


def test_flow_skip_pending() -> None:
    run = D.FlowRun.from_template(FM.FlowName.DAY0)
    steps = [e.work for e in run.entries]
    assert steps == list(FM.FLOWS[FM.FlowName.DAY0].steps)

    assert run.skip_pending(C.PnpWork.CERT_INSTALL)
    assert not run.skip_pending(C.PnpWork.CERT_INSTALL)  # no pending one left
    skipped = [e for e in run.entries if e.status == C.FlowStatus.SKIPPED]
    assert [e.work for e in skipped] == [C.PnpWork.CERT_INSTALL]
    # skipped steps are never "current"
    run.entries[0].status = C.FlowStatus.FINISHED
    run.entries[1].status = C.FlowStatus.FINISHED
    assert run.current.work == C.PnpWork.DEVICE_AUTH


def test_flow_status_with_skipped_steps() -> None:
    run = D.FlowRun.from_template(FM.FlowName.DAY0)
    for e in run.entries:
        e.status = C.FlowStatus.FINISHED
    run.entries[2].status = C.FlowStatus.SKIPPED
    assert run.status == C.FlowStatus.FINISHED


@pytest.fixture
async def day0_device(db_session):
    """Device in DAY0 after DEVICEINFO: the next step is SH_TRUSTPOINTS."""
    device = D.Device(
        udi=UDI,
        serial_number="REMOVED_SECRET_28",
        model_type="WS-C2960CX-8PC-L",
        hostname="trust-pnp",
        ip_address="10.0.0.9",
        exists_in_netbox=True,
    )
    db_session.add(device)
    await db_session.commit()

    await crud_flow.set_device_flow(db_session, device, FM.FlowName.DAY0)
    device.flow_run.entries[0].status = C.FlowStatus.FINISHED
    await db_session.commit()

    yield device

    await db_session.delete(device)
    await db_session.commit()


async def _request(client: AsyncClient) -> None:
    xml = (EXAMPLE_DATA / "work-request.xml").read_text()
    response = await client.post("/pnp/WORK-REQUEST", content=xml)
    assert response.status_code == 200


async def _response(client: AsyncClient, text: str) -> None:
    response = await client.post("/pnp/WORK-RESPONSE", content=_exec_response(text))
    assert response.status_code == 200


@pytest.mark.asyncio(loop_scope="session")
async def test_day0_skips_cert_install_if_label_exists(
    create_client: AsyncClient, day0_device: D.Device
) -> None:
    await _request(create_client)
    assert day0_device.work == C.PnpWork.SH_TRUSTPOINTS

    await _response(create_client, OUTPUT_WITH_LABEL)
    statuses = {e.work: e.status for e in day0_device.flow_run.entries}
    assert statuses[C.PnpWork.SH_TRUSTPOINTS] == C.FlowStatus.FINISHED
    assert statuses[C.PnpWork.CERT_INSTALL] == C.FlowStatus.SKIPPED

    await _request(create_client)
    assert day0_device.work == C.PnpWork.DEVICE_AUTH


@pytest.mark.asyncio(loop_scope="session")
async def test_day0_installs_certificate_if_label_missing(
    create_client: AsyncClient, day0_device: D.Device
) -> None:
    await _request(create_client)
    await _response(create_client, OUTPUT_WITHOUT_LABEL)

    statuses = {e.work: e.status for e in day0_device.flow_run.entries}
    assert statuses[C.PnpWork.SH_TRUSTPOINTS] == C.FlowStatus.FINISHED
    assert statuses[C.PnpWork.CERT_INSTALL] == C.FlowStatus.PENDING

    await _request(create_client)
    assert day0_device.work == C.PnpWork.CERT_INSTALL

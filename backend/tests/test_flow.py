"""
Flows: every work runs as flow run. The pnp cycle is simulated with the
example xml files: WORK-REQUEST -> work | BYE, WORK-RESPONSE -> always BYE.
"""

import json
from collections.abc import AsyncGenerator
from typing import Any

import pytest
import xmltodict
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from opnp4nb import constants as C
from opnp4nb import dependencies
from opnp4nb.config import config
from opnp4nb.crud import config_file as CF
from opnp4nb.crud import device as dev
from opnp4nb.crud import flow as F
from opnp4nb.exceptions import NotFoundError, WrongValueError
from opnp4nb.main import app
from opnp4nb.models import database_models as D
from opnp4nb.models import pydantic_models as P

pytestmark = pytest.mark.asyncio(loop_scope="session")

API = "/api/v1"
EXAMPLE_DATA = config.BASE_DIR / "example_data"


class FakeNetbox:
    """
    Inventory port without netbox. prepared=True: the serial already exists in netbox.
    """

    def __init__(self, prepared: bool = False) -> None:
        self.prepared = prepared
        self.created: list[Any] = []

    async def find_site_for_ip_full(self, ip: str, filter: Any) -> tuple[str, str]:
        return "bonn", "10.0.0.0/8"

    async def device_exists(self, serial: str) -> dict[str, Any]:
        if self.prepared:
            return {"id": 1, "serial": serial}
        raise NotFoundError(f"{serial} not found")

    async def create_devices(self, *args: Any, **kwargs: Any) -> None:
        self.created.append(args)


async def ensure_default_config(db: AsyncSession) -> D.ConfigFile:
    default = await CF.get_default_config_db(db)
    if default is None:
        default = await CF.create_config(
            db, P.NewConfigFile(name="flow-default", content="hostname x")
        )
        default.is_default = True
        await db.commit()
    return default


@pytest.fixture
async def netbox(
    monkeypatch: pytest.MonkeyPatch,
    create_client: AsyncClient,
    db_session: AsyncSession,
) -> FakeNetbox:
    """
    Fake netbox + day0 criteria met for the example device infos (independent of the .env)
    """
    nb = FakeNetbox()
    monkeypatch.setitem(
        app.dependency_overrides, dependencies.get_inventory_adapter, lambda: nb
    )
    monkeypatch.setattr(config, "DEFAULT_SEND_DEFAULT_CONFIG", True)
    monkeypatch.setattr(config, "DEFAULT_DEVICE_NAMES", ["switch", "SZDEWGZSED01-1"])
    monkeypatch.setattr(config, "DEFAULT_PNP_PROFILES", ["test", "TEST"])
    await ensure_default_config(db_session)
    return nb


class PnpDevice:
    """
    Simulates the pnp agent of one device.
    """

    def __init__(self, client: AsyncClient, serial: str) -> None:
        self.client = client
        self.udi = f"PID:WS-C2960CX-8PC-L,VID:V04,SN:{serial}"
        self.counter = 0
        self.correlator = ""

    async def work_request(self) -> dict[str, Any]:
        """
        Returns the <request> of the answer, None for BYE
        """
        self.counter += 1
        self.correlator = f"CiscoPnP-test-{self.udi}-{self.counter}"
        data = xmltodict.parse((EXAMPLE_DATA / "work-request.xml").read_text())
        data["pnp"]["@udi"] = self.udi
        data["pnp"]["info"]["@correlator"] = self.correlator
        data["pnp"]["info"]["deviceId"]["udi"] = self.udi

        response = await self.client.post(
            "/pnp/WORK-REQUEST", content=xmltodict.unparse(data)
        )
        assert response.status_code == 200, response.text
        return xmltodict.parse(response.content)["pnp"]

    async def work_response(
        self,
        filename: str,
        success: bool | None = None,
        correlator: str | None = None,
        change: Any = None,
    ) -> dict[str, Any]:
        path = EXAMPLE_DATA / filename
        if path.suffix == ".json":
            data = json.loads(path.read_text(), strict=False)
        else:
            data = xmltodict.parse(path.read_text())
        data["pnp"]["@udi"] = self.udi
        data["pnp"]["response"]["@correlator"] = correlator or self.correlator
        if success is not None:
            data["pnp"]["response"]["@success"] = "1" if success else "0"
        if change:
            change(data)

        response = await self.client.post(
            "/pnp/WORK-RESPONSE", content=xmltodict.unparse(data)
        )
        assert response.status_code == 200, response.text
        pnp = xmltodict.parse(response.content)["pnp"]
        # the pnp spec: a work-response is always answered with BYE
        assert "bye" in pnp["info"]["workInfo"]
        return pnp


def request_urn(pnp: dict[str, Any]) -> str:
    if "request" in pnp:
        return pnp["request"]["@xmlns"]
    assert "bye" in pnp["info"]["workInfo"]
    return "bye"


async def get_device(db: AsyncSession, pnp_device: PnpDevice) -> D.Device:
    device = await dev.exists_device(db, pnp_device.udi)
    assert device is not None
    return device


async def day0_until_topology(pnp_device: PnpDevice) -> None:
    assert request_urn(await pnp_device.work_request()) == C.URN_DEVICEINFO
    await pnp_device.work_response(DEVINFO)
    assert request_urn(await pnp_device.work_request()) == C.URN_CERT_INSTALL
    await pnp_device.work_response("response-certificate-install-success.xml")
    assert request_urn(await pnp_device.work_request()) == C.URN_DEVICE_AUTH
    await pnp_device.work_response("response-dev-auth-C2960CX.xml")
    assert request_urn(await pnp_device.work_request()) == C.URN_TOPOLOGY


# hostname "switch", pnp profile "test"
DEVINFO = "response-dev-info-backup-server.xml"


# ──────────────────────────────────────────────
# Seed
# ──────────────────────────────────────────────


async def test_seeded_templates(db_session: AsyncSession) -> None:
    day0 = await F.get_default_template(db_session)

    assert day0 is not None and day0.name == "day0"
    assert F.step_works(day0.steps) == [
        C.PnpWork.DEVICEINFO,
        C.PnpWork.CERT_INSTALL,
        C.PnpWork.DEVICE_AUTH,
        C.PnpWork.TOPOLOGY,
        C.PnpWork.DEFAULT_CONFIG,
    ]

    for work in C.PnpWork:
        template = await F.get_template_by_name(db_session, work.value)
        if work in C.PnpWorkNoFlowStep:
            assert template is None
        else:
            assert template is not None, work


# ──────────────────────────────────────────────
# day0 via pnp
# ──────────────────────────────────────────────


async def test_day0_new_device(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    pnp_device = PnpDevice(create_client, "FLOWNEW001")

    await day0_until_topology(pnp_device)
    device = await get_device(db_session, pnp_device)
    assert device.work == C.PnpWork.TOPOLOGY
    assert device.work_status == C.PnpWorkStatus.WORKING
    # created in netbox and assigned to the site
    assert len(netbox.created) == 1
    assert device.exists_in_netbox
    assert device.site.slug == "bonn"

    await pnp_device.work_response("response-topology-no-Elements.xml")
    pnp = await pnp_device.work_request()
    assert request_urn(pnp) == C.URN_CONFIG
    assert "download/default/" in xmltodict.unparse({"pnp": pnp})
    # the config marked as default (no config_id in the template)
    assert device.work_parameters is not None
    assert device.work_parameters["config_id"] is None

    await pnp_device.work_response("response-config-success-C9800.json")
    assert request_urn(await pnp_device.work_request()) == "bye"
    assert await F.get_active_run(db_session, device.id) is None

    runs = await F.get_runs(db_session, device.id)
    assert runs[0].name == "day0"
    assert runs[0].status == C.FlowRunStatus.DONE
    assert all(s.status == C.FlowStepStatus.DONE for s in runs[0].steps)


async def test_day0_prepared_device(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    """
    Already in netbox: same day0, just not created again.
    """
    netbox.prepared = True
    pnp_device = PnpDevice(create_client, "FLOWPREP01")

    await day0_until_topology(pnp_device)

    device = await get_device(db_session, pnp_device)
    assert netbox.created == []
    assert device.exists_in_netbox


@pytest.mark.parametrize(
    ("setting", "value"),
    [
        ("DEFAULT_SEND_DEFAULT_CONFIG", False),
        ("DEFAULT_DEVICE_NAMES", ["router"]),
        ("DEFAULT_PNP_PROFILES", ["pnp-zero-touch"]),
    ],
)
async def test_day0_stops_if_criteria_not_met(
    netbox: FakeNetbox,
    create_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    setting: str,
    value: Any,
) -> None:
    monkeypatch.setattr(config, setting, value)
    pnp_device = PnpDevice(create_client, f"FLOWSTOP{setting[8:12]}")

    assert request_urn(await pnp_device.work_request()) == C.URN_DEVICEINFO
    await pnp_device.work_response(DEVINFO)
    assert request_urn(await pnp_device.work_request()) == "bye"

    device = await get_device(db_session, pnp_device)
    # created in netbox anyway
    assert device.exists_in_netbox

    run = (await F.get_runs(db_session, device.id))[0]
    assert run.status == C.FlowRunStatus.DONE
    assert [s.status for s in run.steps] == [C.FlowStepStatus.DONE] + [
        C.FlowStepStatus.SKIPPED
    ] * 4


async def test_day0_stops_without_default_config(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    default = await CF.get_default_config_db(db_session)
    assert default is not None
    default.is_default = False
    await db_session.commit()

    try:
        pnp_device = PnpDevice(create_client, "FLOWNOCFG1")
        await pnp_device.work_request()
        await pnp_device.work_response(DEVINFO)
        assert request_urn(await pnp_device.work_request()) == "bye"
    finally:
        default.is_default = True
        await db_session.commit()


async def test_device_auth_error_aborts_day0(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    pnp_device = PnpDevice(create_client, "FLOWAUTH01")

    await pnp_device.work_request()
    await pnp_device.work_response(DEVINFO)
    await pnp_device.work_request()
    await pnp_device.work_response("response-certificate-install-success.xml")
    assert request_urn(await pnp_device.work_request()) == C.URN_DEVICE_AUTH
    await pnp_device.work_response("response-dev-auth-C2960CX.xml", success=False)

    assert request_urn(await pnp_device.work_request()) == "bye"

    device = await get_device(db_session, pnp_device)
    run = (await F.get_runs(db_session, device.id))[0]
    assert run.status == C.FlowRunStatus.FAILED
    assert [s.status for s in run.steps] == [
        C.FlowStepStatus.DONE,
        C.FlowStepStatus.DONE,
        C.FlowStepStatus.FAILED,
        C.FlowStepStatus.SKIPPED,
        C.FlowStepStatus.SKIPPED,
    ]


async def test_topology_error_continues(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    pnp_device = PnpDevice(create_client, "FLOWTOPO01")

    await day0_until_topology(pnp_device)
    await pnp_device.work_response("response-topology-no-Elements.xml", success=False)

    # TOPOLOGY has on_error CONTINUE
    assert request_urn(await pnp_device.work_request()) == C.URN_CONFIG


async def test_stack_inserts_show_switch(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    pnp_device = PnpDevice(create_client, "FLOWSTACK1")

    await pnp_device.work_request()
    await pnp_device.work_response("response-dev-info-C9200stack-C9200L-48P-4G.json")

    device = await get_device(db_session, pnp_device)
    run = await F.get_active_run(db_session, device.id)
    assert run is not None
    step = run.steps[1]
    assert step["parameters"] == {"work": C.PnpWork.EXEC, "command": "show switch"}
    assert step["inserted_by"] == "stack-info"

    pnp = await pnp_device.work_request()
    assert request_urn(pnp) == C.URN_EXEC
    assert pnp["request"]["execCLI"]["cmd"] == "show switch"


async def test_clock_error_inserts_fix(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    pnp_device = PnpDevice(create_client, "FLOWCLOCK1")

    await pnp_device.work_request()
    await pnp_device.work_response(DEVINFO)
    assert request_urn(await pnp_device.work_request()) == C.URN_CERT_INSTALL
    await pnp_device.work_response("response-certificate-install-error.xml")

    device = await get_device(db_session, pnp_device)
    run = await F.get_active_run(db_session, device.id)
    assert run is not None, "recovered: the run goes on"
    assert F.step_works(run.steps)[2:4] == [C.PnpWork.EXEC, C.PnpWork.CERT_INSTALL]

    pnp = await pnp_device.work_request()
    assert pnp["request"]["execCLI"]["cmd"].startswith("clock set ")
    await pnp_device.work_response("response-cli-exec-success.xml")
    assert request_urn(await pnp_device.work_request()) == C.URN_CERT_INSTALL

    # the fix is not repeated: second clock error aborts
    await pnp_device.work_response("response-certificate-install-error.xml")
    assert await F.get_active_run(db_session, device.id) is None
    assert (await F.get_runs(db_session, device.id))[0].status == C.FlowRunStatus.FAILED


async def test_lost_response_fails_step(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    pnp_device = PnpDevice(create_client, "FLOWLOST01")

    await pnp_device.work_request()
    await pnp_device.work_response(DEVINFO)
    assert request_urn(await pnp_device.work_request()) == C.URN_CERT_INSTALL

    # no response for CERT_INSTALL, the agent asks again
    assert request_urn(await pnp_device.work_request()) == "bye"

    device = await get_device(db_session, pnp_device)
    run = (await F.get_runs(db_session, device.id))[0]
    assert run.status == C.FlowRunStatus.FAILED
    assert run.steps[1].result == "No work-response for CERT_INSTALL received!"


async def test_wrong_correlator_doesnt_continue(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    pnp_device = PnpDevice(create_client, "FLOWCORR01")

    await pnp_device.work_request()
    await pnp_device.work_response(DEVINFO, correlator="somebody-else")

    device = await get_device(db_session, pnp_device)
    run = await F.get_active_run(db_session, device.id)
    assert run is not None
    assert run.current_index == 0
    assert run.steps[0]["status"] == C.FlowStepStatus.WORKING


# ──────────────────────────────────────────────
# Device API
# ──────────────────────────────────────────────


@pytest.fixture
async def api_device(db_session: AsyncSession) -> AsyncGenerator[D.Device, None]:
    device = await dev.create_device_if_needed(
        db_session,
        D.Device(
            udi="PID:TEST-FLOW,VID:V01,SN:REMOVED_SECRET_21",
            serial_number="REMOVED_SECRET_21",
            model_type="TEST-FLOW",
            hostname="Switch_FLOW",
            work=C.PnpWork.BYE,
            work_status=C.PnpWorkStatus.WAITING,
        ),
    )
    await dev.update_device_site_by_siteSlug2(db_session, device, "bonn")
    await F.abort_run(db_session, device, "test", raise_if_none=False)
    yield device
    await F.abort_run(db_session, device, "test", raise_if_none=False)


async def test_set_work_runs_single_flow(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    response = await client.patch(f"{API}/device/{api_device.id}/work/RELOAD")
    assert response.status_code == 200, response.text
    active = response.json()["detail"]["result"]["active_flow"]
    assert active["name"] == "RELOAD"
    assert active["current_work"] == C.PnpWork.RELOAD

    # a waiting single work is replaced
    response = await client.patch(
        f"{API}/device/{api_device.id}",
        json={
            "id": api_device.id,
            "parameters": {"work": "EXEC", "command": "show version"},
        },
    )
    assert response.status_code == 200, response.text
    assert api_device.work == C.PnpWork.EXEC
    assert api_device.work_parameters == {"work": "EXEC", "command": "show version"}

    runs = await F.get_runs(db_session, api_device.id)
    assert [r.status for r in runs[:2]] == [
        C.FlowRunStatus.RUNNING,
        C.FlowRunStatus.ABORTED,
    ]

    # parameters None -> abort
    response = await client.patch(
        f"{API}/device/{api_device.id}", json={"id": api_device.id}
    )
    assert response.status_code == 200, response.text
    assert api_device.work == C.PnpWork.BYE
    assert await F.get_active_run(db_session, api_device.id) is None


async def test_waiting_flow_is_replaced(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    day0 = await F.get_default_template(db_session)
    assert day0 is not None
    url = f"{API}/device/{api_device.id}/flow"

    # any flow can be started by the user, also day0 again
    response = await client.post(url, json={"template_id": day0.id})
    assert response.status_code == 200, response.text
    assert response.json()["name"] == "day0"

    # nothing was picked up yet -> replaced (flow is flow, not only single works)
    response = await client.patch(f"{API}/device/{api_device.id}/work/RELOAD")
    assert response.status_code == 200, response.text

    runs = await F.get_runs(db_session, api_device.id)
    assert [(r.name, r.status) for r in runs[:2]] == [
        ("RELOAD", C.FlowRunStatus.RUNNING),
        ("day0", C.FlowRunStatus.ABORTED),
    ]


async def test_started_flow_blocks(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    day0 = await F.get_default_template(db_session)
    assert day0 is not None

    response = await client.post(
        f"{API}/device/{api_device.id}/flow", json={"template_id": day0.id}
    )
    assert response.status_code == 200, response.text

    # first step done -> the flow is running and blocks
    run = await F.get_active_run(db_session, api_device.id)
    assert run is not None
    run.current_index = 1
    await db_session.commit()

    response = await client.patch(f"{API}/device/{api_device.id}/work/RELOAD")
    assert response.status_code == 400

    response = await client.get(f"{API}/device/{api_device.id}")
    assert response.json()["active_flow"]["name"] == "day0"

    response = await client.delete(f"{API}/device/{api_device.id}/flow")
    assert response.status_code == 200
    assert response.json()["status"] == C.FlowRunStatus.ABORTED

    response = await client.delete(f"{API}/device/{api_device.id}/flow")
    assert response.status_code == 404

    response = await client.get(f"{API}/device/{api_device.id}/flows")
    assert response.json()[0]["status"] == C.FlowRunStatus.ABORTED


async def test_set_work_unknown_template(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    with pytest.raises(NotFoundError):
        await F.start_single_work(db_session, api_device, {"work": "BYE"}, "test")


async def test_start_flow_inputs(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    template = await F.get_template_by_name(db_session, "DEFAULT_CONFIG")
    assert template is not None
    url = f"{API}/device/{api_device.id}/flow"

    # not a user_input field
    response = await client.post(
        url,
        json={"template_id": template.id, "inputs": {"default_config": {"work": "X"}}},
    )
    assert response.status_code == 400

    # wrong type
    response = await client.post(
        url,
        json={
            "template_id": template.id,
            "inputs": {"default_config": {"reload": "maybe"}},
        },
    )
    assert response.status_code == 400

    response = await client.post(
        url,
        json={
            "template_id": template.id,
            "inputs": {"default_config": {"config_id": 1, "reload": True}},
        },
    )
    assert response.status_code == 200, response.text
    assert api_device.work_parameters is not None
    assert api_device.work_parameters["config_id"] == 1
    assert api_device.work_parameters["reload"] is True


async def test_single_default_config_without_config_id(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    template = await F.get_template_by_name(db_session, "DEFAULT_CONFIG")
    assert template is not None

    response = await client.post(
        f"{API}/device/{api_device.id}/flow", json={"template_id": template.id}
    )
    assert response.status_code == 200, response.text
    assert api_device.work == C.PnpWork.DEFAULT_CONFIG


async def test_bulk_flow(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    template = await F.get_template_by_name(db_session, "TOPOLOGY")
    assert template is not None

    response = await client.post(
        f"{API}/device/bulk/flow",
        json={"template_id": template.id, "device_ids": [api_device.id]},
    )
    assert response.status_code == 200, response.text
    assert [r["device_id"] for r in response.json()] == [api_device.id]


# ──────────────────────────────────────────────
# Template API (read only)
# ──────────────────────────────────────────────


async def test_read_templates(client: AsyncClient, db_session: AsyncSession) -> None:
    response = await client.get(f"{API}/flow")
    assert response.status_code == 200
    names = [t["name"] for t in response.json()]
    assert "day0" in names and "RELOAD" in names

    day0 = await F.get_default_template(db_session)
    assert day0 is not None
    response = await client.get(f"{API}/flow/{day0.id}")
    assert response.status_code == 200
    assert response.json()["steps"][0]["id"] == "deviceinfo"

    response = await client.get(f"{API}/flow/99999")
    assert response.status_code == 404

    # no write endpoints, the templates are defined in the code
    response = await client.post(f"{API}/flow", json={})
    assert response.status_code == 405


async def test_read_templates_needs_auth(create_client: AsyncClient) -> None:
    # create_client carries the admin token of the client fixture -> fresh client
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as no_auth:
        response = await no_auth.get(f"{API}/flow")
    assert response.status_code == 401


async def test_seed_updates_template_from_code(db_session: AsyncSession) -> None:
    day0 = await F.get_template_by_name(db_session, "day0")
    assert day0 is not None
    day0.steps = day0.steps[:1]
    await db_session.commit()

    from opnp4nb.database import seed_flow_templates

    await seed_flow_templates(db_session)
    await db_session.refresh(day0)
    assert len(day0.steps) == 5


async def test_build_run_steps_validation() -> None:
    steps = [
        {
            "id": "x",
            "parameters": {"work": "DEFAULT_CONFIG", "apply_to": "running"},
            "user_input": [],
        }
    ]
    # reload / abort_on_syntax_fault are missing
    with pytest.raises(WrongValueError):
        F.build_run_steps(steps)
    with pytest.raises(WrongValueError):
        F.build_run_steps(steps, inputs={"unknown": {}})

    steps[0]["user_input"] = ["reload", "abort_on_syntax_fault"]
    run_steps = F.build_run_steps(
        steps, inputs={"x": {"reload": False, "abort_on_syntax_fault": True}}
    )
    assert run_steps[0]["status"] == "PENDING"
    assert run_steps[0]["parameters"]["config_id"] is None

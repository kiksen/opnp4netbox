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


@pytest.fixture
def netbox(monkeypatch: pytest.MonkeyPatch, create_client: AsyncClient) -> FakeNetbox:
    nb = FakeNetbox()
    monkeypatch.setitem(
        app.dependency_overrides, dependencies.get_inventory_adapter, lambda: nb
    )
    # deterministic, independent of the local .env
    monkeypatch.setattr(config, "DEFAULT_SEND_DEFAULT_CONFIG", False)
    monkeypatch.setattr(config, "AUTO_CLAIM", "prepared")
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
            data = json.loads(path.read_text())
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


async def onboard_until_topology(pnp_device: PnpDevice, devinfo: str) -> None:
    assert request_urn(await pnp_device.work_request()) == C.URN_DEVICEINFO
    await pnp_device.work_response(devinfo)
    assert request_urn(await pnp_device.work_request()) == C.URN_CERT_INSTALL
    await pnp_device.work_response("response-certificate-install-success.xml")
    assert request_urn(await pnp_device.work_request()) == C.URN_DEVICE_AUTH
    await pnp_device.work_response("response-dev-auth-C2960CX.xml")
    assert request_urn(await pnp_device.work_request()) == C.URN_TOPOLOGY


DEVINFO = "response-dev-info-backup-server.xml"


# ──────────────────────────────────────────────
# Seed
# ──────────────────────────────────────────────


async def test_seeded_templates(db_session: AsyncSession) -> None:
    onboarding = await F.get_default_template(db_session, C.FlowKind.ZERO_DAY)
    deploy = await F.get_default_template(db_session, C.FlowKind.N_DAY)

    assert onboarding is not None and onboarding.name == "onboarding"
    assert F.step_works(onboarding.steps) == [
        C.PnpWork.DEVICEINFO,
        C.PnpWork.CERT_INSTALL,
        C.PnpWork.DEVICE_AUTH,
        C.PnpWork.TOPOLOGY,
    ]
    assert deploy is not None and deploy.name == "deploy"
    assert onboarding.state_on_success == C.LifecycleState.ZERO_DAY_DONE
    assert deploy.state_on_success == C.LifecycleState.PROVISIONED

    for work in C.PnpWork:
        template = await F.get_single_template(db_session, work)
        if work in C.PnpWorkNoFlowStep:
            assert template is None
        else:
            assert template is not None, work


# ──────────────────────────────────────────────
# Onboarding via pnp
# ──────────────────────────────────────────────


async def test_onboarding_new_device(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    pnp_device = PnpDevice(create_client, "FLOWNEW001")

    await onboard_until_topology(pnp_device, DEVINFO)
    device = await get_device(db_session, pnp_device)
    assert device.lifecycle_state == C.LifecycleState.ONBOARDING
    assert device.work == C.PnpWork.TOPOLOGY
    assert device.work_status == C.PnpWorkStatus.WORKING

    await pnp_device.work_response("response-topology-no-Elements.xml")

    # created in netbox by opnp -> not prepared -> waits for a claim
    assert len(netbox.created) == 1
    assert device.exists_in_netbox and not device.prepared_in_netbox
    assert device.lifecycle_state == C.LifecycleState.ZERO_DAY_DONE
    assert await F.get_active_run(db_session, device.id) is None
    assert request_urn(await pnp_device.work_request()) == "bye"

    runs = await F.get_runs(db_session, device.id)
    assert runs[0].name == "onboarding"
    assert runs[0].status == C.FlowRunStatus.DONE
    assert all(s.status == C.FlowStepStatus.DONE for s in runs[0].steps)


async def test_onboarding_prepared_device_auto_claims(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    netbox.prepared = True
    pnp_device = PnpDevice(create_client, "FLOWPREP01")

    await onboard_until_topology(pnp_device, DEVINFO)
    await pnp_device.work_response("response-topology-no-Elements.xml")

    device = await get_device(db_session, pnp_device)
    assert device.prepared_in_netbox
    assert netbox.created == []
    assert device.lifecycle_state == C.LifecycleState.DEPLOYING

    # deploy flow: netbox config, write memory
    assert request_urn(await pnp_device.work_request()) == C.URN_CONFIG
    run = await F.get_active_run(db_session, device.id)
    assert run is not None and run.name == "deploy"


async def test_auto_claim_none(
    netbox: FakeNetbox,
    create_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "AUTO_CLAIM", "none")
    netbox.prepared = True
    pnp_device = PnpDevice(create_client, "FLOWNONE01")

    await onboard_until_topology(pnp_device, DEVINFO)
    await pnp_device.work_response("response-topology-no-Elements.xml")

    device = await get_device(db_session, pnp_device)
    assert device.lifecycle_state == C.LifecycleState.ZERO_DAY_DONE
    assert await F.get_active_run(db_session, device.id) is None


async def test_device_auth_error_aborts_onboarding(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    pnp_device = PnpDevice(create_client, "FLOWAUTH01")

    await pnp_device.work_request()
    await pnp_device.work_response(DEVINFO)
    await pnp_device.work_request()
    await pnp_device.work_response("response-certificate-install-success.xml")
    assert request_urn(await pnp_device.work_request()) == C.URN_DEVICE_AUTH
    await pnp_device.work_response("response-dev-auth-C2960CX.xml", success=False)

    device = await get_device(db_session, pnp_device)
    assert device.lifecycle_state == C.LifecycleState.ERROR
    assert request_urn(await pnp_device.work_request()) == "bye"

    run = (await F.get_runs(db_session, device.id))[0]
    assert run.status == C.FlowRunStatus.FAILED
    assert [s.status for s in run.steps] == [
        C.FlowStepStatus.DONE,
        C.FlowStepStatus.DONE,
        C.FlowStepStatus.FAILED,
        C.FlowStepStatus.SKIPPED,
    ]


async def test_topology_error_continues(
    netbox: FakeNetbox, create_client: AsyncClient, db_session: AsyncSession
) -> None:
    pnp_device = PnpDevice(create_client, "FLOWTOPO01")

    await onboard_until_topology(pnp_device, DEVINFO)
    await pnp_device.work_response("response-topology-no-Elements.xml", success=False)

    device = await get_device(db_session, pnp_device)
    # TOPOLOGY has on_error CONTINUE
    assert device.lifecycle_state == C.LifecycleState.ZERO_DAY_DONE


async def test_default_config_inserted_at_end(
    netbox: FakeNetbox,
    create_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    default = await CF.get_default_config_db(db_session)
    if default is None:
        created = await CF.create_config(
            db_session, P.NewConfigFile(name="flow-default", content="hostname x")
        )
        created.is_default = True
        await db_session.commit()
        default = created

    monkeypatch.setattr(config, "DEFAULT_SEND_DEFAULT_CONFIG", True)
    monkeypatch.setattr(config, "DEFAULT_DEVICE_NAMES", ["switch"])
    monkeypatch.setattr(config, "DEFAULT_PNP_PROFILES", ["test"])
    pnp_device = PnpDevice(create_client, "FLOWDEF001")

    await pnp_device.work_request()
    await pnp_device.work_response(DEVINFO)

    device = await get_device(db_session, pnp_device)
    run = await F.get_active_run(db_session, device.id)
    assert run is not None
    last = run.steps[-1]
    assert last["parameters"]["work"] == C.PnpWork.DEFAULT_CONFIG
    assert last["parameters"]["config_id"] == default.id
    assert last["inserted_by"] == "default-config"
    # certificate / device auth / topology first
    assert F.step_works(run.steps)[1:4] == [
        C.PnpWork.CERT_INSTALL,
        C.PnpWork.DEVICE_AUTH,
        C.PnpWork.TOPOLOGY,
    ]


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
    assert device.lifecycle_state == C.LifecycleState.ERROR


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
    assert active["kind"] == C.FlowKind.SINGLE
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


async def test_start_flow_blocked_by_running_flow(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    onboarding = await F.get_default_template(db_session, C.FlowKind.ZERO_DAY)
    assert onboarding is not None

    response = await client.post(
        f"{API}/device/{api_device.id}/flow", json={"template_id": onboarding.id}
    )
    assert response.status_code == 200, response.text
    assert response.json()["name"] == "onboarding"
    assert api_device.lifecycle_state == C.LifecycleState.ONBOARDING

    response = await client.patch(f"{API}/device/{api_device.id}/work/RELOAD")
    assert response.status_code == 400

    response = await client.get(f"{API}/device/{api_device.id}")
    assert response.json()["active_flow"]["name"] == "onboarding"

    response = await client.delete(f"{API}/device/{api_device.id}/flow")
    assert response.status_code == 200
    assert response.json()["status"] == C.FlowRunStatus.ABORTED

    response = await client.delete(f"{API}/device/{api_device.id}/flow")
    assert response.status_code == 404

    response = await client.get(f"{API}/device/{api_device.id}/flows")
    assert response.json()[0]["status"] == C.FlowRunStatus.ABORTED


async def test_start_flow_inputs(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    template = await F.get_single_template(db_session, C.PnpWork.DEFAULT_CONFIG)
    assert template is not None
    url = f"{API}/device/{api_device.id}/flow"

    # config_id is missing
    response = await client.post(url, json={"template_id": template.id})
    assert response.status_code == 400

    # not a user_input field
    response = await client.post(
        url,
        json={"template_id": template.id, "inputs": {"default_config": {"work": "X"}}},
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


async def test_claim(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    url = f"{API}/device/{api_device.id}/claim"

    api_device.lifecycle_state = C.LifecycleState.NEW
    await db_session.commit()
    response = await client.post(url)
    assert response.status_code == 400

    api_device.lifecycle_state = C.LifecycleState.ZERO_DAY_DONE
    await db_session.commit()
    response = await client.post(url)
    assert response.status_code == 200, response.text
    assert response.json()["name"] == "deploy"
    assert api_device.lifecycle_state == C.LifecycleState.DEPLOYING
    assert api_device.work == C.PnpWork.NETBOX_CONFIG


async def test_bulk_flow(
    client: AsyncClient, api_device: D.Device, db_session: AsyncSession
) -> None:
    template = await F.get_single_template(db_session, C.PnpWork.TOPOLOGY)
    assert template is not None

    response = await client.post(
        f"{API}/device/bulk/flow",
        json={"template_id": template.id, "device_ids": [api_device.id]},
    )
    assert response.status_code == 200, response.text
    assert [r["device_id"] for r in response.json()] == [api_device.id]


# ──────────────────────────────────────────────
# Template API
# ──────────────────────────────────────────────


async def test_template_crud(client: AsyncClient, db_session: AsyncSession) -> None:
    body = {
        "name": "test-flow",
        "kind": "N_DAY",
        "is_default": True,
        "steps": [
            {"id": "a", "parameters": {"work": "GET_RUNNING"}},
            {"id": "b", "parameters": {"work": "EXEC", "command": "show ip int brief"}},
        ],
    }
    response = await client.post(f"{API}/flow", json=body)
    assert response.status_code == 200, response.text
    template_id = response.json()["id"]

    # only one default per kind
    deploy = await F.get_template_by_name(db_session, "deploy")
    assert deploy is not None
    await db_session.refresh(deploy)
    assert not deploy.is_default

    response = await client.post(f"{API}/flow", json=body)
    assert response.status_code == 409

    bad = body | {"name": "bad", "steps": [{"id": "a", "parameters": {"work": "BYE"}}]}
    response = await client.post(f"{API}/flow", json=bad)
    assert response.status_code == 422

    dup = body | {"name": "dup", "steps": body["steps"][:1] * 2}
    response = await client.post(f"{API}/flow", json=dup)
    assert response.status_code == 422

    response = await client.put(
        f"{API}/flow/{template_id}", json=body | {"is_default": False}
    )
    assert response.status_code == 200

    response = await client.delete(f"{API}/flow/{template_id}")
    assert response.status_code == 200
    response = await client.get(f"{API}/flow/{template_id}")
    assert response.status_code == 404

    # restore the seeded default
    deploy.is_default = True
    await db_session.commit()


async def test_template_api_needs_auth(create_client: AsyncClient) -> None:
    # create_client carries the admin token of the client fixture -> fresh client
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as no_auth:
        response = await no_auth.get(f"{API}/flow")
    assert response.status_code == 401


async def test_build_run_steps_validation() -> None:
    steps = [{"id": "x", "parameters": {"work": "DEFAULT_CONFIG"}, "user_input": []}]
    with pytest.raises(WrongValueError):
        F.build_run_steps(steps)
    with pytest.raises(WrongValueError):
        F.build_run_steps(steps, inputs={"unknown": {}})

    # old PATCH /work/{work}: no validation
    assert F.build_run_steps(steps, validate=False)[0]["status"] == "PENDING"

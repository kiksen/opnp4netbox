"""
Tests for the work INSTALL_REMOVE_INACTIVE: fixed command 'install remove inactive'
with a dialogue for the question "Do you want to remove the above files? [y/n]".
"""

import xml.etree.ElementTree as ET

import pytest
import xmltodict
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from opnp4nb import constants as C
from opnp4nb.config import config
from opnp4nb.crud import flow as crud_flow
from opnp4nb.helper.install_remove import (
    has_prompt,
    install_succeeded,
    nothing_to_clean,
    parse_deleted_files,
    parse_files_to_delete,
    refused_as_non_interactive,
)
from opnp4nb.models import database_models as D
from opnp4nb.models import flow_models as FM
from opnp4nb.models.pnp_models import PnpExecResponse
from opnp4nb.pnp.render_work_request import (
    INSTALL_REMOVE_INACTIVE_COMMAND,
    INSTALL_REMOVE_INACTIVE_DIALOGUES,
    INSTALL_REMOVE_INACTIVE_MAX_WAIT,
    jinja_templates,
)
from opnp4nb.pnp.work_response_handler import describe_install_remove_inactive

EXAMPLE_DATA = config.BASE_DIR / "example_data"
UDI = "PID:WS-C2960CX-8PC-L,VID:V04,SN:REMOVED_SECRET_28"  # from work-request.xml
NS = {"c": "urn:cisco:pnp:cli-exec"}

# real output of a C9200CX (IOS-XE 17.18.4), shortened
OUTPUT_WITH_PROMPT = """
install_remove: START Sun Nov 22 17:31:38 CET 2026
install_remove: Removing IMG
Cleaning /flash
  Scanning boot directory for packages ... done.
  Preparing packages list to delete ...
    [R0]: /flash/packages.conf File is in use, will not delete.
    [R0]: /flash/cat9k_lite-webui.17.18.04.SPA.pkg File is in use, will not delete.

The following files will be deleted:
    [R0]: /flash/cat9k_lite_iosxe.17.15.06.SPA.conf
    [R0]: /flash/cat9k_lite-rpbase.17.15.06.SPA.pkg
    [R0]: /flash/cat9k_lite-rpboot.17.15.06.SPA.pkg
    [R0]: /flash/cat9k_lite-srdriver.17.15.06.SPA.pkg
    [R0]: /flash/cat9k_lite-webui.17.15.06.SPA.pkg

Do you want to remove the above files? [y/n]"""

OUTPUT_AFTER_REPLY = """
Deleting file /flash/cat9k_lite_iosxe.17.15.06.SPA.conf ... done.
Deleting file /flash/cat9k_lite-rpbase.17.15.06.SPA.pkg ... done.
Deleting file /flash/cat9k_lite-rpboot.17.15.06.SPA.pkg ... done.
Deleting file /flash/cat9k_lite-srdriver.17.15.06.SPA.pkg ... done.
Deleting file /flash/cat9k_lite-webui.17.15.06.SPA.pkg ... done.
Deleting /flash/.images/17.15.06.0.770.1784691921 ... done.
SUCCESS: Files deleted.

--- Starting Post_Remove_Cleanup ---
Finished Post_Remove_Cleanup
SUCCESS: install_remove Sun Nov 22 17:32:33 CET 2026"""

# nothing to remove: no question, but "SUCCESS: Files deleted." is printed as well
OUTPUT_NOTHING_TO_CLEAN = """
install_remove: START Sun Nov 22 17:32:37 CET 2026
Cleaning /flash
    [R0]: /flash/packages.conf File is in use, will not delete.

SUCCESS: No extra package or provisioning files found on media. Nothing to clean.
SUCCESS: Files deleted.

--- Starting Post_Remove_Cleanup ---
Finished Post_Remove_Cleanup
SUCCESS: install_remove Sun Nov 22 17:32:37 CET 2026"""


def _response_xml(*entries: tuple[str, str]) -> str:
    logs = "".join(
        f"<dialogueLog><sent>{sent}</sent><received><text>{text}</text></received></dialogueLog>"
        for sent, text in entries
    )
    return f"""<?xml version='1.0' encoding='UTF-8'?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="{UDI}">
  <response xmlns="urn:cisco:pnp:cli-exec" correlator="corr-1" success="1">
    <execLog>{logs}</execLog>
  </response>
</pnp>
"""


def _parse(xml: str) -> PnpExecResponse:
    return PnpExecResponse.model_validate(xmltodict.parse(xml))


def test_parse_files_to_delete_skips_files_in_use() -> None:
    files = parse_files_to_delete(OUTPUT_WITH_PROMPT)

    assert len(files) == 5
    assert "/flash/cat9k_lite_iosxe.17.15.06.SPA.conf" in files
    assert "/flash/packages.conf" not in files
    assert has_prompt(OUTPUT_WITH_PROMPT)


def test_parse_files_to_delete_without_block() -> None:
    assert parse_files_to_delete("Nothing to clean up") == []
    assert not has_prompt("Nothing to clean up")


def test_template_renders_command_and_dialogue() -> None:
    xml = jinja_templates.get_template("exec.xml").render(
        udi=UDI,
        correlator="c1",
        command=INSTALL_REMOVE_INACTIVE_COMMAND,
        dialogues=[
            {
                "expect": "remove the above files",
                "match": "embedded",
                "case_sensitive": False,
                "reply": "y",
            }
        ],
        max_wait="PT360S",
    )

    root = ET.fromstring(xml)
    exec_cli = root.find(".//c:execCLI", NS)
    expect = root.find(".//c:dialogue/c:expect", NS)

    assert exec_cli is not None and expect is not None
    assert exec_cli.get("maxWait") == "PT360S"
    assert root.find(".//c:cmd", NS).text == "install remove inactive"
    assert expect.get("match") == "embedded"
    assert expect.get("caseSensitive") == "false"
    assert expect.text == "remove the above files"
    assert root.find(".//c:dialogue/c:reply", NS).text == "y"


def test_work_uses_the_fixed_command_dialogue_and_limit() -> None:
    assert INSTALL_REMOVE_INACTIVE_COMMAND == "install remove inactive"
    assert INSTALL_REMOVE_INACTIVE_MAX_WAIT == "PT120S"
    # without the dialogue the device refuses the command
    assert len(INSTALL_REMOVE_INACTIVE_DIALOGUES) == 1
    assert INSTALL_REMOVE_INACTIVE_DIALOGUES[0]["expect"] == "[y/n]"
    assert INSTALL_REMOVE_INACTIVE_DIALOGUES[0]["reply"] == "y"


def test_template_without_dialogue_is_unchanged() -> None:
    xml = jinja_templates.get_template("exec.xml").render(
        udi=UDI, correlator="c1", command="show version"
    )

    root = ET.fromstring(xml)
    assert root.find(".//c:execCLI", NS).get("maxWait") == "PT30S"
    assert root.find(".//c:dialogue", NS) is None


def test_response_with_one_entry() -> None:
    response = _parse(_response_xml(("show version", "Cisco IOS XE")))

    assert response.exec_send == "show version"
    assert response.received_text == "Cisco IOS XE"
    assert len(response.dialogue_log) == 1


def test_response_with_dialogue_entries() -> None:
    response = _parse(
        _response_xml(
            ("install remove inactive", OUTPUT_WITH_PROMPT),
            ("y", OUTPUT_AFTER_REPLY),
        )
    )

    assert response.exec_send == "install remove inactive"
    assert len(response.dialogue_log) == 2
    assert response.dialogue_log[1].sent == "y"
    assert "Do you want to remove" in response.received_text
    assert "SUCCESS: install_remove" in response.received_text


def test_response_without_entries() -> None:
    response = _parse(_response_xml())

    assert response.exec_send == ""
    assert response.received_text == ""


def test_parse_deleted_files() -> None:
    assert len(parse_deleted_files(OUTPUT_AFTER_REPLY)) == 5
    assert install_succeeded(OUTPUT_AFTER_REPLY)
    # "SUCCESS: Files deleted." is no proof that something was deleted
    assert parse_deleted_files(OUTPUT_NOTHING_TO_CLEAN) == []
    assert nothing_to_clean(OUTPUT_NOTHING_TO_CLEAN)
    assert not nothing_to_clean(OUTPUT_WITH_PROMPT)


# real answer of the device to the request without a dialogue (success="1"!)
OUTPUT_NON_INTERACTIVE = (
    "% Interactive command cannot execute in non-interactive context"
)


def test_message_refused_without_dialogue() -> None:
    response = _parse(
        _response_xml(("install remove inactive", OUTPUT_NON_INTERACTIVE))
    )

    assert refused_as_non_interactive(OUTPUT_NON_INTERACTIVE)
    assert "needs the dialogue" in describe_install_remove_inactive(response)


def test_message_nothing_to_clean() -> None:
    response = _parse(
        _response_xml(("install remove inactive", OUTPUT_NOTHING_TO_CLEAN))
    )

    assert "no inactive files" in describe_install_remove_inactive(response)


def test_message_unexpected_output() -> None:
    response = _parse(_response_xml(("install remove inactive", "% Invalid input")))

    assert "did not ask" in describe_install_remove_inactive(response)


def test_message_with_answered_prompt() -> None:
    response = _parse(
        _response_xml(
            ("install remove inactive", OUTPUT_WITH_PROMPT),
            ("y", OUTPUT_AFTER_REPLY),
        )
    )

    assert "removed 5 inactive file(s)" in describe_install_remove_inactive(response)


def test_message_without_success_line() -> None:
    response = _parse(
        _response_xml(
            ("install remove inactive", OUTPUT_WITH_PROMPT),
            ("y", "Deleting file /flash/a.pkg ... done."),
        )
    )

    message = describe_install_remove_inactive(response)
    assert "deleted 1" in message and "did not report success" in message


def test_message_with_unanswered_prompt() -> None:
    response = _parse(_response_xml(("install remove inactive", OUTPUT_WITH_PROMPT)))

    assert "was not answered" in describe_install_remove_inactive(response)


def test_flow_is_in_the_software_group() -> None:
    flow = FM.FLOWS[FM.FlowName.INSTALL_REMOVE_INACTIVE]

    assert flow.steps == (C.PnpWork.INSTALL_REMOVE_INACTIVE,)
    assert flow.group == FM.FlowGroup.IMAGE
    assert flow.min_role == C.UserRoles.Updater


@pytest.fixture
async def device_with_flow(db_session: AsyncSession):
    device = D.Device(
        udi=UDI,
        serial_number="REMOVED_SECRET_28",
        model_type="WS-C2960CX-8PC-L",
        hostname="remove-inactive",
        ip_address="10.0.0.9",
        exists_in_netbox=True,
    )
    db_session.add(device)
    await db_session.commit()
    await crud_flow.set_device_flow(
        db_session, device, FM.FlowName.INSTALL_REMOVE_INACTIVE
    )

    yield device

    await db_session.delete(device)
    await db_session.commit()


@pytest.mark.asyncio(loop_scope="session")
async def test_work_request_and_response(
    create_client: AsyncClient, db_session: AsyncSession, device_with_flow: D.Device
) -> None:
    request_xml = (EXAMPLE_DATA / "work-request.xml").read_text()
    sent = await create_client.post("/pnp/WORK-REQUEST", content=request_xml)

    assert sent.status_code == 200
    assert device_with_flow.work == C.PnpWork.INSTALL_REMOVE_INACTIVE
    assert "<cmd>install remove inactive</cmd>" in sent.text
    assert 'maxWait="PT120S"' in sent.text
    assert ">[y/n]</expect>" in sent.text
    assert "<reply>y</reply>" in sent.text

    answer = await create_client.post(
        "/pnp/WORK-RESPONSE",
        content=_response_xml(
            ("install remove inactive", OUTPUT_WITH_PROMPT),
            ("y", OUTPUT_AFTER_REPLY),
        ),
    )

    assert answer.status_code == 200
    logs = (
        (
            await db_session.execute(
                select(D.DeviceLog).where(D.DeviceLog.device_id == device_with_flow.id)
            )
        )
        .scalars()
        .all()
    )
    assert any("removed 5 inactive file(s)" in log.message for log in logs)

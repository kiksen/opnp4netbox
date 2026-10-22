from opnp4nb.config import config
from opnp4nb.helper import files
from opnp4nb.helper.files import SERVER_START, dump_xml_to_file

UDI = "PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20"

REQUEST = f'<pnp xmlns="urn:cisco:pnp" version="1.0" udi="{UDI}" sid="s1"><info xmlns="urn:cisco:pnp:work-info" correlator="c1"><deviceId><udi>{UDI}</udi></deviceId></info></pnp>'

ANSWER = f"""<?xml version="1.0" encoding="UTF-8"?>
<pnp xmlns="urn:cisco:pnp" version="1.0" udi="{UDI}">
    <info xmlns="urn:cisco:pnp:work-info" correlator="c1">
        <workInfo>
            <bye/>
        </workInfo>
    </info>
</pnp>
"""


def test_dump_conversation_in_one_file(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "XML_PATH", tmp_path)
    monkeypatch.setattr(config, "XML_DUMP", True)

    dump_xml_to_file(REQUEST, "receive", "WORK-REQUEST")
    dump_xml_to_file(ANSWER, "send")

    dumps = list(tmp_path.rglob("*.xml"))
    assert dumps == [tmp_path / "REMOVED_SECRET_20" / f"{SERVER_START}.xml"]

    text = dumps[0].read_text()
    assert text.index("receive <<<-  WORK-REQUEST ====") < text.index("->>> send ====")
    # pretty printed, received indented, sent not
    receive, send = text.split("->>> send ====")
    assert '\n    <pnp xmlns="urn:cisco:pnp"' in receive
    assert "\n      <info " in receive
    assert '\n<pnp xmlns="urn:cisco:pnp"' in send
    assert "\n      <bye/>" in send


def test_dump_disabled(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "XML_PATH", tmp_path)
    monkeypatch.setattr(config, "XML_DUMP", False)

    dump_xml_to_file(REQUEST, "receive")
    assert list(tmp_path.iterdir()) == []

    dump_xml_to_file(REQUEST, "receive", force=True)
    assert (tmp_path / "REMOVED_SECRET_20" / f"{SERVER_START}.xml").is_file()


def test_dump_broken_xml(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "XML_PATH", tmp_path)

    dump_xml_to_file("<pnp udi=", "receive", force=True)
    assert "<pnp udi=" in (tmp_path / "unknown" / f"{SERVER_START}.xml").read_text()


def test_directory_list_recursive(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "XML_PATH", tmp_path)
    dump_xml_to_file(REQUEST, "receive", force=True)

    entries = files.get_log_directory_list(tmp_path, suffix=".xml", recursive=True)
    assert [e.filename for e in entries] == [f"REMOVED_SECRET_20/{SERVER_START}.xml"]

import json

from opnp4nb.config import config
from opnp4nb.models.pnp_models import PnpDeviceInfoResponse

EXAMPLE_DATA = config.BASE_DIR / "example_data"


def test_device_info_contains_profile_server() -> None:
    data = json.loads(
        (EXAMPLE_DATA / "response-dev-info-C2960cx-two-profiles.json").read_text()
    )
    info = PnpDeviceInfoResponse.model_validate(data).device_info

    assert [p["profile_name"] for p in info["profile_info"]] == ["laptop", "trest"]
    for p in info["profile_info"]:
        assert p["protocol"] == "http"
        assert p["server_address"] == "192.168.178.70"
        assert p["port"] == 8000
    assert "stack_info" in info and "this_profile" in info

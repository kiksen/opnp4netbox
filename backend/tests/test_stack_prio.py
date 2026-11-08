from netboxcustom.models import VcMember, VirtualChassis

from opnp4nb.helper.stack_prio import plan_stack_prio
from opnp4nb.models.pnp_models import PnpStackMember


def _real(slot: int, serial: str, priority: int) -> PnpStackMember:
    return PnpStackMember(
        slot=slot, priority=priority, udi=f"PID:WS-C2960CX-8PC-L,VID:V04,SN:{serial}"
    )


def _vc(*members: tuple[int, str, int | None]) -> VirtualChassis:
    return VirtualChassis(
        id=1,
        name="vc",
        members=[
            VcMember(
                id=i,
                name=f"sw{i}",
                vc_position=pos,
                vc_priority=prio,
                device={"serial": serial},
            )
            for i, (pos, serial, prio) in enumerate(members)
        ],
    )


def test_matching_stack_needs_nothing():
    plan = plan_stack_prio(
        [_real(1, "AAA", 15), _real(2, "BBB", 14)],
        _vc((1, "AAA", 15), (2, "BBB", 14)),
    )
    assert plan.problem == "" and plan.changes == []


def test_priority_differs():
    plan = plan_stack_prio(
        [_real(1, "AAA", 1), _real(2, "BBB", 1)],
        _vc((1, "AAA", 15), (2, "BBB", 14)),
    )
    assert [(c.switch, c.current, c.target) for c in plan.changes] == [
        (1, 1, 15),
        (2, 1, 14),
    ]
    assert [c.command for c in plan.changes] == [
        "switch 1 priority 15",
        "switch 2 priority 14",
    ]


def test_swapped_numbers_priority_follows_serial():
    plan = plan_stack_prio(
        [_real(1, "BBB", 14), _real(2, "AAA", 1)],
        _vc((1, "AAA", 15), (2, "BBB", 14)),
    )
    assert plan.problem == ""
    assert [(c.switch, c.current, c.target) for c in plan.changes] == [(2, 1, 15)]


def test_numbers_do_not_fit_changes_nothing():
    plan = plan_stack_prio(
        [_real(1, "AAA", 1), _real(2, "BBB", 1)],
        _vc((3, "AAA", 15), (4, "BBB", 14)),
    )
    assert plan.problem and plan.changes == []


def test_unknown_serial_or_missing_priority():
    assert plan_stack_prio([_real(1, "XXX", 1)], _vc((1, "AAA", 15))).problem
    assert plan_stack_prio([_real(1, "AAA", 1)], _vc((1, "AAA", None))).problem


def test_is_stack():
    from opnp4nb.models.pnp_models import PnpStackInfo

    assert not PnpStackInfo(stackable=False).is_stack
    assert not PnpStackInfo(stackable=True, stackedCount=1).is_stack
    assert PnpStackInfo(stackable=True, stackedCount=2).is_stack


def test_device_is_stack_from_deviceinfo():
    from opnp4nb.models.database_models import Device

    stack = {"stackable": True, "stacked_count": 2, "stack": []}
    assert Device(deviceinfo={"stack_info": stack}).is_stack
    assert not Device(deviceinfo={"stack_info": {"stackable": False}}).is_stack
    assert not Device(deviceinfo=None).is_stack


def test_stack_prio_flow_needs_stack():
    from opnp4nb.models import flow_models as FM

    assert FM.FLOWS[FM.FlowName.STACK_PRIO].needs_stack
    assert not FM.FLOWS[FM.FlowName.SHOW_LOG].needs_stack


class _FakeNb:
    def __init__(self, vc: VirtualChassis | None):
        self.vc = vc

    async def device_exists(self, serial: str):
        return {"id": 7} if self.vc else None

    async def get_vc_members(self, device_id: int) -> VirtualChassis:
        assert self.vc is not None
        return self.vc


def _device(count: int = 2):
    from opnp4nb.models.database_models import Device

    stack = {
        "stackable": True,
        "stacked_count": count,
        "stack": [
            {
                "slot": 1,
                "priority": 1,
                "udi": "PID:X,VID:V04,SN:AAA",
            },
            {
                "slot": 2,
                "priority": 14,
                "udi": "PID:X,VID:V04,SN:BBB",
            },
        ][:count],
    }
    return Device(serial_number="AAA", deviceinfo={"stack_info": stack})


async def test_preview_shows_current_target_command():
    from opnp4nb.crud.device import preview_stack_prio

    nb = _FakeNb(_vc((1, "AAA", 15), (2, "BBB", 14)))
    preview = await preview_stack_prio(_device(), nb)  # type: ignore[arg-type]
    assert preview.problem == ""
    assert [(c.switch, c.current, c.target, c.command) for c in preview.changes] == [
        (1, 1, 15, "switch 1 priority 15")
    ]


async def test_preview_errors():
    import pytest

    from opnp4nb.crud.device import preview_stack_prio
    from opnp4nb.exceptions import NotFoundError, WrongValueError

    with pytest.raises(WrongValueError):
        await preview_stack_prio(_device(1), _FakeNb(None))  # type: ignore[arg-type]
    with pytest.raises(NotFoundError):
        await preview_stack_prio(_device(), _FakeNb(None))  # type: ignore[arg-type]

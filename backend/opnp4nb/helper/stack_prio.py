from dataclasses import dataclass, field

from netboxcustom.models import VirtualChassis

from ..models.pnp_models import PnpStackMember


def stack_prio_command(switch: int, priority: int) -> str:
    """The cli command that sets the priority of a switch in a stack."""
    return f"switch {switch} priority {priority}"


@dataclass
class StackPrioChange:
    switch: int
    current: int  # priority on the real stack
    target: int  # priority in netbox

    @property
    def command(self) -> str:
        return stack_prio_command(self.switch, self.target)


@dataclass
class StackPrioPlan:
    # priorities to set on the real stack
    changes: list[StackPrioChange] = field(default_factory=list[StackPrioChange])
    # a problem means: the stack does not match netbox, nothing must be changed
    problem: str = ""


def plan_stack_prio(stack: list[PnpStackMember], vc: VirtualChassis) -> StackPrioPlan:
    """
    Compare the real stack (stack-info of the device) with the virtual chassis in netbox.

    The members are matched by serial. The switch numbers of the real stack must be
    exactly the vc positions in netbox (1/x/x -> position 1). Swapped numbers are fine,
    the priority follows the serial. Does the numbering not fit at all (e.g. the real
    stack has switch 1 and 2, netbox has 3), nothing is changed and `problem` is set.

    Returns the switches whose priority differs from netbox (current -> target).
    """
    nb_by_serial = {
        str(m.device.get("serial", "")).lower(): m for m in vc.members if m.device
    }

    real_slots = {m.slot for m in stack}
    nb_positions = {m.vc_position for m in vc.members}
    if real_slots != nb_positions:
        return StackPrioPlan(
            problem=(
                f"Switch numbers {sorted(real_slots)} of the stack do not match the "
                f"vc positions {sorted(p for p in nb_positions if p is not None)} in netbox"
            )
        )

    plan = StackPrioPlan()
    for member in stack:
        nb_member = nb_by_serial.get(member.serial.lower())
        if nb_member is None:
            return StackPrioPlan(
                problem=f"Serial {member.serial} (switch {member.slot}) is not a member of vc '{vc.name}' in netbox"
            )
        if nb_member.vc_priority is None:
            return StackPrioPlan(
                problem=f"Serial {member.serial} has no vc priority in netbox"
            )
        if nb_member.vc_priority != member.priority:
            plan.changes.append(
                StackPrioChange(member.slot, member.priority, nb_member.vc_priority)
            )
    return plan

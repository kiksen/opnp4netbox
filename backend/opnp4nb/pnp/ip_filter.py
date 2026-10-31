import ipaddress
from typing import Any

from ..helper.logging_config import logger
from ..ports.inventory_port import InventoryPort

Network = ipaddress.IPv4Network | ipaddress.IPv6Network


class IpFilter:
    """
    Sender ip filter for /pnp/. Holds the prefixes loaded from the inventory once.

    Allowed = inside an include prefix and not inside an exclude prefix.
    Nothing loaded means nothing allowed (fail-closed).
    """

    def __init__(self) -> None:
        self.include: list[Network] = []
        self.exclude: list[Network] = []

    async def load(self, nb: InventoryPort, filters: list[dict[str, Any]]) -> None:
        """
        Run every api filter against the inventory. A filter with "exclude": true
        is subtracted from the union of all other filters.
        A failing filter is logged and skipped, an include filter that fails
        therefore only narrows the allowed networks.
        """
        include: list[Network] = []
        exclude: list[Network] = []

        for entry in filters:
            api_filter = {k: v for k, v in entry.items() if k != "exclude"}
            target = exclude if entry.get("exclude") else include
            try:
                prefixes = await nb.get_prefixes(api_filter)
            except Exception as e:
                logger.warning(f"IP filter: prefix lookup {api_filter} failed: {e}")
                continue
            for prefix in prefixes:
                try:
                    target.append(ipaddress.ip_network(prefix, strict=False))
                except ValueError:
                    logger.warning(f"IP filter: ignoring invalid prefix {prefix!r}")

        self.include = include
        self.exclude = exclude
        logger.info(
            f"IP filter loaded {len(include)} include and {len(exclude)} exclude prefixes"
        )

    def allows(self, ip: str | None) -> bool:
        if not ip:
            return False
        try:
            addr = ipaddress.ip_address(ip)
        except ValueError:
            return False
        if any(addr in net for net in self.exclude):
            return False
        return any(addr in net for net in self.include)

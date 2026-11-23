import ipaddress
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from ..helper.logging_config import logger
from ..models import pydantic_models as P
from ..ports.inventory_port import InventoryPort

Network = ipaddress.IPv4Network | ipaddress.IPv6Network


@dataclass
class FilterEntry:
    """One prefix of the filter, with the netbox data it was built from."""

    network: Network
    description: str = ""
    role: str | None = None
    vlan_vid: int | None = None
    vlan_name: str | None = None
    status: str | None = None
    tenant: str | None = None
    site: str | None = None
    source_filter: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_netbox(
        cls, prefix: dict[str, Any], network: Network, source_filter: dict[str, Any]
    ) -> "FilterEntry":
        # netbox sends null for unset relations, so every nested access is guarded
        role = prefix.get("role") or {}
        vlan = prefix.get("vlan") or {}
        status = prefix.get("status") or {}
        tenant = prefix.get("tenant") or {}
        # the scope can be a site, a region, a location, ... - only a site is shown
        scope = prefix.get("scope")
        site = (
            scope.get("slug")
            if prefix.get("scope_type") == "dcim.site" and isinstance(scope, dict)
            else None
        )
        return cls(
            network=network,
            description=prefix.get("description") or "",
            role=role.get("slug"),
            vlan_vid=vlan.get("vid"),
            vlan_name=vlan.get("name"),
            status=status.get("value"),
            tenant=tenant.get("slug"),
            site=site,
            source_filter=source_filter,
        )

    def to_model(self) -> P.PnpIpFilterNetwork:
        return P.PnpIpFilterNetwork(
            prefix=str(self.network),
            description=self.description,
            role=self.role,
            vlan_vid=self.vlan_vid,
            vlan_name=self.vlan_name,
            status=self.status,
            tenant=self.tenant,
            site=self.site,
            source_filter=self.source_filter,
        )


class IpFilter:
    """
    Sender ip filter for /pnp/. Holds the prefixes loaded from the inventory once.

    Allowed = inside an include prefix and not inside an exclude prefix.
    Nothing loaded means nothing allowed (fail-closed).
    """

    def __init__(self) -> None:
        self.include: list[FilterEntry] = []
        self.exclude: list[FilterEntry] = []
        self.loaded_at: datetime | None = None
        self.filters: list[dict[str, Any]] = []
        self.errors: list[P.SiteAssignmentError] = []

    @property
    def loaded(self) -> bool:
        return bool(self.include)

    async def load(self, nb: InventoryPort, filters: list[dict[str, Any]]) -> None:
        """
        Run every api filter against the inventory. A filter with "exclude": true
        is subtracted from the union of all other filters.
        A failing filter is logged and skipped, an include filter that fails
        therefore only narrows the allowed networks.
        """
        include: list[FilterEntry] = []
        exclude: list[FilterEntry] = []
        errors: list[P.SiteAssignmentError] = []

        for entry in filters:
            api_filter = {k: v for k, v in entry.items() if k != "exclude"}
            target = exclude if entry.get("exclude") else include
            try:
                prefixes = await nb.get_prefixes(api_filter)
            except Exception as e:
                logger.warning(f"IP filter: prefix lookup {api_filter} failed: {e}")
                errors.append(
                    P.SiteAssignmentError(
                        filter=api_filter, message=getattr(e, "message", str(e))
                    )
                )
                continue
            for prefix in prefixes:
                try:
                    network = ipaddress.ip_network(prefix["prefix"], strict=False)
                except KeyError, ValueError:
                    logger.warning(f"IP filter: ignoring invalid prefix {prefix!r}")
                    continue
                target.append(FilterEntry.from_netbox(prefix, network, api_filter))

        self.include = include
        self.exclude = exclude
        self.errors = errors
        self.filters = list(filters)
        self.loaded_at = datetime.now(timezone.utc)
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
        if any(addr in e.network for e in self.exclude):
            return False
        return any(addr in e.network for e in self.include)

    def to_model(self, enabled: bool) -> P.PnpIpFilter:
        return P.PnpIpFilter(
            filter_enabled=enabled,
            loaded=self.loaded,
            loaded_at=self.loaded_at,
            filters=self.filters,
            include=[e.to_model() for e in self.include],
            exclude=[e.to_model() for e in self.exclude],
        )

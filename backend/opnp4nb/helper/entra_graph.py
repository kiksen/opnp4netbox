"""
Read Entra groups and their members from Microsoft Graph (application permissions).

Needs ENTRA__SECRET and the Graph permissions Group.Read.All and GroupMember.Read.All.
"""

import time
from uuid import UUID

import httpx

from ..config import config
from ..exceptions import NotFoundError, UnreachbleError, WrongValueError
from ..helper.logging_config import logger
from ..messages import MSG
from ..models import pydantic_models as P

# the Graph token is valid for about an hour, we keep it until shortly before it expires
_token: str = ""
_token_expires_at: float = 0


async def get_graph_token(client: httpx.AsyncClient) -> str:
    global _token, _token_expires_at

    if _token and time.time() < _token_expires_at:
        return _token

    if not config.ENTRA.SECRET:
        raise WrongValueError(MSG.ENTRA.NO_SECRET)

    try:
        response = await client.post(
            config.ENTRA.TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": config.ENTRA.APP_ID,
                "client_secret": config.ENTRA.SECRET,
                "scope": "https://graph.microsoft.com/.default",
            },
        )
        response.raise_for_status()
    except httpx.HTTPError as e:
        raise UnreachbleError(MSG.ENTRA.TOKEN_FAILED.format(error=e))

    body = response.json()
    _token = body["access_token"]
    _token_expires_at = time.time() + body["expires_in"] - 60
    return _token


async def graph_get(
    client: httpx.AsyncClient, url: str, params: dict | None = None
) -> dict:
    token = await get_graph_token(client)

    try:
        response = await client.get(
            url,
            params=params,
            headers={
                "Authorization": f"Bearer {token}",
                "ConsistencyLevel": "eventual",
            },
        )
        response.raise_for_status()
    except httpx.HTTPError as e:
        raise UnreachbleError(MSG.ENTRA.GRAPH_FAILED.format(error=e))

    return response.json()


async def get_group(client: httpx.AsyncClient, name: str) -> P.EntraGroup:
    escaped_name = name.replace("'", "''")
    body = await graph_get(
        client,
        f"{config.ENTRA.GRAPH_URL}/groups",
        params={
            "$filter": f"displayName eq '{escaped_name}'",
            "$select": "id,displayName",
        },
    )

    if not body["value"]:
        raise NotFoundError(MSG.ENTRA.GROUP_NOT_FOUND.format(group=name))

    return P.EntraGroup(id=body["value"][0]["id"], name=body["value"][0]["displayName"])


async def get_group_members(client: httpx.AsyncClient, group_id: UUID) -> list[dict]:
    """
    Members including members of nested groups. Follows the paging of Graph.
    """
    url = f"{config.ENTRA.GRAPH_URL}/groups/{group_id}/transitiveMembers/microsoft.graph.user"
    params = {"$select": "id,displayName,userPrincipalName,mail"}

    members = []
    while url:
        body = await graph_get(client, url, params)
        members += body["value"]
        # nextLink already contains all query parameters
        url = body.get("@odata.nextLink")
        params = None

    return members


async def list_entra_groups() -> list[P.EntraGroup]:
    async with httpx.AsyncClient() as client:
        return [await get_group(client, name) for name in config.ENTRA.GROUPS]


async def list_entra_users(
    existing_oids: set[UUID], group_name: str | None = None
) -> list[P.EntraUser]:
    """
    Users of all configured groups (or only of group_name), one entry per user.
    * if the set is empty all users are already_added = False
    * if they are in the set they are set already_added = True
    * if no group_name is passed all users from all groups configured in config.entra.groups are loaded.
    """
    if group_name and group_name not in config.ENTRA.GROUPS:
        raise WrongValueError(MSG.ENTRA.GROUP_NOT_CONFIGURED.format(group=group_name))

    group_names = [group_name] if group_name else config.ENTRA.GROUPS
    users: dict[str, P.EntraUser] = {}

    async with httpx.AsyncClient() as client:
        for name in group_names:
            group = await get_group(client, name)

            for member in await get_group_members(client, group.id):
                if member["id"] not in users:
                    name = member.get("displayName")
                    username = member.get("userPrincipalName")
                    if not name or not username:
                        # Graph returns only the id of a user if the app has no
                        # permission to read the user properties.
                        logger.warning(
                            MSG.ENTRA.MEMBER_PROPERTIES_MISSING, member["id"]
                        )
                    users[member["id"]] = P.EntraUser(
                        oid=member["id"],
                        name=name or member.get("mail") or member["id"],
                        preferred_username=username
                        or member.get("mail")
                        or member["id"],
                        mail=member.get("mail"),
                        groups=[],
                        already_added=UUID(member["id"]) in existing_oids,
                    )
                users[member["id"]].groups.append(group.name)

    return list(users.values())


async def get_entra_user(oid: UUID) -> P.EntraUser:
    """
    The user from the configured groups. Raises NotFoundError if the user is in none of them.
    """
    for entra_user in await list_entra_users(set()):
        if entra_user.oid == oid:
            return entra_user

    raise NotFoundError(MSG.ENTRA.USER_NOT_IN_GROUPS.format(oid=oid))

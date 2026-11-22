class MSG:
    """
    Examples
    ● Einfache statische Nachricht
    raise NotFoundError(MSG.AUTH.BEARER_NOT_FOUND)
    # Mit .format() für Parameter
    raise NotFoundError(MSG.DEVICE.NOT_FOUND_BY_UDI.format(udi=udi_str))
    raise ChangeError(MSG.DEVICE.WORK_IN_PROGRESS.format(work=device.work, status=device.work_status))
    logger.info(MSG.PNP.SITE_FOUND.format(site_slug=site_slug, serial=ctx.device.serial_number, hostname=ctx.device.hostname))
    logger.warning(MSG.PNP.NO_SITE_SLUG)
    raise AlreadyExistsError(MSG.USER.ALREADY_EXISTS.format(username=new_user.preferred_username))
    print(MSG.USER.SITE_ADDED.format(site=site.name, username=user.preferred_username))
    logger.info(MSG.LOGIN.LOGGED_IN.format(username=login_user.preferred_username))
    """

    class PNP:
        # routers/pnp.py
        WORK_REQUEST = "{device} picks up {work}"
        DEVICE_NOT_FOUND = "PNP Response [{urn}] {serial} not found in database! This should not happend!"
        RESPONSE_INFO = (
            "PNP Response: [{urn}|{result}] {hostname} {model} {serial} {ip}"
        )

        # helper/netbox.py
        SERIAL_LOOKUP_ERROR = "Lookup error for serial {serial}! {error}"
        SERIAL_NOT_FOUND_CREATE = (
            "Serial {serial} not found in netbox. Try to create device!"
        )
        CREATED_IN_NETBOX = "PNP Response: 'not exits_in_netbox' created in netbox: {hostname} {model} {serial} {ip}"
        ERROR_CREATING_DEVICE = (
            "PNP Response: [{serial}] error creating device in netbox {error}"
        )
        SITE_FOUND = "Site {site_slug} found by network {subnet}"
        LOOKUP_ERROR = (
            "PNP Error when looking up site {message} Serial:{serial} IP:{ip}."
        )

        NETBOX_ACCESS_ERROR = "Error when accessing netbox {error} for device {hostname} / {serial}, try to assign it to {default_site_slug}"
        NO_SITE_SLUG = (
            "PNP Request: no site_slug nor config.NETBOX.DEFAULT_SITE_SLUG found!"
        )
        SITE_SLUG_FALLBACK = "Site_slug could not be found via IP address. Setting {default_site_slug} as default slug!"
        ASSIGNING_SITE = "Assinging {serial} to {site_slug}"
        NO_SITE_CONFIGURED = "(workrequest) No site_slug found via netbox and no NETBOX.DEFAULT_SITE_SLUG configured."

        CONFIG_UPGRADE_SUCCESS = "Config upgrade was successfull! {message}"
        FAULT = "Something went very wrong! {fault_code} {fault_string} {details}"
        DEFAULT_CONFIG = "Sending default config - The device meets all the criteria for the default configuration to be sent."
        NO_DEFAULT_CONFIG_CONFIGURED = "Default config not send: device meets all the criteria, but no AppConfig is marked as default (AppConfigs)."

    class AUTH:
        TOKEN_VALID = "Verified valid token ! {decoded_token}"
        JWT_ERROR = "JWT error [red]{error}"
        CREATING_ENTRA_USER = "[blue]Creating new etnra user[/blue] {username}"
        BEARER_NOT_FOUND = "Bearer token not found!"
        UNVERIFIED_HEADER = "unverified header -> JWT header validation {error}!"
        KEY_DOWNLOAD_ERROR = "Trying to download keys from {key_url} - {error}"
        ENTRA_V1_TOKEN = (
            "Received an Entra v1 token (issuer {iss}), but only v2 tokens are "
            "accepted. Set accessTokenAcceptedVersion to 2 in the manifest of the "
            "app registration and sign in again."
        )
        TOKEN_EXPIRED = (
            "The token has expired (exp {exp}). Sign in again. If this happens right "
            "after signing in, check the clock of the server."
        )
        TOKEN_NOT_YET_VALID = (
            "The token is not valid yet (nbf {nbf}). Check the clock of the server."
        )
        TOKEN_AUDIENCE = (
            "Wrong token audience: the token has aud {aud}, expected {expected}. "
            "Check ENTRA__APP_ID (Entra) or LOCAL_TOKEN__AUDIENCE (local) and the "
            "scope used by the frontend."
        )
        TOKEN_ISSUER = (
            "Wrong token issuer: the token has iss {iss}, expected {expected}. "
            "Check ENTRA__TENANT_ID (Entra) or LOCAL_TOKEN__ISS_LOCAL (local)."
        )
        TOKEN_SIGNATURE = (
            "The token signature is invalid. Check ENTRA__TENANT_ID and ENTRA__APP_ID "
            "(Entra) or LOCAL_TOKEN__SECRET (local, all workers need the same secret)."
        )
        TOKEN_CLAIM_REQUIRED = "The token has no {claim} claim."
        ENTRA_NO_SCOPE = (
            "The Entra token has neither scp nor roles (scp={scp}), it is probably "
            "an ID token or was issued for another API. Expected the scope {scope}."
        )
        AUTH_FAILED = "Authentication failed. Wrong JWT token!"
        CLAIMS_MISSING = (
            "The token (issuer {iss}) is missing required claims: {claims}. For Entra, add the "
            "optional claim preferred_username (and name) to the access token of "
            "the app registration (Token configuration)."
        )
        LOCAL_LOGIN_DISABLED = "Local login is disabled."
        LOCAL_SECRET_ERROR = "This should never happend! Change your local secret!"
        DEVICE_AUTH_OK = "Device auth verified (SUDI serial {serial})"
        DEVICE_AUTH_FAILED = "Device auth verification failed: {reason}"

    class DEVICE:
        # crud/device.py
        EXISTS_DEVICE = "Exists_device: {udi}"
        NOT_FOUND_UDI = "[exists_device] Device not found! '{udi}'"
        CREATE_DEVICE = "Lege neues Device an: {hostname} / {ip} / {udi}"
        UPDATE_DEVICE = "{message}Aktualisieres Device: {device} "
        UPDATING_SITE = "Device found! Updating site to {site}"
        NOT_FOUND_BY_UDI = "Device {udi} not found in database!"
        NOT_FOUND_BY_UUID = "device using {uuid} not found!"
        WORK_IN_PROGRESS = "Anther work is currently executed! {work}->{status}"
        DB_LOCKED = "Database locked!"
        PENDING_ROLLBACK = "PendingRollbackError: device was already gone. {udi}"

        # DeviceLog messages (crud/device.py)

        # routers/device.py
        DEBUG_HALLO = "Hallo"
        DELETED_BY_ID = "{username} deleted device {hostname}/{serial_number}"
        DEFAULT_SITE_SLUG_NOT_FOUND = "{site} not found! Fix this!"
        FIX_DEVICES_NONE = "No devices wihtout a site assigned found!"
        FIX_DEVICES_FIXED = "Fixed: {count} - {devices}"

    class FLOW:
        # crud/flow.py
        NOT_FOUND = "Unknown flow '{name}'. Available: {available}"
        IN_PROGRESS = "Device {serial} is still busy: {work}->{status}, flow {flow}: {flow_status}"
        SET = "Flow {flow} set for device {serial}"
        STARTED_BY_USER = "Flow {flow} started by {username}"
        RESET_BY_USER = "Flow removed by {username}, device resets to idle"
        STEP_NOT_IN_FLOW = "Parameters for {work} given, but flow {flow} has no such step. Steps: {steps}"
        CLEARED = "Flow removed from device {serial}"
        NOT_A_STACK = "Device {serial} is not a stack"
        NO_NETBOX_DEVICE = "Device {serial} is not in netbox"

    class SITE:
        CREATE = "Create Site "
        UPDATED = "updated {site}"
        ALREADY_EXISTS = "Site {slug} already exists!"
        NETBOX_UNREACHABLE = "Netbox not reachable!"
        NETBOX_REQUEST_FAILED = "Netbox request failed: {error}"

    class USER:
        # crud/user.py
        CREATED_NO_PERMISSIONS = "{user} created, but with no permissions. Hahaha!"
        ENTRA_RACE_RESOLVED = "User '{username}' was created by a parallel request!"
        SITE_ADDED = "Added {site} to user.sites of {username}"
        SITE_ALREADY_IN = "{site} already in user.sites"
        SITE_REMOVED = "Removed {site} from user.sites of {username}"
        SITE_NOT_ATTACHED_PRINT = "{site} was not attached to user!"
        ALREADY_EXISTS = "User '{username}' already exists!"
        LOGIN_FAILED = "Wrong user or password!"
        CANNOT_CHANGE_SELF = "Sorry, you can't change yourself!"
        CANNOT_DELETE_SELF = "Sorry, you can't delete yourself!"
        SITE_ALREADY_ATTACHED = "{site} was already attached to {username}!"
        SITE_WAS_NOT_ATTACHED = "{site} was not attached to {username}!"
        NOT_FOUND = "{username} not found!"
        PASSWORD_CHANGED = "Password of {username} was changed!"
        NOT_LOCAL = "{username} is not a local user!"
        # routers/login.py
        LOGGED_IN = "{username} logged in!"

    class ENTRA:
        # helper/entra_graph.py
        NO_SECRET = "ENTRA__SECRET is not set!"
        TOKEN_FAILED = "Could not get a Graph token from Entra: {error}"
        GRAPH_FAILED = "Graph request failed: {error}. Check the Graph permissions and the admin consent."
        GROUP_NOT_FOUND = "Entra group '{group}' not found!"
        USER_NOT_IN_GROUPS = "User {oid} is not a member of a group in ENTRA__GROUPS!"
        GROUP_NOT_CONFIGURED = "Group '{group}' is not in ENTRA__GROUPS!"
        MEMBER_PROPERTIES_MISSING = (
            "Graph returned no name or user name for the member %s. Grant the Graph "
            "application permission User.ReadBasic.All (with admin consent)."
        )

    class CONFIG:
        # crud/config_file.py
        NOT_FOUND_BY_ID = "Config with ID {id} not found!"
        ALREADY_EXISTS = "A config named '{name}' already exists!"
        TOO_LARGE = "Config is too large: {size} characters (max {max})."
        CREATED = "Created config '{name}'"
        UPDATED = "Updated config '{name}'"
        DELETED = "Config '{name}' was deleted!"
        # routers/config_file.py - system log
        LOG_CREATED = "created config '{name}'"
        LOG_UPDATED = "updated config '{name}'"
        LOG_SET_DEFAULT = "set config '{name}' as default"
        LOG_SET_DEFAULT_REPLACING = (
            "set config '{name}' as default (replacing '{previous}')"
        )
        LOG_UNSET_DEFAULT = "removed config '{name}' as default"
        LOG_DELETED = "deleted config '{name}'"
        # routers/download.py
        NO_CONFIG_ASSIGNED = "No config assigned to this work!"

    class MODEL_TYPE:
        # crud/model_type.py
        NOT_FOUND = "Model type '{name}' not found! Run the device type sync."
        NO_FIRMWARE = (
            "No firmware file known for model type '{name}'! Run the device type sync."
        )
        LOG_SYNCED = "synchronized {count} device types with netbox"

    class TRUSTED_CA:
        # crud/trusted_ca.py
        NOT_FOUND_BY_ID = "Trusted CA with ID {id} not found!"
        NO_CERTIFICATE = "No valid PEM certificate found!"
        NOT_A_CA = "Certificate '{subject}' is not a CA certificate!"
        EXPIRED = "Certificate '{subject}' is expired!"
        ALREADY_EXISTS = "The certificate(s) are already trusted!"
        DELETED = "Trusted CA '{name}' was deleted!"
        # routers/trusted_ca.py - system log
        LOG_CREATED = "added trusted CA '{name}'"
        LOG_DELETED = "deleted trusted CA '{name}'"

    class BASE:
        GET_SITES = "get_sites [{detail}]: {site}"
        GET_USER = "get_user [{detail}]: {user}"
        GET_USER_BY_ID = "get_user_byId [{detail}]: {user}"
        GET_DEVICE = "get_device [{detail}]: {device}"
        GET_BY_UDI = "Get by UDI {device}"
        GET_WORK = "Get work by work {work}"
        GET_ROLE = "Get role {role}"
        SITE_NOT_FOUND = "{slug} not found!"
        WRONG_GET_USER_TYPE = "Wrong GetUserType"
        USER_NOT_FOUND = "User '{where}' not found!"
        DEVICE_NOT_FOUND_BY_ID = "Device with ID {device_id} not found!"
        DEVICE_NOT_FOUND_BY_UDI = "Device {udi}"
        WORK_NOT_FOUND = "Work {work} not found"
        ROLE_NOT_FOUND = "Role {role} not found"
        PERMISSION_DENIED_ROLE = (
            "You need to be one of {roles} to {detail}. You are '{user_role}'"
        )
        PERMISSION_DENIED_SITE_SLUG = "User not authorized to crud site '{site_slug}'!"
        PERMISSION_DENIED_SITE = "User not authorized to crud site '{site}'!"
        PERMISSION_DENIED_FLOW = (
            "{username} may not start flow {flow}. Needs at least role {min_role}"
        )
        PERMISSION_DENIED_FLOW_SYSTEM = "Flow {flow} is started by the system only"

    class MODELS:
        CDP_DEBUG = "CDP {cdp}"
        UDI_MISSING = "UDI missing in PNP payload"
        INVALID_UDI = "Invalid UDI format: {udi}"

    class FILES:
        XML_DUMP = "XML Dump: {path}  {filename}"
        FILE_NOT_FOUND = "File {filename} not found"

    class APP:
        SERVICE_ERROR = "ServiceError exception handler: {exc}"
        NETBOX_ERROR = "NetboxCustomBase exception handler{exc}"
        UNHANDLED_ERROR = "Unhandled error: {exc}"

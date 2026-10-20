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
        ENTRA_V1_TOKEN = "You got an entra v1 token (graph api), but you need an v2 identity token or a local token!"
        AUTH_FAILED = "Authentication failed. Wrong JWT token!"
        LOCAL_SECRET_ERROR = "This should never happend! Change your local secret!"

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
        WORK_SET = (
            "User {username} sets {serial}/{model} from {before} to {work}/{status}"
        )

        # DeviceLog messages (crud/device.py)
        LOG_DEFAULT_CONFIG = "Device can now pick up default config!"
        LOG_NETBOX_CONFIG = "Device can pick up netbox rendered config"
        LOG_IMAGE = "Device can donwload image!"
        LOG_RELOAD = "Device can pick up reload job!"
        LOG_DEVICE_INFO = "Device can pick up device-info job!"
        LOG_EXECUTE = "Device can pick up execute command job!"
        LOG_TOPOLOGY = "Device can pick up topology job!"
        LOG_WRITE_MEM = "Device can pick up write memory job!"
        LOG_WRITE_ERASE = "Device can pick up write erase job!"
        LOG_CERT_INSTALL = "Device can pick up certificate install job!"
        LOG_CERT_REMOVE = "Device can pick up certificate remove job!"
        LOG_GET_RUNNING = "Device can pick up get running configuration job!"
        LOG_TOKEN_AUTH = "Device can pick up token auth job!"
        LOG_DEVICE_AUTH = "Device can pick up device auth job!"
        LOG_TERMINATE = "Device can pick up terminate job!"
        LOG_FILETRANSFER = "Device can pick up file transfer job!"

        # routers/device.py
        DEBUG_HALLO = "Hallo"
        DELETED_BY_ID = "{username} deleted device {hostname}/{serial_number}"
        DEFAULT_SITE_SLUG_NOT_FOUND = "{site} not found! Fix this!"
        FIX_DEVICES_NONE = "No devices wihtout a site assigned found!"
        FIX_DEVICES_FIXED = "Fixed: {count} - {devices}"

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
        LOG_SET_DEFAULT_REPLACING = "set config '{name}' as default (replacing '{previous}')"
        LOG_UNSET_DEFAULT = "removed config '{name}' as default"
        LOG_DELETED = "deleted config '{name}'"
        # routers/download.py
        NO_CONFIG_ASSIGNED = "No config assigned to this work!"

    class FLOW:
        # crud/flow.py
        TEMPLATE_NOT_FOUND = "Flow template with ID {id} not found!"
        TEMPLATE_ALREADY_EXISTS = "A flow template named '{name}' already exists!"
        NO_DEFAULT_TEMPLATE = "No default {kind} flow template configured!"
        NO_SINGLE_TEMPLATE = "No SINGLE flow template found for {work}!"
        RUN_NOT_FOUND = "No running flow found for device {device}!"
        RUN_IN_PROGRESS = "Flow '{name}' is running ({index}/{total}), abort it first!"
        STEP_IN_PROGRESS = "Device is working on {work}, try again later!"
        INVALID_INPUT_STEP = "Input for unknown step '{step}'!"
        INVALID_INPUT_FIELD = "Step '{step}': '{field}' can't be set, allowed: {allowed}"
        INVALID_STEP = "Step '{step}' has invalid parameters: {error}"
        NOT_CLAIMABLE = "Device can't be claimed in lifecycle state {state}, needs one of {states}"
        # DeviceLog
        LOG_STARTED = "Flow '{name}' started by {user} ({total} steps)"
        LOG_ABORTED = "Flow '{name}' aborted by {user} at step {index}/{total}"
        LOG_STEP_SENT = "Flow '{name}' step {index}/{total}: {work}"
        LOG_STEP_FAILED = "Flow '{name}' step {index}/{total} {work} failed: {result}"
        LOG_STEP_LOST = "No work-response for {work} received!"
        LOG_RELOADED = "Device came back after reload"
        LOG_STEPS_INSERTED = "Flow '{name}': {by} inserted {works}"
        LOG_DONE = "Flow '{name}' finished successfully"
        LOG_FAILED = "Flow '{name}' failed at step {index}/{total} ({work})"
        LOG_STATE = "Lifecycle state {before} -> {after}"
        LOG_CORRELATOR = "Response correlator '{got}' doesn't match '{expected}', flow not continued"
        LOG_AUTO_CLAIM = "Auto claim ({mode}): starting deploy flow"
        LOG_NO_AUTO_CLAIM = "Onboarding done, waiting for claim (AUTO_CLAIM={mode}, prepared_in_netbox={prepared})"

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
        PERMISSION_DENIED_WORK = "{username} doesn't have {work}. Only {allowed_works}"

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

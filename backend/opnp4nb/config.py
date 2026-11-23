# Most of this taken from Redowan Delowar's post on configurations with Pydantic
# https://rednafi.github.io/digressions/python/2020/06/03/python-configs.html
import logging
import sys
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, computed_field, field_validator
from pydantic_settings import BaseSettings
from rich.markup import escape
from sqlalchemy import URL, make_url
from sqlalchemy.exc import ArgumentError

from .helper.print import print as print

GLOBAL_BASE_DIR = Path(__file__).resolve().parent

# a configured local token secret shorter than this is rejected by the config check
MIN_LOCAL_SECRET_LENGTH = 32


def ensure_database_directory(url: URL) -> None:
    """
    Create the directory of the sqlite database file if it isn't there yet.
    This helps not to have a sparate database_dir variable or something else.
    Other dialects (postgres, mysql etc...) have no local file and are skipped.
    """
    if url.drivername.startswith("sqlite"):
        db_path = Path(str(url.database))

        if not db_path.exists():
            db_path.parent.mkdir(parents=True, exist_ok=True)
            print(f"Created database directory: {db_path.parent}")


def build_database_url(settings: Settings) -> URL:
    """
    Bild an sqlalchemy URL object out of our DB information.
    Works with all SQL Dialects:
    * sqlite:///opnp4nb-database.db
    * mysql+aiomysql://test:test@192.168.178.70/opnp4nb

    """
    if settings.DATABASE_DIALECT == "sqlite":
        return URL.create(
            drivername="sqlite+aiosqlite",
            database=f"{settings.DATABASE_NAME}.db",
        )

    driver_map = {
        "mysql": "mysql+aiomysql",
        "postgres": "postgresql+psycopg",
    }

    return URL.create(
        drivername=driver_map[settings.DATABASE_DIALECT],
        username=settings.DATABASE_USER,
        password=settings.DATABASE_PASSWORD,
        host=settings.DATABASE_HOST,
        port=int(settings.DATABASE_PORT) if settings.DATABASE_PORT else None,
        database=settings.DATABASE_NAME,
    )


def create_directories(config: Settings) -> None:
    """
    Make sure all pathes exist!
    """
    ensure_database_directory(config.DATABASE_URL)

    config.LOG.FILEPATH.mkdir(parents=True, exist_ok=True)
    config.STATIC_FILES_PATH.mkdir(parents=True, exist_ok=True)
    config.SPA_PATH.mkdir(parents=True, exist_ok=True)
    config.XML_PATH.mkdir(parents=True, exist_ok=True)


# Schemes the PnP image download on the device can actually deal with.
IMAGE_SERVER_SCHEMES = ("ftp", "tftp", "sftp", "scp", "http", "https")


def _check_internet_url(
    name: str, value: str, allowed_schemes: tuple[str, ...]
) -> list[str]:
    """Validate an internet URL independently of SQLAlchemy's URL parser."""
    if not value:
        return [f"{name} is empty."]

    try:
        parsed = urlparse(value)
        hostname = parsed.hostname
        # Accessing ``port`` makes urlparse reject malformed port values.
        parsed.port
    except (ValueError, AttributeError) as e:
        return [f"{name}: '{value}' is not a valid URL ({e})."]

    errors: list[str] = []

    scheme = parsed.scheme.lower()
    if scheme not in allowed_schemes:
        errors.append(
            f"{name}: scheme '{scheme}' is not supported - "
            f"use one of {', '.join(allowed_schemes)}."
        )

    if not hostname:
        errors.append(f"{name}: '{value}' has no host.")

    return errors


def _check_port(name: str, value: str | int | None) -> list[str]:
    if value is None or value == "":
        return [f"{name} is not set."]

    try:
        port = int(value)
    except TypeError, ValueError:
        return [f"{name}: '{value}' is not a number."]

    if not 1 <= port <= 65535:
        return [f"{name}: {port} is outside the valid port range 1-65535."]

    return []


def validate_config(settings: Settings) -> list[str]:
    """
    Check every parameter that would otherwise only blow up at runtime and return
    all problems at once, so the whole .env can be fixed in one go.

    Returns an empty list when the configuration is fine. Kept free of side
    effects (no exit, no print) so it stays usable from tests.
    """
    errors: list[str] = []

    # The trailing slash is enforced by the field validator on Settings.
    errors += _check_internet_url(
        "IMAGE_SERVER", settings.IMAGE_SERVER, IMAGE_SERVER_SCHEMES
    )

    errors += _check_internet_url(
        "ENDPOINT_URL", settings.ENDPOINT_URL, ("http", "https")
    )
    errors += _check_internet_url(
        "REDIRECT_URL", settings.REDIRECT_URL, ("http", "https")
    )

    errors += _check_internet_url(
        "NETBOX__ENDPOINT", settings.NETBOX.ENDPOINT, ("http", "https")
    )
    if not settings.NETBOX.TOKEN:
        errors.append("NETBOX__TOKEN is empty.")

    if settings.DATABASE_DIALECT != "sqlite":
        for field in ("DATABASE_HOST", "DATABASE_USER", "DATABASE_PASSWORD"):
            if not getattr(settings, field):
                errors.append(
                    f"{field} is required for "
                    f"DATABASE_DIALECT={settings.DATABASE_DIALECT}."
                )
        errors += _check_port("DATABASE_PORT", settings.DATABASE_PORT)

    if not settings.ENTRA_LOGIN and not settings.LOCAL_LOGIN:
        errors.append("ENTRA_LOGIN and LOCAL_LOGIN are both off, nobody could log in.")

    if (
        settings.LOCAL_LOGIN
        and len(settings.LOCAL_TOKEN.SECRET) < MIN_LOCAL_SECRET_LENGTH
    ):
        errors.append(
            f"LOCAL_TOKEN__SECRET must be set to a random string of at least "
            f"{MIN_LOCAL_SECRET_LENGTH} characters while LOCAL_LOGIN is on "
            "(for example: openssl rand -hex 32)."
        )

    if settings.ENTRA_LOGIN:
        if settings.ENTRA.APP_ID == EntraTokenSettings.model_fields["APP_ID"].default:
            errors.append(
                "ENTRA__APP_ID is still the placeholder while ENTRA_LOGIN is on."
            )
        if (
            settings.ENTRA.TENANT_ID
            == EntraTokenSettings.model_fields["TENANT_ID"].default
        ):
            errors.append(
                "ENTRA__TENANT_ID is still the placeholder while ENTRA_LOGIN is on."
            )

    if settings.LOG.gen_size <= 0 or settings.LOG.pnp_size <= 0:
        errors.append("LOG__gen_size and LOG__pnp_size must be greater than 0.")
    if settings.LOG.gen_backup_count < 1 or settings.LOG.pnp_backup_count < 1:
        errors.append(
            "LOG__gen_backup_count and LOG__pnp_backup_count must be at least 1."
        )

    if settings.PNP_IP_FILTER_ENABLE:
        includes = [f for f in settings.PNP_IP_FILTER if not f.get("exclude")]
        if not includes:
            errors.append(
                "PNP_IP_FILTER needs at least one include filter "
                "while PNP_IP_FILTER_ENABLE is on."
            )

    if settings.BACKOFF_ENABLE:
        if settings.BACKOFF_FAST_HOURS < 0:
            errors.append("BACKOFF_FAST_HOURS must not be negative.")
        if settings.BACKOFF_SECONDS < 1:
            errors.append("BACKOFF_SECONDS must be at least 1.")

    if settings.SENTRY_DSN:
        errors += _check_internet_url(
            "SENTRY_DSN", settings.SENTRY_DSN, ("http", "https")
        )

    return errors


def check_config_or_exit(settings: Settings) -> None:
    """
    Print every configuration error and stop the process. Called before the server
    binds its port, so a broken .env never reaches a running application.
    """
    errors = validate_config(settings)

    if not errors:
        return

    print(
        f"[bold red]Invalid configuration - {len(errors)} problem(s) found:[/bold red]"
    )
    for i, error in enumerate(errors, start=1):
        print(f"  [red]{i}.[/red] {escape(error)}")
    print("[yellow]Please fix your .env file, see opnp4nb/.env.example.[/yellow]")

    sys.exit(1)


class Logging(BaseModel):
    console_level: int = logging.INFO

    # logging to files, both pnp and app
    to_file: bool = True

    FILEPATH: Path = GLOBAL_BASE_DIR / "logs"

    gen_filename: str = "app.log"

    @computed_field
    @property
    def gen_full_path(self) -> Path:
        return self.FILEPATH / self.gen_filename

    gen_level: int = logging.DEBUG
    gen_backup_count: int = 5
    gen_size: int = 1024 * 1024

    pnp_filename: str = "pnp.log"

    @computed_field
    @property
    def pnp_full_path(self) -> Path:
        return self.FILEPATH / self.pnp_filename

    pnp_level: int = logging.DEBUG
    pnp_backup_count: int = 5
    pnp_size: int = 1024 * 1024


class EntraTokenSettings(BaseModel):
    APP_ID: str = "app-id"
    TENANT_ID: str = "tenant-id"
    ALG: str = "RS256"
    SECRET: str = ""
    # Name of the scope created under "Expose an API" in the app registration.
    # The access token for the API carries it in the scp claim.
    SCOPE_NAME: str = "access_as_user"
    GROUPS: list[str] = []

    @computed_field
    @property
    def AUDIENCE(self) -> str:
        return self.APP_ID

    @computed_field
    @property
    def SCOPE(self) -> str:
        return f"api://{self.APP_ID}/{self.SCOPE_NAME}"

    @computed_field
    @property
    def KEY_URL(self) -> str:
        return f"https://login.microsoftonline.com/{self.TENANT_ID}/discovery/v2.0/keys?appid={self.APP_ID}"

    @computed_field
    @property
    def TOKEN_URL(self) -> str:
        return f"https://login.microsoftonline.com/{self.TENANT_ID}/oauth2/v2.0/token"

    GRAPH_URL: str = "https://graph.microsoft.com/v1.0"

    @computed_field
    @property
    def ISS_V2(self) -> str:
        return f"https://login.microsoftonline.com/{self.TENANT_ID}/v2.0"

    @computed_field
    @property
    def ISS_V1(self) -> str:
        return f"https://sts.windows.net/{self.TENANT_ID}/"


class LocalTokenSettings(BaseModel):
    ISS_LOCAL: str = "local_token"
    AUDIENCE: str = "local"
    # no default on purpose: a random secret per start would invalidate local tokens
    # on every restart and between workers, so it is required while LOCAL_LOGIN is on
    SECRET: str = ""
    ALG: str = "HS256"


class Netbox(BaseModel):
    ENDPOINT: str = "http://localhost:1234"
    TOKEN: str = "netbox-secret-token"

    # netbox custom fields attached to model_types!
    CF_FIRMWARE_FILENAME: str = "firmware_filename"
    # target software version of the model_type (optional field)
    CF_FIRMWARE_VERSION: str = "firmware_version"

    # Extra netbox filter for the site lookup: the prefix that contains the device ip
    # is searched among the prefixes matching this filter, its dcim.site scope is the site.
    SITE_PREFIX_FILTER: dict[str, Any] = {}  # {"role": "network-management"}

    # if the IP lookup didn't work the default site will be used.
    # This is the slug which needs to be found in the database!
    DEFAULT_SITE_SLUG: str = "dahn"

    # Defaults for device creation (used in helper/netbox.py)
    DEVICE_CREATION_DEFAULTS: dict[str, Any] = {"config_template_id": 6}

    DEVICE_ROLE_SLUG: str = "access"


class Settings(BaseSettings):
    model_config = {
        "env_file": f"{GLOBAL_BASE_DIR}/.env",
        "env_nested_delimiter": "__",
    }

    # usr / pwd attributes of the <pnp> element (all templates)
    # only sent if the work-request reports authRequired=true, empty -> not sent
    PNP_USER: str | None = "test"
    PNP_PASSWORD: str | None = "test"

    # OPENAPI_PATH needs to be an empty string to turn off swagger / openapi
    OPENAPI: bool = True

    @computed_field
    @property
    def BASE_DIR(self) -> Path:
        return GLOBAL_BASE_DIR

    DATABASE_DIALECT: Literal["mysql", "postgres", "sqlite"] = "mysql"
    DATABASE_NAME: str = "opnp4nb"
    DATABASE_HOST: str | None = "10.1.1.10"
    DATABASE_PORT: str | None = "3306"
    DATABASE_USER: str | None = None
    DATABASE_PASSWORD: str | None = None

    @computed_field
    @property
    def DATABASE_URL(self) -> URL:
        return build_database_url(self)

    REDIRECT_URL: str = "http://localhost:5173"
    ENDPOINT_URL: str = "http://localhost:5173"

    @computed_field
    @property
    def API_URL(self) -> str:
        return self.ENDPOINT_URL.rstrip("/") + "/api/v1/"

    STATIC_FILES_PATH: Path = GLOBAL_BASE_DIR / "static"
    SPA_PATH: Path = GLOBAL_BASE_DIR / "spa/assets"

    # Root-CA delivered to pnp devices under /ca/pem (replaces the Catalyst Center PEM)
    CA_PEM_FILE: Path = GLOBAL_BASE_DIR / "static" / "ca.pem"
    CA_PEM_DOWNLOAD_FILENAME: str = "gvCertFile-0000001-last-6026045916853653527.pem"
    # trustpoint label used by the CERT_INSTALL work to install /ca/pem
    CA_TRUSTPOINT_LABEL: str = "opnp"
    # The trusted SUDI CAs live in the database (table trusted_ca, managed via /api/v1/trusted-cas).
    # every *.pem in this directory is imported at each start (existing ones are skipped),
    # sudi_certs/cisco_sudi_ca.pem is the Cisco CA bundle delivered with the app
    SUDI_CA_DIR: Path = GLOBAL_BASE_DIR / "sudi_certs"
    # Some Cisco SUDI device certificates are expired; CA trust and signature
    # verification remain enabled when this time check is disabled.
    SUDI_CERT_VALIDITY_CHECK: bool = False

    # Do you want to send a default configuration? Something you need just to log on?
    # set enable to true
    # the default config is send to new devices (DAY0) without a startup-config
    # DEFAULT_DEVICE_NAMES: names of factory default devices, they get renamed in netbox
    DEFAULT_SEND_DEFAULT_CONFIG: bool = False
    DEFAULT_DEVICE_NAMES: list[str] = ["router", "switch"]

    # IP filter on /pnp/: only sender IPs inside the netbox prefixes are served (403 otherwise).
    # PNP_IP_FILTER is a list of netbox prefix api filters, loaded once at startup.
    # The result is the union of all filters, an entry with "exclude": true is subtracted.
    # e.g. [{"role": "network-management"}, {"tenant": "lab", "exclude": true}]
    PNP_IP_FILTER_ENABLE: bool = False
    PNP_IP_FILTER: list[dict[str, Any]] = [
        {"role": "network-management", "exclude": False},
        {"role": "access"},
        {"role": "accessx", "exclude": True},
    ]

    # Backoff for idle devices: after every activity (new device, work done) a device
    # without work gets BYE on WORK-REQUEST for BACKOFF_FAST_HOURS, so it keeps calling
    # back every few seconds while you work on it. After that it gets BACKOFF with
    # BACKOFF_SECONDS (the devices ignore a callbackAfter below 60 seconds).
    #   BACKOFF_FAST_HOURS: unit is hours, decimals are allowed. Default 3 (hours).
    #     e.g. BACKOFF_FAST_HOURS=0.5 -> 30 minutes, BACKOFF_FAST_HOURS=0.05 -> 3 minutes
    #   BACKOFF_SECONDS: delay of the BACKOFF in seconds. Default 60.
    BACKOFF_ENABLE: bool = True
    BACKOFF_FAST_HOURS: float = 3.0
    BACKOFF_SECONDS: int = 60

    IMAGE_SERVER: str = "ftp://test:test@192.168.178.33/"

    @field_validator("IMAGE_SERVER", mode="after")
    @classmethod
    def _image_server_trailing_slash(cls, value: str) -> str:
        """
        pnp/work_rendering.py concatenates IMAGE_SERVER + firmware_filename, so a
        missing slash would silently build a wrong download path on the device.
        An unparsable value is passed through untouched so validate_config() can
        report the string the user actually wrote.
        """
        if not value or value.endswith("/"):
            return value

        try:
            make_url(value)
        except ArgumentError:
            return value

        return f"{value}/"

    ENTRA: EntraTokenSettings = EntraTokenSettings()
    LOCAL_TOKEN: LocalTokenSettings = LocalTokenSettings()
    NETBOX: Netbox = Netbox()
    LOG: Logging = Logging()

    XML_DUMP: bool = False
    XML_PATH: Path = GLOBAL_BASE_DIR / "example_xml"

    # if DSN is != "" sentry init will be executed
    SENTRY_DSN: str = ""

    # Frontend Login Options / used to enable or disalbe the login options in the SPA frontend
    LOCAL_LOGIN: bool = True
    ENTRA_LOGIN: bool = True


config = Settings()

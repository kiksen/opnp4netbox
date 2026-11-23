from contextlib import asynccontextmanager

import sentry_sdk
import uvicorn
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from netboxcustom.netboxcustom_async import AsyncNetboxCustom

from . import database
from .config import check_config_or_exit, config, create_directories
from .crud.model_type import sync_model_types
from .crud.site import sync_sites_with_netbox
from .database import create_initial_admin, seed_defaults
from .exceptions import ServiceError
from .helper.logging_config import logger, setup_logging

# from netboxcustom.netboxcustom import NetboxCustomBase
# from netboxcustom.netboxcustom_async import NetboxAsyncClient
from .helper.print import print as print
from .netbox.netbox_adapter import NetBoxAdapter
from .pnp.ip_filter import IpFilter
from .routers.ca import ca
from .routers.config_file import config_file
from .routers.device import device
from .routers.devicetype import devicetype
from .routers.download import download
from .routers.flow import flows
from .routers.info import info
from .routers.login import login
from .routers.pnp import pnp
from .routers.pnp_ip_filter import pnp_ip_filter
from .routers.roles import roles
from .routers.site import site
from .routers.site_assignment import site_assignment
from .routers.trusted_ca import trusted_ca
from .routers.user import user

# first path segments served by the backend, never by the SPA fallback
BACKEND_PREFIXES = ("api", "pnp", "ca")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # create_directories() also creates the sqlite database directory, so it has
    # to run before init_db() opens the first connection.
    create_directories(config)
    await database.init_db()
    setup_logging()
    async with database.asyncLocalSession() as db:
        await seed_defaults(db)
        await create_initial_admin(db)

    try:
        async with AsyncNetboxCustom(config.NETBOX.ENDPOINT, config.NETBOX.TOKEN) as nb:
            # Load all sites from netbox
            nb_site_list = await nb.get_site_list()
            logger.info(f"Loaded initial netbox site list {len(nb_site_list)}")
            async with database.asyncLocalSession() as db:
                await sync_sites_with_netbox(db, nb_site_list)
    except Exception as e:
        logger.info(f"Could not synchronize sites from netbox width database: {e}")

    async with AsyncNetboxCustom(config.NETBOX.ENDPOINT, config.NETBOX.TOKEN) as nb:
        app.state.nb = nb
        app.state.ip_filter = IpFilter()
        app.state.ip_filter.filters = list(config.PNP_IP_FILTER)
        if config.PNP_IP_FILTER_ENABLE:
            try:
                await app.state.ip_filter.load(NetBoxAdapter(nb), config.PNP_IP_FILTER)
            except Exception as e:
                logger.warning(f"Could not load the pnp ip filter from netbox: {e}")
        try:
            async with database.asyncLocalSession() as db:
                await sync_model_types(db, NetBoxAdapter(nb))
        except Exception as e:
            logger.info(f"Could not synchronize device types from netbox: {e}")
        yield


def create_app() -> FastAPI:
    # Runs at import time, before uvicorn binds the port - a broken .env stops
    # the process here instead of failing on the first request.
    check_config_or_exit(config)

    print(config)

    if config.SENTRY_DSN:
        sentry_sdk.init(
            dsn=config.SENTRY_DSN,
            # Add data like request headers and IP for users,
            # see https://docs.sentry.io/platforms/python/data-management/data-collected/ for more info
            send_default_pii=True,
            traces_sample_rate=1.0,  # wichtig für Performance!
        )
    if config.OPENAPI:
        application = FastAPI(
            lifespan=lifespan,
            title="opnp4nb - Open PNP for Netbox!",
            description="Your tool to integrate Netbox with your Cisco IOS-(XE) devices!",
            summary="",
        )
    else:
        application = FastAPI(
            lifespan=lifespan,
            title="opnp4nb - Open PNP for Netbox!",
            description="Your tool to integrate Netbox with your Cisco IOS-(XE) devices!",
            summary="",
            openapi_url=None,
        )
    # CORS

    origins = [
        "http://localhost:5173",
        "http://localhost:4174",
        "http://localhost:8000",
        config.API_URL,
        config.REDIRECT_URL,
    ]

    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        max_age=3600,  # Browser cached Preflight-Ergebnis für 1 Stunde
    )

    @application.exception_handler(ServiceError)
    async def service_exception_handler_service(request: Request, exc: ServiceError):
        print(f"ServiceError exception handler: {exc}")
        return JSONResponse(
            status_code=exc.status_code, content={"detail": exc.as_dict()}
        )

    # logs all exceptions to the app.log
    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception(f"Unhandled error: {exc}")
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "type": f"{exc}",
            },
        )

    @application.get(
        "/config.json",
        include_in_schema=False,
    )
    def get_config_json() -> JSONResponse:
        return JSONResponse(
            {
                "entra_app_id": config.ENTRA.APP_ID,
                "entra_tenant_id": config.ENTRA.TENANT_ID,
                "redirect_url": config.REDIRECT_URL,
                "api_url": config.API_URL,
                "scopes": [config.ENTRA.SCOPE],
                "entra_login": config.ENTRA_LOGIN,
                "local_login": config.LOCAL_LOGIN,
            }
        )

    def spa_index() -> FileResponse:
        index = config.SPA_PATH / "index.html"
        # no frontend build (local development) -> 404 instead of a 500
        if not index.is_file():
            raise HTTPException(status_code=404)
        return FileResponse(str(index))

    @application.get("/")
    def serve_index():
        return spa_index()

    @application.get(
        "/health",
        description="Just 200 and ok as return value, can be used for health checks when used in a cloud container environment.",
    )
    def health():
        return "ok"

    # mount api endpoints to /api/v1
    api_v1 = APIRouter(prefix="/api/v1")
    api_v1.include_router(login)
    api_v1.include_router(device)
    api_v1.include_router(devicetype)
    api_v1.include_router(flows)
    api_v1.include_router(site)
    api_v1.include_router(user)
    api_v1.include_router(roles)
    api_v1.include_router(download)
    api_v1.include_router(info)
    api_v1.include_router(config_file)
    api_v1.include_router(trusted_ca)
    api_v1.include_router(pnp_ip_filter)
    api_v1.include_router(site_assignment)
    application.include_router(api_v1)

    # mount /pnp xml endpoint
    application.include_router(pnp)

    # mount /ca/pem root-ca download for pnp devices
    application.include_router(ca)

    # do the mount in lifespan to ensure the SPA_DIRECTORY is there
    application.mount(
        "/assets",
        StaticFiles(directory=str(config.SPA_PATH)),
        name="assets",
    )

    # React Router only resolves paths client-side, after index.html and its JS
    # bundle are already loaded. Any real server request for a client route
    # (typing the URL, a reload, or a browser back/forward that hits a history
    # entry created by a full page load) needs index.html served for that path
    # too, otherwise the browser gets a 404 and never loads the app (blank page).
    # Unknown backend paths (devices, api clients) must get a 404, not index.html.
    @application.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str):
        if full_path.split("/", 1)[0] in BACKEND_PREFIXES:
            raise HTTPException(status_code=404)
        return spa_index()

    return application


app = create_app()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

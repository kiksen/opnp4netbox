from contextlib import asynccontextmanager

import sentry_sdk
import uvicorn
from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from netboxcustom.netboxcustom_async import AsyncNetboxCustom

# from netboxcustom.netboxcustom import NetboxCustomBase
# from netboxcustom.netboxcustom_async import NetboxAsyncClient
from rich import print as print

from . import database
from .config import config, create_directories, validate_database_url
from .crud.site import sync_sites_with_netbox
from .database import create_db_and_tables, create_initial_admin
from .exceptions import ServiceError
from .helper.logging_config import logger, setup_logging
from .routers.device import device
from .routers.devicetype import devicetype
from .routers.download import download
from .routers.info import info
from .routers.login import login
from .routers.pnp import pnp
from .routers.roles import roles
from .routers.site import site
from .routers.user import user


@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.init_db()
    validate_database_url(config.DATABASE_URL)
    create_directories(config)
    setup_logging()
    async with database.asyncLocalSession() as db:
        await create_db_and_tables(
            database.asyncLocalSession(), database.engine, drop_tables=False
        )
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
        yield


def create_app() -> FastAPI:
    print(config)

    if config.SENTRY_DSN:
        sentry_sdk.init(
            dsn=config.SENTRY_DSN,
            # Add data like request headers and IP for users,
            # see https://docs.sentry.io/platforms/python/data-management/data-collected/ for more info
            send_default_pii=True,
            traces_sample_rate=1.0,  # wichtig für Performance!
        )
    # if config.OPENAPI:
    application = FastAPI(
        lifespan=lifespan,
        title="opnp4nb - Open PNP for Netbox!",
        description="Your tool to integrate Netbox with your Cisco IOS-(XE) devices!",
        summary="",
    )
    # else:
    #     application = FastAPI(
    #         lifespan=lifespan,
    #         title="opnp4nb - Open PNP for Netbox!",
    #         description="Your tool to integrate Netbox with your Cisco IOS-(XE) devices!",
    #         summary="",
    #         openapi_url=None,
    #     )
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
                "scopes": [f"api://{config.ENTRA.APP_ID}/default"],
                "entra_login": config.ENTRA_LOGIN,
                "local_login": config.LOCAL_LOGIN,
            }
        )

    @application.get("/")
    def serve_index():
        return FileResponse(str(config.SPA_PATH / "index.html"))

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
    api_v1.include_router(site)
    api_v1.include_router(user)
    api_v1.include_router(roles)
    api_v1.include_router(download)
    api_v1.include_router(info)
    application.include_router(api_v1)

    # mount /pnp xml endpoint
    application.include_router(pnp)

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
    @application.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str):
        return FileResponse(str(config.SPA_PATH / "index.html"))

    return application


app = create_app()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

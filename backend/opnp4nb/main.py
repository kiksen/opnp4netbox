from contextlib import asynccontextmanager

import requests
import sentry_sdk
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from netboxcustom.netboxcustom_async import AsyncNetboxCustom

# from netboxcustom.netboxcustom import NetboxCustomBase
# from netboxcustom.netboxcustom_async import NetboxAsyncClient
from rich import print as print

from .config import config, create_directories, validate_database_url
from .database import asyncLocalSession, create_db_and_tables, engine
from .exceptions import ServiceError
from .helper.logging_config import logger, setup_logging
from .ports.inventory_port import InventoryErrorBase
from .routers.device import device
from .routers.download import download
from .routers.info import info
from .routers.login import login
from .routers.pnp import pnp
from .routers.site import site
from .routers.user import user


@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_database_url(config.DATABASE_URL)
    create_directories(config)
    setup_logging()
    await create_db_and_tables(asyncLocalSession(), engine, drop_tables=False)

    # do the mount in lifespan to ensure the SPA_DIRECTORY is there
    app.mount(
        "/assets",
        StaticFiles(directory=str(config.SPA_PATH)),
        name="assets",
    )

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

    application = FastAPI(
        lifespan=lifespan,
        title="opnp4nb - Open PNP for Netbox!",
        description="Your tool to integrate Netbox with your Cisco IOS-(XE) devices!",
        summary="",
    )

    origins = [
        # "http://localhost.tiangolo.com",
        # "https://localhost.tiangolo.com",
        "http://localhost:5173",
        "http://localhost:4174",
        "http://localhost:8000",
    ]

    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(requests.exceptions.RequestException)
    async def requests_connection_error_handler(
        request: Request,
        exc: requests.exceptions.RequestException,
    ):
        # logger.error(f"Unhandled Requests Exception: {exc}")
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "type": f"{exc}",
            },
        )

    @application.exception_handler(ServiceError)
    async def service_exception_handler_service(request: Request, exc: ServiceError):
        print(f"ServiceError exception handler: {exc}")
        return JSONResponse(
            status_code=exc.status_code, content={"detail": exc.as_dict()}
        )

    @application.exception_handler(InventoryErrorBase)
    async def service_exception_handler_netbox(
        request: Request, exc: InventoryErrorBase
    ):
        print(f"InventoryErrorBase exception handler{exc}")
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
                "redirect_url": config.API_URL,
                "api_url": config.API_URL,
                "scopes": [f"api://{config.ENTRA.APP_ID}/default"],
            }
        )

    @application.get("/")
    def serve_index():
        return FileResponse(str(config.SPA_PATH / "index.html"))

    application.include_router(login)
    application.include_router(device)
    application.include_router(pnp)
    application.include_router(site)
    application.include_router(user)
    application.include_router(download)
    application.include_router(info)

    return application


app = create_app()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

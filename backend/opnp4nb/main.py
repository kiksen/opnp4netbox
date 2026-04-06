from contextlib import asynccontextmanager

import requests
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from netboxcustom.netboxcustom import NetboxCustomBase
from rich import print as print

from .config import config
from .database import LocalSession, create_db_and_tables, engine
from .exceptions import ServiceError
from .helper.logging_config import logger, setup_logging
from .routers.device import device
from .routers.download import download
from .routers.info import info
from .routers.login import login
from .routers.pnp import pnp
from .routers.site import site
from .routers.user import user

# print("Logger:", logger.name)
# print("Handlers:", logger.handlers)
# print("Parent:", logger.parent)
# print("Parent handlers:", logger.parent.handlers)
# print("Root handlers:", logging.getLogger().handlers)
# print(logging.getLogger())


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables(LocalSession(), engine, drop_tables=False)
    # create_test_user(LocalSession(), verbose=False)
    setup_logging()
    yield
    pass


app = FastAPI(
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

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# @app.middleware("http")
# async def log_requests(request, call_next):
#     logger.info(f"Incoming {request.method} {request.url.path}")
#     response = await call_next(request)
#     logger.info(f"Completed with status {response.status_code}")
#     return response


@app.exception_handler(requests.exceptions.RequestException)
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


@app.exception_handler(ServiceError)
async def service_exception_handler_service(request: Request, exc: ServiceError):
    print(f"ServiceError exception handler: {exc}")
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.as_dict()})


@app.exception_handler(NetboxCustomBase)
async def service_exception_handler_netbox(request: Request, exc: NetboxCustomBase):
    print(f"NetboxCustomBase exception handler{exc}")
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.as_dict()})


# logs all exceptions to the app.log
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "type": f"{exc}",
        },
    )


@app.get(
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


@app.get("/")
def serve_index():
    return FileResponse(str(config.SPA_PATH / "index.html"))


app.mount(
    "/assets",
    StaticFiles(directory=str(config.SPA_PATH)),
    name="assets",
)

# app.mount(
#     "/files",
#     StaticFiles(directory=str("/home/kiksen/repos/opnp4nb/opnp4nb/logs/")),
#     name="files",
# )


app.include_router(login)
app.include_router(device)
app.include_router(pnp)
app.include_router(site)
app.include_router(user)
app.include_router(download)
app.include_router(info)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

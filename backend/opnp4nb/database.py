import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import delete, inspect, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from . import constants as C
from .config import config
from .crud import base as B
from .crud import device as dev
from .crud import site as S
from .crud import user as U
from .crud.work_role import (
    attach_work_to_role,
    create_or_update_role,
    create_or_update_work,
)
from .exceptions import AlreadyExistsError, ChangeError
from .helper.logging_config import logger
from .helper.print import print as print
from .models import database_models as D
from .models import pydantic_models as P

# from fastapi import HTTPException


#
# Sql-Alchemy https://praciano.com.br/fastapi-and-async-sqlalchemy-20-with-pytest-done-right.html
#

engine: AsyncEngine | None = None
asyncLocalSession: async_sessionmaker[AsyncSession] | None = None


async def init_db() -> None:
    global engine, asyncLocalSession
    print("Database starting up....")

    # create connection pool
    engine = create_async_engine(config.DATABASE_URL)

    # handle sqlite
    if config.DATABASE_DIALECT == "sqlite":
        from sqlalchemy import event

        @event.listens_for(engine.sync_engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    # factory for db object
    # don't expire objects after commit
    asyncLocalSession = async_sessionmaker(
        bind=engine, class_=AsyncSession, expire_on_commit=False
    )

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except OperationalError as e:
        print("[bold red]Database connection failed![/bold red]")
        print(
            f"[yellow]URL:[/yellow] {config.DATABASE_URL.render_as_string(hide_password=True)}"
        )
        print(f"[red]{e.orig}[/red]")
        os._exit(1)


async def reset_database(engine: AsyncEngine) -> None:
    """
    Drop all app tables plus Alembic's own bookkeeping table, leaving a
    completely empty database. Caller must re-run `alembic upgrade head`
    and reseed afterwards (see manager.py's dropdatabase command).
    """
    async with engine.begin() as conn:
        await conn.run_sync(D.Base.metadata.drop_all)
        await conn.execute(text("DROP TABLE IF EXISTS alembic_version"))


async def create_db_and_tables(
    db: AsyncSession,
    engine: AsyncEngine,
    drop_tables: bool = False,
    verbose: bool = False,
):
    """
    Test-only helper: create (optionally drop-then-create) all tables
    directly from SQLAlchemy metadata, then seed defaults. Used by
    tests/conftest.py for fast, ephemeral test databases. Production/dev
    schema is managed via Alembic migrations (see alembic/), NOT this
    function - main.py's lifespan calls seed_defaults() directly instead.
    """
    if drop_tables:
        print("Drop them baby!")

        # delete all Logs to be able to delete devices without constraints
        stmt = delete(D.DeviceLog)
        await db.execute(stmt)
        await db.commit()
        # D.Base.metadata.reflect(bind=engine)
        # D.Base.metadata.drop_all(engine)
        async with engine.begin() as conn:
            await conn.run_sync(D.Base.metadata.drop_all)

    async with engine.begin() as conn:
        # D.Base.metadata.create_all(engine)
        await conn.run_sync(D.Base.metadata.create_all)

    await seed_defaults(db, verbose)


async def seed_defaults(db: AsyncSession, verbose: bool = False):
    """
    Idempotently ensure default Roles/Works exist and are attached. Safe to
    call on every app startup. Not responsible for schema - that's Alembic's
    job (see alembic/).
    """
    print(f"SQL Session {db.bind.url}")

    # crate Roles
    admin_role = D.Role(role=C.UserRoles.Admin, description="Admin")
    default_role = D.Role(role=C.UserRoles.DefaultConfig, description="Default config")
    config_role = D.Role(role=C.UserRoles.NetboxConfig, description="Netbox config")
    image_role = D.Role(role=C.UserRoles.Updater, description="Updater")
    reloader_role = D.Role(role=C.UserRoles.Reloader, description="Reloader")
    nopermission_role = D.Role(
        role=C.UserRoles.NoPermission, description="No permission!"
    )
    all_roles = [
        admin_role,
        default_role,
        config_role,
        image_role,
        reloader_role,
        nopermission_role,
    ]

    # create Flows
    # pause_work = D.Work(work=C.PnpWork.PAUSE, description="Pause. Nothing to do")
    default_work = D.Work(
        work=C.PnpWork.DEFAULT_CONFIG, description="Load default configuration"
    )
    netbox_work = D.Work(
        work=C.PnpWork.NETBOX_CONFIG, description="Load default configuration"
    )

    image_work = D.Work(work=C.PnpWork.IMAGE, description="Load image")
    reload_work = D.Work(work=C.PnpWork.RELOAD, description="Reload device")
    info_work = D.Work(work=C.PnpWork.DEVICEINFO, description="Get device information")
    exec_work = D.Work(work=C.PnpWork.EXEC, description="Run show commands")
    topology_work = D.Work(work=C.PnpWork.TOPOLOGY, description="Get device topology")
    get_running_work = D.Work(
        work=C.PnpWork.GET_RUNNING, description="Get running config"
    )
    sh_stack_work = D.Work(work=C.PnpWork.SH_STACK, description="Show PnP stack info")
    sh_trustpoints_work = D.Work(
        work=C.PnpWork.SH_TRUSTPOINTS, description="Show crypto PKI trustpoints"
    )
    write_mem = D.Work(work=C.PnpWork.WRITE_MEM, description="Write running config!")
    write_erase = D.Work(
        work=C.PnpWork.WRITE_ERASE, description="Erase startup config!"
    )
    # review if pause needs to be here.
    all_works = [
        # pause_work,
        default_work,
        netbox_work,
        image_work,
        reload_work,
        info_work,
        exec_work,
        topology_work,
        get_running_work,
        sh_stack_work,
        sh_trustpoints_work,
        write_mem,
        write_erase,
    ]

    for work in all_works:
        await create_or_update_work(db, work=work, verbose=verbose)

    for role in all_roles:
        await create_or_update_role(db, role=role, verbose=verbose)

    # attach all roles to role admin
    print("------------------------------------------------------------------")
    print(inspect(admin_role))
    print(f"Attach all works to role {admin_role}")

    for work in all_works:
        await attach_work_to_role(db, admin_role, work, verbose)

    print("------------------------------------------------------------------")
    print(f"Attach all works to role {default_role}")
    await attach_work_to_role(db, default_role, default_work, verbose)
    await attach_work_to_role(db, default_role, image_work, verbose)
    await attach_work_to_role(db, default_role, reload_work, verbose)
    await attach_work_to_role(db, default_role, info_work, verbose)
    await attach_work_to_role(db, default_role, exec_work, verbose)
    await attach_work_to_role(db, default_role, topology_work, verbose)
    await attach_work_to_role(db, default_role, write_mem, verbose)
    await attach_work_to_role(db, default_role, get_running_work, verbose)
    await attach_work_to_role(db, default_role, sh_stack_work, verbose)
    await attach_work_to_role(db, default_role, sh_trustpoints_work, verbose)
    # attach_work_to_role(db, default_role, pause_work, verbose)

    print("------------------------------------------------------------------")
    print(f"Attach all works to role {config_role}")
    await attach_work_to_role(db, config_role, default_work, verbose)
    await attach_work_to_role(db, config_role, netbox_work, verbose)
    await attach_work_to_role(db, config_role, image_work, verbose)
    await attach_work_to_role(db, config_role, reload_work, verbose)
    await attach_work_to_role(db, config_role, info_work, verbose)
    await attach_work_to_role(db, config_role, exec_work, verbose)
    await attach_work_to_role(db, config_role, topology_work, verbose)
    await attach_work_to_role(db, config_role, write_mem, verbose)
    await attach_work_to_role(db, config_role, write_erase, verbose)
    await attach_work_to_role(db, config_role, get_running_work, verbose)
    # attach_work_to_role(db, config_role, pause_work, verbose)

    print("------------------------------------------------------------------")
    print(f"Attach all works to role {image_role}")
    await attach_work_to_role(db, image_role, image_work, verbose)
    await attach_work_to_role(db, image_role, reload_work, verbose)
    await attach_work_to_role(db, image_role, info_work, verbose)
    await attach_work_to_role(db, image_role, topology_work, verbose)
    await attach_work_to_role(db, image_role, write_mem, verbose)

    print("------------------------------------------------------------------")
    print(f"Attach all works to role {reloader_role}")
    await attach_work_to_role(db, reloader_role, reload_work, verbose)
    await attach_work_to_role(db, reloader_role, info_work, verbose)
    await attach_work_to_role(db, reloader_role, topology_work, verbose)
    await attach_work_to_role(db, reloader_role, write_mem, verbose)

    await db.close()


async def create_test_data(db: AsyncSession, verbose: bool = False):
    sites = ["dahn", "munich", "bonn"]

    for site in sites:
        try:
            await S.create_site(db, D.Site(slug=site, name=site, description="nix"))
        except AlreadyExistsError:
            print(f"Site {site} already exists")

    max = P.NewUser(
        name="Max Adminmann",
        preferred_username="Max.Adminmann@max.de",
        password_clear="test",
        role=C.UserRoles.Admin,
    )
    try:
        maxd: D.User = await U.create_local_user(db, max)
    except AlreadyExistsError:
        print(f"[blue]{max.preferred_username} already exists!")

    maxd = await B.get_userX(
        db, max.preferred_username, B.GetUserType.preferred_username, ""
    )

    try:
        await U.assign_user_to_site(db, maxd.id, "bonn")
    except ChangeError:
        pass

    Harald = P.NewUser(
        name="Harald User",
        preferred_username="Harald.User@Hirsch.it",
        password_clear="test",
        role=C.UserRoles.NetboxConfig,
    )

    try:
        Harald_db: D.User = await U.create_local_user(db, Harald)
    except AlreadyExistsError:
        print(f"[blue]{Harald.preferred_username} already exists!")

    Harald_db = await B.get_userX(
        db, Harald.preferred_username, B.GetUserType.preferred_username, ""
    )

    for site in sites:
        try:
            await U.assign_user_to_site(db, Harald_db.id, site)
        except ChangeError as e:
            print(e)

    # create 20 users
    # for i in range(20):
    #     looper = P.NewUser(
    #         name=f"{i} Harald User",
    #         preferred_username=f"{i}Harald.User@Hirsch.it",
    #         password_clear="test",
    #         role=C.UserRoles.NetboxConfig,
    #     )

    #     try:
    #         U.create_local_user(db, looper)
    #     except AlreadyExistsError as e:
    #         print(f"[blue]{looper.preferred_username} already exists!")

    device = D.Device(
        udi="PID:WS-C3750X-24T-E,VID:V04,SN:REMOVED_SECRET_13",
        serial_number="REMOVED_SECRET_13",
        model_type="C3750X-24T-E",
        ip_address="192.168.178.22",
        correlator="CiscoPnP-1.0-1465-25A1212C",
        work=C.PnpWork.BACKOFF,
        work_status=C.PnpWorkStatus.WAITING,
        hostname="Switch_alt",
    )
    device = await dev.create_device_if_needed(db, device)
    await dev.update_device_site_by_siteSlug2(db, device, "bonn", verbose=False)

    device = D.Device(
        udi="PID:C9200L-48P-4G,VID:V04,SN:REMOVED_SECRET_11",
        serial_number="REMOVED_SECRET_40",
        model_type="C9200L-48P-4G",
        ip_address="192.168.178.45",
        correlator="CiscoPnP-1.0-1465-25AJJNJ",
        work=C.PnpWork.BACKOFF,
        work_status=C.PnpWorkStatus.WAITING,
        hostname="Switch_OG33",
    )
    device = await dev.create_device_if_needed(db, device)
    await dev.update_device_site_by_siteSlug2(db, device, "bonn", verbose=False)

    device = D.Device(
        udi="PID:C9300L-48P-4G,VID:V04,SN:REMOVED_SECRET_40",
        serial_number="REMOVED_SECRET_40",
        model_type="C9300L-48P-4G",
        ip_address="192.168.178.44",
        correlator="CiscoPnP-1.0-1465-25AJJNJ",
        work=C.PnpWork.BACKOFF,
        work_status=C.PnpWorkStatus.WAITING,
        hostname="Switch_OG1",
    )
    device = await dev.create_device_if_needed(db, device)
    await dev.update_device_site_by_siteSlug2(db, device, "bonn", verbose=False)

    print("[blue]Update site by siteSlug!")


async def create_initial_admin(db: AsyncSession, verbose: bool = False):

    admin = P.NewUser(
        name="Initial Admin",
        preferred_username="admin",
        password_clear="admin",
        role=C.UserRoles.Admin,
    )

    try:
        await U.create_local_user(db, admin)
    except AlreadyExistsError:
        logger.info(
            f"{admin.preferred_username} already exists! If you want to change the password your the manager!"
        )


@asynccontextmanager
async def get_db_cli() -> AsyncGenerator[AsyncSession, None]:
    """
    This is ued to get a db object outsite of FastAPI
    """
    if engine is None:
        # run init_db if not engin object is there
        await init_db()
    async with asyncLocalSession() as db:
        yield db
    # remove all pool sessions as long event loop is running
    await engine.dispose()

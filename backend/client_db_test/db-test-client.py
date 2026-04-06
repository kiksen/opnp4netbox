# from pydantic import BaseModel
from rich import print as print

# from opnp4nb import database as dev
from opnp4nb.models import pnp_models as pnp

# nb = pynetbox.api(config.NETBOX_ENDPOINT, config.NETBOX_TOKEN)
# engine = create_engine(config.DATABASE_URL, connect_args={"check_same_thread": False})
# SessionLocal = sessionmaker(bind=engine, autocommit=False, expire_on_commit=False)
# db = SessionLocal()

with open("./opnp4nb/example_data/topology-example1.xml", "r") as f:
    text = f.read()

pass

pnp.WorkResponseData(text)


pass

# S.sync_sites_with_netbox(db)

# user = B.get_user(db, "2524a201-4263-4ae0-8877-0a1e942c8eee")

# user = B.get_userX(
#     db, "test@kiksengmx.onmicrosoft.com", B.GetUserType.preferred_username
# )

# user = B.get_userX(db, "kiksen@gmx.de", B.GetUserType.preferred_username)


# test = U.set_user_role(db, user, C.UserRoles.Admin)


# dev.fix_lost_devices(db)

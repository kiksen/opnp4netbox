from rich import print as print

from .pyopnp4nb import pyopnp

endpoint = "http://127.0.0.1:8000/"

user = "Max.Adminmann@max.de"
# user = "Harald.User@Hirsch.it"
on = pyopnp(endpoint, user, "test")

try:
    on.login()
except ValueError as e:
    print(f"[red]Login failed[/red] {e}")
    exit()

# result = on.get("/device/")
# print(result.json())

result = on.get("/system/logfiles")
print(result.json())

pass
pass
pass

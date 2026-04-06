from typing import Any

import requests

# from pydantic import BaseModel
from rich import print as print

# from opnp4nb.config import config
# from opnp4nb.crud.exceptions import NotFoundError


class pyopnp:
    token: str = ""
    headers: dict[str, Any] = {}

    endpoint: str = ""
    preferred_username: str = ""
    password_clear: str = ""

    def __init__(self, endpoint: str, preferred_username: str, password_clear: str):
        self.endpoint = endpoint
        self.preferred_username = preferred_username
        self.password_clear = password_clear
        pass

    def _getUrl(self, path: str):
        endpoint = self.endpoint.rstrip("/")
        return endpoint + path

    @classmethod
    def print_response(cls, response: requests.Response):
        print(f"[yellow]Status Code: {response.status_code}")

        try:
            if response.status_code == 200:
                print(response.json())

                if isinstance(response.json(), list):
                    print(f"[green]Found {len(response.json())} entrys!")
            else:
                print(f"[red]{response.status_code} [yellow]{response.text}")

        except Exception:
            print(response.content)
        pass

    def get(self, path: str):
        print(f"[blue]GET [white]{path}")
        response = requests.get(self._getUrl(path), headers=self.headers)
        # self.print_response(response)
        return response

    def delete(self, path: str):
        print(f"[blue]DELETE [white]{path}")
        response = requests.delete(self._getUrl(path), headers=self.headers)
        self.print_response(response)

    def put(self, path: str, data: dict[str, Any]):
        print(f"[blue]PUT [white]{path}")

        response = requests.put(self._getUrl(path), headers=self.headers, json=data)
        response.raise_for_status()

        self.print_response(response)

        return response

    def post(self, path: str, data: dict[str, Any]):
        print(f"[blue]POST [white]{path}")

        response = requests.post(self._getUrl(path), headers=self.headers, json=data)
        response.raise_for_status()

        self.print_response(response)

        return response

    def login(self) -> requests.Response:

        user = {
            "preferred_username": self.preferred_username,
            "password_clear": self.password_clear,
        }
        path = "/login/"

        response = requests.put(self._getUrl(path), json=user)

        if response.status_code == 200:
            token_dict = response.json()
            print(token_dict)
            self.token = token_dict["token"]
            self.headers = {"Authorization": f"Bearer {token_dict['token']}"}

            with open("local_token.txt", "w") as f:
                f.write(self.token)

        else:
            raise ValueError(response.text)

        return response


if __name__ == "__main__":
    endpoint = "http://127.0.0.1:8000/"

    user = "Max.Adminmann@max.de"
    # user = "Harald.User@Hirsch.it"
    on = pyopnp(endpoint, user, "test")

    try:
        on.login()
    except ValueError as e:
        print(f"[red]Login failed[/red] {e}")
        exit()

    on.get("/user/all")
    # on.get("/device/bonn")

    # ex = NotFoundError(model="Hallo", message="asdfsf")
    # raise ex

    # get(f"{endpoint}/device/all")
    # put(f"{endpoint}/device/flow/3/FLOW_NETBOX_CONFIG", {})
    # delete(f"{endpoint}/device?id=4")

    # get(f"{endpoint}/user/all")
    # get(f"{endpoint}/user/me")
    # delete(f"{endpoint}/user/1/site/dahn")

    # put(f"{endpoint}/user/6/NoPermission",{})

    # delete(f"{endpoint}/user/3")

    data: dict[str, Any] = {
        "name": "Testerman",
        "preferred_username": "test@txt.de",
        "password_clear": "asdfasdf",
        "role": "Reloader",
        "sites": ["bonn", "dahn"],
    }
    on.put("/user/create", data)

    # data = {"preferred_username": "test@txt.de", "password_clear": "asdfasdf"}
    # put(f"{endpoint}/user/login", data)

    # get(f"{endpoint}/site/")
    # get(f"{endpoint}/user/me")
    # get(f"{endpoint}/user/all")
    # delete(f"{endpoint}/user/6")

    # get(f"{endpoint}/device?site_slug=bonn")
    # The API endpoint
    # url = "http://127.0.0.1:8000/device/all"
    # url = "http://127.0.0.1:8000/device?site_slug=bonn"
    # url = "http://127.0.0.1:8000/site"
    # url = "http://127.0.0.1:8000/device/?id=2"

    # A GET request to the API
    # A GET request to the API
    # A GET request to the API

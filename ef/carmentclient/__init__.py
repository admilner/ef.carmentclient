from urllib.parse import urlparse

import httpx


def connect(url, verify=None):
    u = urlparse(url)
    assert u.scheme.startswith("carment+http")
    return Client(
        scheme=u.scheme[len("carment+") :],
        repo=u.path.lstrip("/"),
        port=u.port or (80 if "https" in u.scheme else 443),
        username=u.username,
        password=u.password,
        host=u.hostname,
        verify=verify,
    )


class Client:
    def __init__(self, scheme, repo, port, username, password, host, verify=None):
        self._repo = repo
        url = f"{scheme}://{host}:{port}/"
        self.session = httpx.Client(base_url=url, auth=(username, password), verify=verify)

    def ping(self):
        self.session.get("/").raise_for_status()

    def get(self, id):
        try:
            return self.read(id)
        except NotFoundError:
            return None

    def read(self, id):
        r = self.session.get(f"repos/{self._repo}/entries/{id}/data")
        if r.status_code == 404:
            raise NotFoundError(id)
        r.raise_for_status()
        return r.content

    def add(self, content):
        r = self.session.post(
            f"repos/{self._repo}/entries/",
            data=content,
            headers={"accept": "application/json"},
        )
        r.raise_for_status()
        return r.json()["id"]

    def delete(self, id):
        r = self.session.delete(
            f"repos/{self._repo}/entries/{id}",
            headers={"accept": "application/json"},
        )
        if r.status_code == 404:
            raise NotFoundError(id)
        r.raise_for_status()

    def meta(self, id):
        r = self.session.get(
            f"repos/{self._repo}/entries/{id}/meta",
            auth=(self._username, self._password),
            headers={"accept": "application/json"},
            verify=self._verify,
        )
        if r.status_code == 404:
            raise NotFoundError(id)
        r.raise_for_status()
        return r.json()


class Error(Exception):
    """Generic error for this module"""


class NotFoundError(Exception):
    """Exception raised when a BLOB wasn't found"""

    def __init__(self, id):
        super().__init__(f"BLOB not found: {id}")
        self.id = id

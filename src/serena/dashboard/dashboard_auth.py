# SPDX-License-Identifier: GPL-3.0-or-later

import os
import secrets
from dataclasses import dataclass, field
from typing import Self

from flask import Flask, Response, request


@dataclass(frozen=True)
class DashboardCredentials:
    """
    The username and password which protect the web dashboard.
    """

    USERNAME_ENV_VAR = "SERENA_DASHBOARD_USERNAME"
    PASSWORD_ENV_VAR = "SERENA_DASHBOARD_PASSWORD"

    username: str
    password: str = field(repr=False)

    @classmethod
    def from_environment(cls) -> Self | None:
        """
        :return: the credentials defined by the environment variables, or None unless both are set to non-empty values
        """
        username = os.getenv(cls.USERNAME_ENV_VAR)
        password = os.getenv(cls.PASSWORD_ENV_VAR)
        if not username or not password:
            return None
        return cls(username, password)

    def matches(self, username: str, password: str) -> bool:
        """
        Checks the given login in constant time.
        """
        is_username_valid = secrets.compare_digest(username.encode("utf-8"), self.username.encode("utf-8"))
        is_password_valid = secrets.compare_digest(password.encode("utf-8"), self.password.encode("utf-8"))
        return is_username_valid and is_password_valid


class DashboardBasicAuth:
    """
    HTTP Basic authentication for all routes of a Flask application.
    """

    _CHALLENGE = 'Basic realm="Serena Dashboard", charset="UTF-8"'

    def __init__(self, credentials: DashboardCredentials) -> None:
        """
        :param credentials: the credentials which requests must provide
        """
        self._credentials = credentials

    def protect(self, app: Flask) -> None:
        """
        :param app: the application whose requests shall be authenticated
        """
        app.before_request(self._authenticate)

    def _authenticate(self) -> Response | None:
        auth = request.authorization
        if auth is not None and auth.type == "basic" and self._credentials.matches(auth.username or "", auth.password or ""):
            return None
        return Response("Authentication required", status=401, headers={"WWW-Authenticate": self._CHALLENGE})

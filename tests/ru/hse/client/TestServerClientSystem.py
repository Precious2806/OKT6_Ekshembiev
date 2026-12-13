import os
import shutil
import socket
import time
from pathlib import Path
from secrets import token_hex
from subprocess import PIPE, Popen, TimeoutExpired

import pytest

from ru.hse.client.Client import Client


def _wait_port(host: str, port: int, timeout_s: float = 12.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"Сервер не запустился на {host}:{port}")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self):
        if os.getenv("SERVER_URL"):
            yield
            return

        java = shutil.which("java")
        if not java:
            raise RuntimeError("Для тестов нужна Java 17 или новее")

        server_dir = Path(__file__).resolve().parents[4] / "server"
        process = Popen(
            [java, "-jar", "HomeTask04Java.jar"],
            cwd=server_dir,
            stdin=PIPE,
            text=True,
        )
        try:
            _wait_port("127.0.0.1", 7000)
            yield
        finally:
            try:
                process.communicate("stop\n", timeout=5)
            except TimeoutExpired:
                process.kill()
                process.wait()

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        login = f"loginRegisterCorrect_{token_hex(4)}"
        account = self.client.register(login, token_hex(8))

        assert account is not None
        assert account.active_session
        self.client.logout(account)

    def test_client_login_success(self):
        login = f"loginCorrectForRelogin_{token_hex(4)}"
        password = token_hex(8)
        account = self.client.register(login, password)
        self.client.logout(account)

        account = self.client.login(login, password)

        assert account is not None
        assert account.active_session
        self.client.logout(account)

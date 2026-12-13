import os
import shutil
import time
from pathlib import Path
from secrets import token_hex
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired

import pytest

from ru.hse.client.Client import Client


def _wait_server(process, log: Path):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline and process.poll() is None:
        if "Server is running on http://localhost:7000" in log.read_text():
            return
        time.sleep(0.1)
    raise RuntimeError(f"Сервер не запустился\n{log.read_text()}")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        if os.getenv("SERVER_URL"):
            yield
            return

        java = shutil.which("java")
        if not java:
            raise RuntimeError("Для тестов нужна Java 17 или новее")

        jar = Path(__file__).resolve().parents[4] / "server" / "HomeTask04Java.jar"
        work_dir = tmp_path_factory.mktemp("server")
        log = work_dir / "server.log"
        with log.open("w") as output:
            process = Popen(
                [java, "-jar", str(jar)],
                cwd=work_dir,
                stdin=PIPE,
                stdout=output,
                stderr=STDOUT,
                text=True,
            )
            try:
                _wait_server(process, log)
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
        assert type(account.active_session) is int
        assert account.active_session >= 0
        assert self.client.logout(account)

    def test_client_login_success(self):
        login = f"loginCorrectForRelogin_{token_hex(4)}"
        password = token_hex(8)
        account = self.client.register(login, password)
        assert account is not None
        assert self.client.logout(account)

        account = self.client.login(login, password)

        assert account is not None
        assert type(account.active_session) is int
        assert account.active_session >= 0
        assert self.client.logout(account)

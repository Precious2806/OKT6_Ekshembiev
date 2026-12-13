from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    server_auth_data: IAuthorizationSource
    server_accounts_data: IAccountDataSource

    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ):
        self.exceptions_list: list[OperationException] = []
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ):
        if hasattr(self, "server_auth_data"):
            raise OperationException(
                OperationResponse(OperationResponse.ALREADY_INITIATED)
            )
        if auth_source is None or data_source is None:
            raise OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def register(self, login: str | None, password: str | None) -> Account | None:
        encoded = self.get_encoded_password(password)
        if not login or not encoded:
            self._add_error(OperationResponse.NULL_ARGUMENT)
            return None

        with self.accounts_lock:
            if login in self.active_accounts:
                self._add_error(OperationResponse.ALREADY_INITIATED)
                return None
            response = self.call_register(login, encoded)
            return self._save_account(login, response)

    def login(self, login: str | None, password: str | None) -> Account | None:
        encoded = self.get_encoded_password(password)
        if not login or not encoded:
            self._add_error(OperationResponse.NULL_ARGUMENT)
            return None

        with self.accounts_lock:
            active = self.active_accounts.get(login)
            if active is not None:
                self._add_error(OperationResponse.ALREADY_LOGGED, active.active_session)
                return None
            response = self.call_login(login, encoded)
            return self._save_account(login, response)

    def _save_account(self, login: str, response: OperationResponse) -> Account | None:
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, Account
        ):
            self.active_accounts[login] = response.body
            return response.body
        self.register_exception(OperationException(response))
        return None

    def _auth_result(
        self, login: str, response: OperationResponse
    ) -> OperationResponse:
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, int
        ):
            account = Account(login)
            account.active_session = response.body
            account.init_data_storage(self.server_accounts_data)
            return OperationResponse(OperationResponse.SUCCEED, account)
        if response.code in (
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
        ):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_register(self, login: str, password: str) -> OperationResponse:
        response = self.server_auth_data.register(login, password)
        if response.code == OperationResponse.ALREADY_INITIATED:
            return response
        if response.code == OperationResponse.SUCCEED and not response.body:
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        return self._auth_result(login, response)

    def call_login(self, login: str, password: str) -> OperationResponse:
        response = self.server_auth_data.login(login, password)
        if response.code in (
            OperationResponse.NO_USER_INCORRECT_PASSWORD,
            OperationResponse.ALREADY_LOGGED,
        ):
            return response
        return self._auth_result(login, response)

    def call_logout(self, account: Account) -> OperationResponse:
        session = account.get_active_session()
        if not session:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = self.server_auth_data.logout(account.get_login(), session)
        if response.code in (
            OperationResponse.SUCCEED,
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NOT_LOGGED,
            OperationResponse.INCORRECT_SESSION,
        ):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def logout(self, account: Account | None) -> bool:
        if account is None or not account.get_login():
            self._add_error(OperationResponse.NULL_ARGUMENT)
            return False
        with self.accounts_lock:
            active = self.active_accounts.get(account.get_login())
            if active is None:
                self._add_error(OperationResponse.NOT_LOGGED)
                return False
            response = self.call_logout(active)
            if response.code != OperationResponse.SUCCEED:
                self.register_exception(OperationException(response))
                return False
            del self.active_accounts[account.get_login()]
            return True

    def _add_error(self, code: int, body: object = None):
        self.register_exception(OperationException(OperationResponse(code, body)))

    def register_exception(self, exception: OperationException):
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return self.exceptions_list.copy()

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login: str):
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def init_data_storage(self, accounts_data: IAccountDataSource):
        self.storage = accounts_data

    @staticmethod
    def _check_response(
        response: OperationResponse, check_session: bool = True
    ) -> OperationResponse:
        if response.code == OperationResponse.CONNECTION_ERROR:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if response.code == OperationResponse.NOT_LOGGED:
            return OperationResponse.NOT_LOGGED_RESPONSE
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        if response.code == OperationResponse.INCORRECT_SESSION and check_session:
            return OperationResponse.INCORRECT_SESSION_RESPONSE

        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, float
        ):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def withdraw(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = self.storage.withdraw(self.login, self.active_session, amount)
        if response.code == OperationResponse.NO_MONEY and isinstance(
            response.body, float
        ):
            return response
        return self._check_response(response)

    def deposit(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = self.storage.deposit(self.login, self.active_session, amount)
        return self._check_response(response, check_session=False)

    def get_balance(self) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = self.storage.get_balance(self.login, self.active_session)
        return self._check_response(response)

from unittest.mock import Mock, patch

import pytest
import requests

from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client


@pytest.mark.parametrize("operation", ["deposit", "withdraw"])
def test_money_request(operation):
    api = ApiClient("https://example.org")
    with patch("requests.post") as post:
        post.return_value.text = "0"
        if operation == "deposit":
            response = api.deposit("user", 1, balance=20.0)
        else:
            response = api.withdraw("user", 1, balance=20.0)

        post.assert_called_once_with(
            f"https://example.org/account/{operation}",
            json={"login": "user", "session": 1, "amount": 20.0},
            timeout=5,
        )
        assert response.code == OperationResponse.SUCCEED


def test_timeout():
    api = ApiClient("https://example.org")
    with patch("requests.post", side_effect=requests.Timeout):
        response = api.get_balance("user", 1)

    assert response.code == OperationResponse.CONNECTION_ERROR


def test_ping_count():
    api = ApiClient("https://example.org")
    with patch("icmplib.ping", return_value=Mock(is_alive=True)) as ping:
        assert api.ping("localhost", 3)
        ping.assert_called_once_with("localhost", count=3, timeout=1, privileged=False)


def test_wrong_session_type():
    auth = Mock()
    auth.login.return_value = OperationResponse(OperationResponse.SUCCEED, "1")
    client = Client(auth, Mock())

    assert client.login("user", "abc") is None
    manager = client.get_account_manager()
    assert (
        manager.get_exceptions()[0].response.code
        == OperationResponse.INCORRECT_RESPONSE
    )
    assert not manager.active_accounts


def test_duplicate_registration():
    auth = Mock()
    auth.register.return_value = OperationResponse(OperationResponse.ALREADY_INITIATED)
    client = Client(auth, Mock())

    with pytest.raises(OperationException) as error:
        client.register("user", "abc")

    assert error.value.response.code == OperationResponse.ALREADY_INITIATED
    auth.register.assert_called_once_with("user", "encoded_abc")


def test_zero_session():
    auth = Mock()
    auth.register.return_value = OperationResponse(OperationResponse.SUCCEED, 0)
    auth.logout.return_value = OperationResponse(OperationResponse.SUCCEED)
    client = Client(auth, Mock())

    account = client.register("user", "abc")

    assert account is not None
    assert account.active_session == 0
    assert client.logout(account)
    auth.logout.assert_called_once_with("user", 0)


def test_incorrect_session_on_deposit():
    auth = Mock()
    data = Mock()
    auth.login.return_value = OperationResponse(OperationResponse.SUCCEED, 1)
    data.deposit.return_value = OperationResponse(OperationResponse.INCORRECT_SESSION)
    client = Client(auth, data)
    account = client.login("user", "abc")

    with pytest.raises(OperationException) as error:
        client.deposit(account, 10.0)

    assert error.value.response.code == OperationResponse.INCORRECT_SESSION

import pytest

from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


@pytest.mark.parametrize(
    "value, text",
    [
        (
            1,
            "0|2|rO0ABXNyAA5qYXZhLmxhbmcuTG9uZzuL5JDMjyPfAgABSgAFdmFsdWV4cgAQ"
            "amF2YS5sYW5nLk51bWJlcoaslR0LlOCLAgAAeHAAAAAAAAAAAQ==",
        ),
        (
            123.25,
            "0|2|rO0ABXNyABBqYXZhLmxhbmcuRG91YmxlgLPCSilr+wQCAAFEAAV2YWx1ZXhy"
            "ABBqYXZhLmxhbmcuTnVtYmVyhqyVHQuU4IsCAAB4cEBe0AAAAAAA",
        ),
    ],
)
def test_java_number(value, text):
    response = OperationResponse.from_string(text)

    assert response.code == OperationResponse.SUCCEED
    assert response.body == value
    assert type(response.body) is type(value)
    assert response.to_result_string() == text


def test_nested_response():
    response = OperationResponse.from_string("4|3|5|1|one|two")

    assert response.code == OperationResponse.INCORRECT_RESPONSE
    assert response.body.code == OperationResponse.UNDEFINED_ERROR
    assert response.body.body == "one|two"
    assert response.to_result_string() == "4|3|5|1|one|two"


def test_exception_with_body():
    error = OperationException(
        OperationResponse(OperationResponse.UNDEFINED_ERROR, "test")
    )

    assert str(error) == "UNDEFINED ERROR[test]"
    assert error.to_result_string() == "5|1|test"


@pytest.mark.parametrize(
    "text", ["", "-1", "x", "0|1", "0|2|!", "0|2|YWJj", "0|8|test"]
)
def test_bad_response(text):
    response = OperationResponse.from_string(text)

    assert response.code == OperationResponse.UNDEFINED_ERROR
    assert response.body == text

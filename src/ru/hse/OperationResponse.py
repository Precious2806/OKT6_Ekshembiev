import base64

import javaobj
from javaobj.constants import ClassDescFlags


class JavaNumber(javaobj.JavaObject):
    value: int | float


class OperationResponse:
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    NOT_LOGGED_RESPONSE: "OperationResponse"
    INCORRECT_SESSION_RESPONSE: "OperationResponse"
    CONNECTION_ERROR_RESPONSE: "OperationResponse"

    def __init__(self, code: int, body: object = None):
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"
        if isinstance(self.body, (int, float)):
            return f"{self.code}|2|{self._encode_number(self.body)}"
        raise ValueError("Неподдерживаемый тип ответа")

    @staticmethod
    def _encode_number(value: int | float) -> str:
        number = javaobj.JavaClass()
        number.name = "java.lang.Number"
        number.serialVersionUID = -8742448824652078965
        number.flags = ClassDescFlags.SC_SERIALIZABLE

        cls = javaobj.JavaClass()
        cls.superclass = number
        cls.flags = ClassDescFlags.SC_SERIALIZABLE
        cls.fields_names = ["value"]
        if isinstance(value, int):
            cls.name = "java.lang.Long"
            cls.serialVersionUID = 4290774380558885855
            cls.fields_types = ["J"]
        else:
            cls.name = "java.lang.Double"
            cls.serialVersionUID = -9172774392245257468
            cls.fields_types = ["D"]

        obj = JavaNumber()
        obj.classdesc = cls
        obj.value = value
        return base64.b64encode(javaobj.dumps(obj)).decode("ascii")

    @staticmethod
    def _decode_number(text: str) -> int | float:
        data = base64.b64decode(text, validate=True)
        try:
            value = javaobj.loads(data).value
        except Exception as error:
            raise ValueError("Не удалось прочитать число") from error
        if not isinstance(value, (int, float)):
            raise ValueError("В ответе ожидалось число")
        return value

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        parts = string.split("|", 2)
        try:
            code = int(parts[0])
            if code < 0:
                return cls(cls.UNDEFINED_ERROR, string)
            if len(parts) == 1:
                return cls(code)

            _, mode, body = parts
            if mode == "1":
                return cls(code, body)
            if mode == "2":
                return cls(code, cls._decode_number(body))
            if mode == "3":
                return cls(code, cls.from_string(body))
        except ValueError:
            return cls(cls.UNDEFINED_ERROR, string)
        return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is not None:
            return f"{message}[{self.body}]"
        return message


OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)

# ОКТ. Домашнее задание 6

Исправил ошибки в банковском клиенте и настроил проверки в GitHub Actions.

## Запуск

Нужны Python 3.13 и Java 17 или новее. Использовал Java 21.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

Сервер запускается сам. Для него нужен свободный порт 7000.

## Отчёт

В [Actions](https://github.com/Precious2806/OKT6_Ekshembiev/actions) нужно открыть последний запуск. Результаты есть в Summary и в архиве `static-analysis`.

Ошибки и исправления разобрал в [ANALYSIS.md](ANALYSIS.md).

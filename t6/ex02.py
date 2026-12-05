"""Задание 2. Сколько людей и сколько времени.

Запуск из корня репозитория:  python3 src/ex02.py

Функция unicode_lower и класс Median должны остаться на верхнем уровне файла:
src/run_sql.py подключает их к базе, и в заданиях 3–7 ты сможешь писать
в запросах unicode_lower(...) и MEDIAN(...).
"""

import statistics

from db import connect


def unicode_lower(text):
    """Нижний регистр для любых букв, в том числе кириллицы (str.lower() в Python работает с Unicode).

    Если в поле NULL, в функцию приходит None — возвращаем None и не падаем.
    """
    if text is None:
        return None
    return text.lower()

class Median:
    """Своя агрегатная функция MEDIAN для SQLite.

    SQLite создаёт объект этого класса на каждую группу,
    вызывает step() для каждой строки группы, а в конце — finalize().
    Пример попроще с тем же устройством — в materials/sql_start_rus.md.
    """

    def __init__(self):
        self.values = []

    def step(self, value):
        if value is not None:
            self.values.append(value)

    def finalize(self):
        if not self.values:
            return None
        return statistics.median(self.values)


def main():
    con = connect()
    con.create_function("unicode_lower", 1, unicode_lower)
    con.create_aggregate("MEDIAN", 1, Median)

    print("1. Строк в справочнике и людей")
    print(con.execute("SELECT COUNT(*), COUNT(DISTINCT login) FROM agents").fetchone())

    print("1a. Какая строка лишняя")
    for row in con.execute(
            "SELECT id, login, team, hired_at, COUNT(*) FROM agents GROUP BY 1, 2, 3, 4 HAVING COUNT(*) > 1"):
        print(row)


    print("2. Смены, где меньше 6 человек")
    for row in con.execute(
            "SELECT team, COUNT(DISTINCT login) FROM agents GROUP BY 1 HAVING COUNT(DISTINCT login) < 6"):
        print(row)

    print("3. Каналы в сырой выгрузке: lower()")
    for row in con.execute("SELECT lower(channel), COUNT(*) FROM tickets GROUP BY 1 ORDER BY 1"):
        print(row)

    print("3a. Каналы в сырой выгрузке: unicode_lower()")
    for row in con.execute("SELECT unicode_lower(channel), COUNT(*) FROM tickets GROUP BY 1 ORDER BY 1"):
        print(row)

    print("4. Время обработки до апреля: среднее и медиана")
    print(con.execute("SELECT ROUND(AVG(handle_min), 1), MEDIAN(handle_min) FROM clean WHERE period = 'до'").fetchone())

    print("5. Медиана: SQL и Python")
    med_sql = con.execute("SELECT MEDIAN(handle_min) FROM clean WHERE period = 'до'").fetchone()[0]
    vals = [r[0] for r in con.execute("SELECT handle_min FROM clean WHERE period = 'до' AND handle_min IS NOT NULL")]
    print(f"{med_sql:g} {statistics.median(vals):g}")


if __name__ == "__main__":
    main()

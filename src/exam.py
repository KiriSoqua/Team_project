"""Задание 3. Экзамен: разговор с человеком и итог.

Запуск из корня репозитория:  python3 src/exam.py

Функция main в конце файла уже соединяет части экзамена: загружает вопросы,
спрашивает имя, задаёт вопросы по лесенке, подводит итог и записывает результат.
Тела остальных функций этого файла пока простейшие — их пишет тот, кто взял
Задание 3. Как должен выглядеть экран — materials/screen_rus.md.

Этот файл — точка входа: печатает только он.
"""

import sys

import answers
import bank
import ladder

TEAM = "datasets/team.csv"
BANK = "datasets/bank.csv"
RESULTS = "results.csv"
MAX_QUESTIONS = 10


def load_questions():
    """Все вопросы экзамена одним списком: сначала из TEAM, потом из BANK.

    Если файла нет, ошибку FileNotFoundError здесь не перехватывай:
    её перехватывает main.

    Пока тело простейшее: только выданные вопросы.
    """
    team_questions, _ = bank.load_bank(TEAM)
    bank_questions, _ = bank.load_bank(BANK)
    return team_questions + bank_questions


def read_line():
    """Прочитать одну строку, которую ввёл человек.

    Возвращает строку без перевода строки в конце. Если ввод закончился
    (Ctrl+D), возвращает None.

    Пока тело простейшее: конец ввода не отличается от пустой строки.
    """
    line = sys.stdin.readline()
    if line == "":
        return None
    return line.rstrip("\n")


def show_question(number, question):
    """Показать вопрос с номером number, как в materials/screen_rus.md.

    Пока тело простейшее: только текст и варианты.
    """
    print(f"Вопрос {number} из {MAX_QUESTIONS}")
    for line in bank.question_lines(question):
        print(line)
    if question["type"] == "один":
        print("Введи номер варианта.")
    elif question["type"] == "несколько":
        print("Введи номера всех верных вариантов через запятую.")
    elif question["type"] == "короткий":
        print("Напиши ответ.")


def show_result(result):
    """Показать результат ответа: «Верно.», «Неверно.» или «Нет ответа.».

    Пока тело простейшее: результат как есть.
    """
    print(result.capitalize() + ".")


def final_level(history):
    """Итоговый уровень по правилу последнего правильного ответа.

    history — список пар (уровень вопроса, результат) в порядке экзамена,
    например [(1, "верно"), (2, "неверно"), (1, "верно")].

    Возвращает уровень последнего вопроса с результатом "верно"
    или None, если верных ответов не было.

    Пока тело простейшее: всегда None.
    """
    for level, result in reversed(history):
        if result == "верно":
            return level
    return None


def final_lines(level, history):
    """Строки итога: «Итог: …» и «Почему: …», как в materials/screen_rus.md.

    level — итоговый уровень или None.

    Пока тело простейшее: только первая строка.
    """
    if level is None:
        return [
            "Итог: не определён.",
            "Почему: ни одного правильного ответа.",
        ]
    return [
        f"Итог: уровень {level}.",
        f"Почему: последний правильный ответ — на уровне {level}.",
    ]


def stable_level(history):
    """Задание 6 (дополнительное). Самый высокий уровень, где у человека
    хотя бы два верных ответа, или None.
    """
    count = 0
    lik = []
    for i in range(1, 6):
        count = 0
        for level, result in history:
            if level == i and result == "верно":
                count = count + 1
                if count == 2:
                    lik.append(i)
    if lik != []:
        lik = max(lik)
        level = lik
        return level
    else:
        return None


def stable_lines(level, history):
    if level is None or history is None:
        return [
            "Итог: не определён.",
            "Почему: нет уровня хотя бы с двумя правильными ответами.",
        ]
    else:
        count1 = 0
        count2 = 0

        for level1, result in history:
            if level == level1 and result == "верно":
                count1 = count1 + 1
            elif level == level1 and result == "неверно":
                count2 = count2 + 1

        if level != 5:
            level_up = level + 1
            count3 = 0
            count4 = 0

            for level1, result in history:
                if level_up == level1 and result == "верно":
                    count3 = count3 + 1
                elif level_up == level1 and result == "неверно":
                    count4 = count4 + 1

            if count3 == 0:
                return [
                    f"Итог: уровень {level}.",
                    (
                        f"Почему: уровень {level} — самый высокий, где у тебя {count1} "
                        f"верных ответа ({count1} из {count1+count2}). "
                        f"На уровне {level_up} верных ответов нет ({count3} из {count3+count4})."
                    ),
                ]
            else:
                return [
                    f"Итог: уровень {level}.",
                    (
                        f"Почему: уровень {level} — самый высокий, где у тебя {count1} "
                        f"верных ответа ({count1} из {count1+count2}). "
                        f"На уровне {level_up} верных ответов({count3} из {count3+count4})."
                    ),
                ]

        else:
            return [
                f"Итог: уровень {level}.",
                (
                    f"Почему: уровень {level} — самый высокий, где у тебя {count1} "
                    f"верных ответа ({count1} из {count1+count2})."
                ),
            ]


def save_result(name, level, asked, correct):
    """Дописать строку «имя;уровень;задано;верно» в конец файла RESULTS.

    level — число или None; при None в поле уровня пишется «не определён».

    Пока тело простейшее: ничего не записывается.
    """
    level_str = "не определён" if level is None else str(level)
    with open(RESULTS, "a", encoding="utf-8") as f:
        f.write(f"{name};{level_str};{asked};{correct}\n")
    return None


def main():
    try:
        questions = load_questions()
    except FileNotFoundError as error:
        print("Файл не найден: %s" % error.filename)
        return 1

    print("Как тебя зовут?")
    name = read_line()
    if name is None:
        print("Экзамен не начат.")
        return 0
    name = name.replace(";", " ").strip() or "без имени"

    stable = "--stable" in sys.argv
    level = ladder.START_LEVEL
    asked = []
    history = []
    while len(asked) < MAX_QUESTIONS:
        question = ladder.pick_question(questions, level, asked)
        if question is None:
            break
        asked.append(question["id"])
        print()
        show_question(len(asked), question)
        raw = read_line()
        result = answers.check_answer(question, raw if raw is not None else "")
        show_result(result)
        history.append((question["level"], result))
        level = ladder.next_level(question["level"], result)
        if raw is None:
            break

    if stable:
        result_level = stable_level(history)
        lines = stable_lines(result_level, history)
    else:
        result_level = final_level(history)
        lines = final_lines(result_level, history)
    print()
    for line in lines:
        print(line)
    correct = 0
    for _, result in history:
        if result == "верно":
            correct += 1
    save_result(name, result_level, len(asked), correct)
    return 0


if __name__ == "__main__":
    sys.exit(main())

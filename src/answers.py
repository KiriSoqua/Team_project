"""Задание 1. Проверка ответа.

Этот модуль ничего не печатает: он возвращает результат, а печатает exam.py.
Название функции и то, что она принимает, менять нельзя: её вызывают exam.py
и тесты. Меняй тело функции.
"""


def check_answer(question, raw):
    """Верно ли ответил человек.

    question — вопрос из банка (словарь, как в bank.py);
    raw — строка, которую ввёл человек.

    Возвращает одну из трёх строк: "верно", "неверно" или "нет ответа".
    """
    answer = raw.strip()
    if not answer:
        return "нет ответа"

    q_type = question["type"]
    correct = question["answer"]

    if q_type == "один":
        if answer == correct.strip():
            return "верно"
        return "неверно"

    if q_type == "несколько":
        user_parts = [part.strip() for part in answer.split(",")]
        correct_parts = [part.strip() for part in correct.split(",")]
        if sorted(user_parts) == sorted(correct_parts):
            return "верно"
        return "неверно"

    if q_type == "короткий":
        valid_forms = [form.strip().lower() for form in correct.split("|")]
        if answer.lower() in valid_forms:
            return "верно"
        return "неверно"

    return "неверно"

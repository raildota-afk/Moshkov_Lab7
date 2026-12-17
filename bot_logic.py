
from datetime import date, datetime
from zoneinfo import ZoneInfo
from conference_search import search_conferences

class ConferenceRadarBot:

    def __init__(self):
        self.sessions = {}

    def new_session(self):
        return {
            "topic": "",
            "deadline_until": None,
            "status": "любой",
            "fee": "любая",
            "results": [],
            "offset": 0,
            "search_date": None
        }

    def get_session(self, user_id):
        if user_id not in self.sessions:
            self.sessions[user_id] = self.new_session()
        return self.sessions[user_id]

    def clear_results(self, session):
        session["results"] = []
        session["offset"] = 0
        session["search_date"] = None

    def show_filters(self, session):
        return (
            "ТЕКУЩИЕ УСЛОВИЯ ПОИСКА\n"
            f"Направление: {session['topic'] or 'любое'}\n"
            f"Дедлайн до: "
            f"{session['deadline_until'] or 'не задан'}\n"
            f"Статус: {session['status']}\n"
            f"Стоимость: {session['fee']}"
        )

    def help_text(self):
        return (
            "MOSHKOV CONFERENCE RADAR\n\n"
            "Команды бота:\n"
            "/start — главное меню\n"
            "/help — список команд\n"
            "/filters — текущие условия\n"
            "/topic полимеры — направление\n"
            "/deadline 31.01.2027 — крайний срок\n"
            "/status открыт — статус приёма\n"
            "/fee бесплатно — стоимость\n"
            "/search — подобрать конференции\n"
            "/next — следующие результаты\n"
            "/reset — сбросить условия\n\n"
            "Для снятия отдельного фильтра "
            "используйте слово 'любой' или 'любая'."
        )

    def format_page(self, session, today):
        results = session["results"]
        start = session["offset"]

        if start >= len(results):
            return "Больше результатов нет."

        end = min(start + 2, len(results))
        lines = [
            f"НАЙДЕНО КОНФЕРЕНЦИЙ: {len(results)}",
            f"Показаны {start + 1}–{end}\n"
        ]

        for i in range(start, end):
            c = results[i]
            days = c["days_left"]

            if days > 0:
                remaining = f"Осталось дней: {days}"
            elif days == 0:
                remaining = "Дедлайн сегодня"
            else:
                remaining = (
                    f"Дедлайн прошёл {-days} дн. назад"
                )

            lines.append(
                f"{i + 1}. {c['name']}\n"
                f"Направление: {', '.join(c['topics'])}\n"
                f"Дедлайн: {c['deadline']}\n"
                f"Тип подачи: {c['deadline_type']}\n"
                f"Статус: {c['status']}\n"
                f"Стоимость: {c['fee']}\n"
                f"{remaining}\n"
                f"Источник: {c['url']}\n"
            )

        session["offset"] = end

        if end < len(results):
            lines.append(
                "Для продолжения введите /next"
            )

        return "\n".join(lines)

    def perform_search(self, session, today):
        results = search_conferences(
            topic=session["topic"],
            deadline_until=session["deadline_until"],
            status=session["status"],
            fee=session["fee"],
            on_date=today
        )

        session["results"] = results
        session["offset"] = 0
        session["search_date"] = today

        if not results:
            return (
                "По заданным условиям конференции "
                "не найдены.\n"
                "Измените фильтры через /filters."
            )

        return self.format_page(session, today)

    def handle(self, user_id, message, on_date=None):
        today = on_date or datetime.now(
            ZoneInfo("Europe/Moscow")
        ).date()

        if isinstance(today, str):
            today = date.fromisoformat(today)

        session = self.get_session(user_id)

        message = message.strip()
        command, _, value = message.partition(" ")

        command = command.lower()
        value = value.strip()

        if command in ("/start", "/help"):
            return self.help_text()

        if command == "/filters":
            return self.show_filters(session)

        if command == "/reset":
            self.sessions[user_id] = self.new_session()
            return "Все условия поиска сброшены."

        if command == "/topic":
            if not value:
                return "Пример: /topic робототехника"

            session["topic"] = (
                "" if value.lower() in (
                    "любое", "любой", "сброс"
                ) else value
            )
            self.clear_results(session)
            return "Направление изменено."

        if command == "/deadline":
            if value.lower() in (
                "любой", "любая", "сброс"
            ):
                session["deadline_until"] = None

            else:
                try:
                    deadline = datetime.strptime(
                        value, "%d.%m.%Y"
                    ).date()
                except ValueError:
                    return (
                        "Неверная дата.\n"
                        "Пример: /deadline 31.01.2027"
                    )

                if deadline < today:
                    return "Нельзя выбрать прошедшую дату."

                session["deadline_until"] = (
                    deadline.isoformat()
                )

            self.clear_results(session)
            return "Ограничение по сроку изменено."

        if command == "/status":
            allowed = {
                "любой", "открыт",
                "закрыт", "неизвестен"
            }

            if value not in allowed:
                return (
                    "Варианты: любой, открыт, "
                    "закрыт, неизвестен."
                )

            session["status"] = value
            self.clear_results(session)
            return "Статус приёма изменён."

        if command == "/fee":
            allowed = {
                "любая", "бесплатно",
                "платно", "неизвестно"
            }

            if value not in allowed:
                return (
                    "Варианты: любая, бесплатно, "
                    "платно, неизвестно."
                )

            session["fee"] = value
            self.clear_results(session)
            return "Стоимость изменена."

        if command == "/search":
            return self.perform_search(
                session, today
            )

        if command == "/next":
            if not session["results"]:
                return (
                    "Сначала выполните поиск: /search"
                )

            # При смене даты обновляем выдачу
            if session["search_date"] != today:
                return self.perform_search(
                    session, today
                )

            return self.format_page(
                session, today
            )

        return (
            "Неизвестная команда.\n"
            "Введите /help для справки."
        )

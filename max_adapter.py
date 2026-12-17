
import requests
from bot_logic import ConferenceRadarBot

API_URL = "https://platform-api2.max.ru"


class MaxBotAdapter:

    def __init__(
        self,
        token,
        logic=None,
        http=None,
        on_date=None
    ):
        self.token = token
        self.logic = logic or ConferenceRadarBot()
        self.http = http or requests.Session()
        self.on_date = on_date

    def headers(self):
        return {
            "Authorization": self.token,
            "Content-Type": "application/json"
        }

    def send_text(self, user_id, text):
        """Отправить ответ пользователю MAX."""

        if len(text) > 4000:
            raise ValueError(
                "Превышена длина сообщения MAX"
            )

        response = self.http.post(
            API_URL + "/messages",
            params={"user_id": user_id},
            headers=self.headers(),
            json={"text": text},
            timeout=15
        )

        response.raise_for_status()
        return response.json()

    def handle_update(self, update):
        """Обработать событие MAX."""

        if update.get("update_type") != "message_created":
            return False

        message = update.get("message") or {}
        sender = message.get("sender") or {}
        body = message.get("body") or {}

        user_id = sender.get("user_id")
        text = body.get("text")

        if user_id is None or not isinstance(text, str):
            return False

        if not text.strip():
            return False

        # Передаём команду нашей логике поиска
        answer = self.logic.handle(
            user_id,
            text,
            on_date=self.on_date
        )

        # Отправляем полученный ответ
        self.send_text(user_id, answer)

        return True

    def poll_once(self, marker=None):
        """Один цикл получения сообщений MAX."""

        params = {
            "limit": 100,
            "timeout": 0,
            "types": "message_created"
        }

        if marker is not None:
            params["marker"] = marker

        response = self.http.get(
            API_URL + "/updates",
            params=params,
            headers=self.headers(),
            timeout=15
        )

        response.raise_for_status()
        payload = response.json()

        processed = 0

        for update in payload.get("updates", []):
            if self.handle_update(update):
                processed += 1

        return {
            "processed": processed,
            "marker": payload.get("marker")
        }

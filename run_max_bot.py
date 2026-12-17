
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from requests.exceptions import RequestException
from max_adapter import MaxBotAdapter


def main():
    load_dotenv(Path(__file__).with_name(".env"))

    token = os.getenv("MAX_BOT_TOKEN", "").strip()

    if not token:
        print(
            "Токен MAX не задан. "
            "Добавьте MAX_BOT_TOKEN в переменные окружения."
        )
        return 1

    bot = MaxBotAdapter(token=token)
    marker = None

    print("Moshkov Conference Radar запущен.")

    while True:
        try:
            result = bot.poll_once(marker)

            if result["marker"] is not None:
                marker = result["marker"]

            if result["processed"]:
                print(
                    "Обработано сообщений:",
                    result["processed"],
                    flush=True
                )

            time.sleep(2)

        except KeyboardInterrupt:
            print("Бот остановлен.")
            return 0

        except RequestException as error:
            print(
                "Ошибка соединения:",
                type(error).__name__,
                flush=True
            )
            time.sleep(5)

        except Exception as error:
            print(
                "Ошибка выполнения:",
                str(error),
                flush=True
            )
            return 1


if __name__ == "__main__":
    raise SystemExit(main())

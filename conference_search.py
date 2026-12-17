
import json
from pathlib import Path
from datetime import date, datetime
from zoneinfo import ZoneInfo

CATALOG_PATH = Path(__file__).with_name(
    "conferences.json"
)

def search_conferences(
    topic="",
    deadline_until=None,
    status="любой",
    fee="любая",
    on_date=None
):
    """Подбор конференций по четырём критериям."""

    today = on_date or datetime.now(
        ZoneInfo("Europe/Moscow")
    ).date()

    if isinstance(today, str):
        today = date.fromisoformat(today)

    if status not in {
        "любой", "открыт",
        "закрыт", "неизвестен"
    }:
        raise ValueError("Неизвестный статус")

    if fee not in {
        "любая", "бесплатно",
        "платно", "неизвестно"
    }:
        raise ValueError("Неизвестная стоимость")

    deadline_limit = (
        date.fromisoformat(deadline_until)
        if deadline_until else None
    )

    catalog = json.loads(
        CATALOG_PATH.read_text(encoding="utf-8")
    )

    results = []

    for conf in catalog["conferences"]:
        deadline = date.fromisoformat(
            conf["deadline"]
        )

        # После крайнего срока приём закрыт
        current_status = (
            "закрыт"
            if deadline < today
            else conf["source_status"]
        )

        # 1. Фильтр по направлению
        if topic:
            matching = any(
                topic.casefold() in t.casefold()
                for t in conf["topics"]
            )
            if not matching:
                continue

        # 2. Фильтр по сроку подачи
        if deadline_limit is not None:
            if not today <= deadline <= deadline_limit:
                continue

        # 3. Фильтр по статусу
        if status != "любой":
            if current_status != status:
                continue

        # 4. Фильтр по стоимости
        if fee != "любая":
            if conf["fee"] != fee:
                continue

        results.append({
            **conf,
            "status": current_status,
            "days_left": (deadline - today).days
        })

    # Сначала ближайшие будущие сроки
    results.sort(
        key=lambda c: (
            c["days_left"] < 0,
            c["deadline"],
            c["name"].casefold()
        )
    )

    return results

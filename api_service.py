import requests

API_BASE_URL = "https://rickandmortyapi.com/api/character"
API_TIMEOUT = 5


# Перетворення сирого JSON-об'єкта персонажа у внутрішню структуру застосунку
def _transform_character(raw: dict) -> dict:
    origin_data = raw.get("origin") or {}
    location_data = raw.get("location") or {}
    episodes = raw.get("episode") or []

    # Виділяємо номери епізодів з URL-посилань для зручного відображення
    episode_numbers = []
    for ep_url in episodes[:10]:
        parts = ep_url.rstrip("/").split("/")
        if parts and parts[-1].isdigit():
            episode_numbers.append(parts[-1])

    return {
        "external_id": raw.get("id"),
        "name": raw.get("name", "Невідомий персонаж"),
        "status": raw.get("status", "unknown"),
        "species": raw.get("species", "Unknown"),
        "gender": raw.get("gender", "Unknown"),
        "origin": origin_data.get("name", "Unknown"),
        "location": location_data.get("name", "Unknown"),
        "image_url": raw.get("image", ""),
        "episodes_count": len(episodes),
        "episode_numbers": episode_numbers
    }


# Пошук персонажів через зовнішній Rick and Morty API
def search_characters(name: str = "", status: str = "", page: int = 1):
    params = {"page": page}
    if name:
        params["name"] = name
    if status:
        params["status"] = status

    response = requests.get(API_BASE_URL, params=params, timeout=API_TIMEOUT)

    # Rick and Morty API повертає 404, якщо за фільтром нічого не знайдено
    if response.status_code == 404:
        return [], {"count": 0, "pages": 0, "current_page": 1}

    response.raise_for_status()
    payload = response.json()

    raw_results = payload.get("results", [])
    info = payload.get("info", {})

    characters = [_transform_character(item) for item in raw_results]
    meta = {
        "count": info.get("count", len(characters)),
        "pages": info.get("pages", 1),
        "current_page": page
    }
    return characters, meta


# Отримання детальної інформації про одного персонажа за його ID в API
def get_character_details(external_id: int):
    url = f"{API_BASE_URL}/{external_id}"
    response = requests.get(url, timeout=API_TIMEOUT)

    if response.status_code == 404:
        return None

    response.raise_for_status()
    raw = response.json()
    return _transform_character(raw)

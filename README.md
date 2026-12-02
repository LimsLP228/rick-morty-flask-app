# Інтеграційний вебзастосунок на базі Rick and Morty API (Flask + SQLite + REST API)

Самостійна робота з дисципліни **«Вебпрограмування, вебдизайн та управління контентом»**.  
**Студент:** Олександр Черновол (група 302)  
**Викладач:** Максим Салютін  
**Обраний варіант:** Варіант 7 — *Rick and Morty API* (`https://rickandmortyapi.com/`)

---

## Опис проєкту

Вебзастосунок дозволяє шукати персонажів всесвіту *Rick and Morty* через відкритий зовнішній REST API, переглядати детальну інформацію про кожного персонажа, зберігати вибрані записи до локальної бази даних **SQLite** для автономного доступу, виконувати локальний SQL-пошук, фільтрацію, сортування, редагування та видалення, а також взаємодіяти з даними через власний програмний **REST API**.

### Використаний публічний API та політика використання
- **Сервіс:** [The Rick and Morty API](https://rickandmortyapi.com/)
- **Документація:** [https://rickandmortyapi.com/documentation](https://rickandmortyapi.com/documentation)
- **Використані ендпоінти:**
  - `GET https://rickandmortyapi.com/api/character/?name={name}&status={status}&page={page}`
  - `GET https://rickandmortyapi.com/api/character/{id}`
- **Обмеження та політика використання:** публічний безкоштовний API без обов'язкової реєстрації або API-ключа. Розповсюджується за принципом відкритого доступу (*fair use*) із лімітом приблизно до 10 000 запитів на добу з однієї IP-адреси; при перевищенні частоти запитів сервер повертає статус `429 Too Many Requests`. У застосунку встановлено таймаут очікування `5 секунд` та повну обробку помилок з'єднання.

---

## Структура проєкту

```text
sr_rick_morty_app/
├── app.py                     # Маршрути вебзастосунку (Jinja2) та власного REST API (JSON)
├── api_service.py             # Модуль запитів до зовнішнього Rick and Morty API та трансформації даних
├── database.py                # Модуль роботи з SQLite (параметризовані SQL-запити)
├── database.db                # Файл бази даних SQLite (створюється автоматично)
├── requirements.txt           # Залежності Python (Flask, requests)
├── README.md                  # Документація проєкту
├── static/
│   └── style.css              # Чисте оформлення інтерфейсу
└── templates/
    ├── base.html              # Базовий шаблон зі спільною навігацією
    ├── index.html             # Головна сторінка з формою пошуку
    ├── results.html           # Картки результатів пошуку з пагінацією
    ├── character_detail.html  # Детальна сторінка персонажа
    ├── saved.html             # Локально збережені персонажі + SQL-фільтрація
    ├── edit.html              # Форма редагування локального запису
    └── history.html           # Історія пошукових запитів
```

---

## Схема бази даних SQLite (`database.db`)

1. **Таблиця `saved_characters`** (основне сховище):
   - `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`) — внутрішній первинний ключ;
   - `external_id` (`INTEGER UNIQUE`) — ідентифікатор персонажа у Rick and Morty API (захист від дублікатів);
   - `name` (`TEXT NOT NULL`) — ім'я персонажа;
   - `status` (`TEXT NOT NULL`) — статус (`Alive`, `Dead`, `Unknown`);
   - `species` (`TEXT NOT NULL`) — вид персонажа;
   - `gender` (`TEXT`) — стать;
   - `origin` (`TEXT`) — планета/вимір походження;
   - `location` (`TEXT`) — поточна локація;
   - `image_url` (`TEXT`) — посилання на аватар;
   - `episodes_count` (`INTEGER`) — кількість епізодів;
   - `notes` (`TEXT`) — нотатка користувача;
   - `created_at` (`TEXT`) — дата збереження.

2. **Таблиця `search_history`** (індивідуальна функція журналу пошуків):
   - `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`);
   - `query_name` (`TEXT`);
   - `query_status` (`TEXT`);
   - `results_count` (`INTEGER`);
   - `created_at` (`TEXT`).

---

## Власний REST API (`/api/characters`)

Усі ендпоінти повертають виключно JSON та коректні HTTP-коди (`200`, `201`, `400`, `404`):

| Метод | Шлях | Опис |
|---|---|---|
| `GET` | `/api/characters` | Список збережених персонажів (підтримує SQL-фільтрацію `?q=...&status=...&sort=...`) |
| `GET` | `/api/characters/<id>` | Отримання одного персонажа за локальним ID (`200` або `404`) |
| `POST` | `/api/characters` | Створення нового персонажа в БД (`201 Created` або `400 Bad Request`) |
| `PATCH` | `/api/characters/<id>` | Часткове оновлення полів персонажа (`200` або `400`/`404`) |
| `DELETE` | `/api/characters/<id>` | Видалення персонажа з бази (`200` або `404`) |

---

## Інструкція запуску

1. Встановити залежності:
   ```bash
   pip install -r requirements.txt
   ```
2. Запустити Flask-сервер:
   ```bash
   python app.py
   ```
3. Відкрити у браузері: `http://127.0.0.1:5000/`

### Приклади перевірки REST API (Postman / curl)

```bash
# Отримати живих персонажів
curl "http://127.0.0.1:5000/api/characters?status=alive"

# Створити персонажа
curl -X POST http://127.0.0.1:5000/api/characters \
  -H "Content-Type: application/json" \
  -d '{"name": "Morty Smith", "status": "Alive", "species": "Human", "location": "Earth"}'
```

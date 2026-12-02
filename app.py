from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import requests
import api_service
import database

app = Flask(__name__)
app.secret_key = "rick_morty_sr_secret_key"

VALID_STATUSES = ("alive", "dead", "unknown")

# Ініціалізація бази даних при старті застосунку
database.create_database()


# ========================================================
# ВЕБІНТЕРФЕЙС (HTML + JINJA2)
# ========================================================

# Головна сторінка з формою пошуку персонажів
@app.route("/")
def home():
    return render_template("index.html")


# Пошук персонажів через зовнішній Rick and Morty API
@app.route("/search")
def search():
    name = request.args.get("name", "").strip()
    status = request.args.get("status", "").strip().lower()
    page_raw = request.args.get("page", "1").strip()

    # Валідація порожнього запиту
    if not name and not status:
        return render_template(
            "index.html",
            error="Будь ласка, введіть ім'я персонажа або оберіть статус для пошуку."
        )

    # Валідація допустимого статусу
    if status and status not in VALID_STATUSES:
        return render_template(
            "index.html",
            error="Некоректний параметр статусу. Доступні значення: Alive, Dead, Unknown."
        )

    # Валідація номера сторінки
    if not page_raw.isdigit() or int(page_raw) <= 0:
        return render_template(
            "index.html",
            error="Номер сторінки повинен бути додатним цілим числом."
        )
    page = int(page_raw)

    # Запит до зовнішнього API з перехопленням помилок мережі
    try:
        characters, meta = api_service.search_characters(name=name, status=status, page=page)
    except requests.exceptions.Timeout:
        return render_template(
            "index.html",
            error="Перевищено час очікування відповіді від зовнішнього сервісу Rick and Morty API."
        )
    except requests.exceptions.RequestException:
        return render_template(
            "index.html",
            error="Не вдалося встановити з'єднання із зовнішнім сервісом Rick and Morty API."
        )
    except ValueError:
        return render_template(
            "index.html",
            error="Зовнішній API повернув некоректний формат даних."
        )

    # Фіксація запиту в історії пошуку (тільки для першої сторінки)
    if page == 1:
        database.add_search_history(name, status, meta.get("count", 0))

    # Позначення персонажів, які вже є в локальній базі даних
    for char in characters:
        char["is_saved"] = database.get_character_by_external_id(char["external_id"]) is not None

    return render_template(
        "results.html",
        characters=characters,
        meta=meta,
        name=name,
        status=status
    )


# Детальна сторінка персонажа (отримується з API або з локальної БД)
@app.route("/character/<int:external_id>")
def character_detail(external_id):
    saved_record = database.get_character_by_external_id(external_id)

    try:
        character = api_service.get_character_details(external_id)
    except requests.exceptions.RequestException:
        character = None

    # Якщо зовнішній API недоступний, пробуємо показати локально збережені дані
    if character is None and saved_record is not None:
        character = {
            "external_id": saved_record["external_id"],
            "name": saved_record["name"],
            "status": saved_record["status"],
            "species": saved_record["species"],
            "gender": saved_record["gender"],
            "origin": saved_record["origin"],
            "location": saved_record["location"],
            "image_url": saved_record["image_url"],
            "episodes_count": saved_record["episodes_count"],
            "episode_numbers": []
        }

    if character is None:
        return render_template(
            "character_detail.html",
            error=f"Персонажа з ID={external_id} не знайдено."
        ), 404

    character["is_saved"] = saved_record is not None
    character["saved_id"] = saved_record["id"] if saved_record else None
    return render_template("character_detail.html", character=character)


# Збереження вибраного персонажа до локальної бази даних (POST)
@app.route("/save", methods=["POST"])
def save_character():
    external_id_raw = request.form.get("external_id", "").strip()
    name = request.form.get("name", "").strip()
    status = request.form.get("status", "unknown").strip()
    species = request.form.get("species", "Unknown").strip()
    gender = request.form.get("gender", "Unknown").strip()
    origin = request.form.get("origin", "Unknown").strip()
    location = request.form.get("location", "Unknown").strip()
    image_url = request.form.get("image_url", "").strip()
    episodes_raw = request.form.get("episodes_count", "0").strip()

    if not name:
        flash("Неможливо зберегти персонажа без імені.", "error")
        return redirect(url_for("home"))

    external_id = int(external_id_raw) if external_id_raw.isdigit() else None
    episodes_count = int(episodes_raw) if episodes_raw.isdigit() else 0

    # Захист від повторного збереження одного й того ж персонажа
    if external_id and database.get_character_by_external_id(external_id):
        flash(f"Персонаж «{name}» вже збережений у вашій базі даних.", "warning")
        return redirect(url_for("saved"))

    database.add_character(
        external_id=external_id,
        name=name,
        status=status,
        species=species,
        gender=gender,
        origin=origin,
        location=location,
        image_url=image_url,
        episodes_count=episodes_count
    )
    flash(f"Персонажа «{name}» успішно збережено до бази даних SQLite!", "success")
    return redirect(url_for("saved"))


# Сторінка збережених персонажів із SQL-пошуком, фільтрацією та сортуванням
@app.route("/saved")
def saved():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip().lower()
    sort_by = request.args.get("sort", "newest").strip()

    characters = database.search_saved_characters(query=q, status=status, sort_by=sort_by)
    return render_template(
        "saved.html",
        characters=characters,
        q=q,
        status=status,
        sort_by=sort_by
    )


# Редагування локально збереженого персонажа за ID
@app.route("/edit/<int:char_id>", methods=["GET", "POST"])
def edit_character(char_id):
    character = database.get_character_by_id(char_id)
    if character is None:
        return render_template(
            "edit.html",
            character=None,
            error=f"Локальний запис з ID={char_id} не знайдено."
        ), 404

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        status = request.form.get("status", "").strip()
        species = request.form.get("species", "").strip()
        location = request.form.get("location", "").strip()
        notes = request.form.get("notes", "").strip()

        if not name:
            return render_template("edit.html", character=character, error="Ім'я персонажа не може бути порожнім.")
        if status.lower() not in VALID_STATUSES:
            return render_template("edit.html", character=character, error="Статус має бути Alive, Dead або Unknown.")
        if not species:
            return render_template("edit.html", character=character, error="Вид (Species) не може бути порожнім.")

        database.update_character(char_id, name, status, species, location or "Unknown", notes)
        flash(f"Дані персонажа «{name}» успішно оновлено!", "success")
        return redirect(url_for("saved"))

    return render_template("edit.html", character=character)


# Видалення локально збереженого персонажа (POST)
@app.route("/delete/<int:char_id>", methods=["POST"])
def delete_character(char_id):
    character = database.get_character_by_id(char_id)
    if character is None:
        flash(f"Запис з ID={char_id} не знайдено.", "error")
        return redirect(url_for("saved"))

    database.delete_character(char_id)
    flash(f"Персонажа «{character['name']}» видалено з локальної бази.", "info")
    return redirect(url_for("saved"))


# Історія пошукових запитів
@app.route("/history")
def history():
    records = database.get_search_history()
    return render_template("history.html", history=records)


# Очищення історії пошуку
@app.route("/history/clear", methods=["POST"])
def clear_history():
    database.clear_search_history()
    flash("Історію пошукових запитів очищено.", "info")
    return redirect(url_for("history"))


# ========================================================
# ВЛАСНИЙ REST API (/api/characters) - ТІЛЬКИ JSON
# ========================================================

# Отримання списку збережених персонажів із підтримкою параметрів фільтрації
@app.route("/api/characters", methods=["GET"])
def api_get_characters():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip().lower()
    sort_by = request.args.get("sort", "newest").strip()

    if status and status not in VALID_STATUSES:
        return jsonify({
            "error": "Некоректний параметр status. Допустимі: alive, dead, unknown."
        }), 400

    rows = database.search_saved_characters(query=q, status=status, sort_by=sort_by)
    return jsonify([dict(row) for row in rows]), 200


# Отримання одного персонажа за внутрішнім ID
@app.route("/api/characters/<int:char_id>", methods=["GET"])
def api_get_character(char_id):
    row = database.get_character_by_id(char_id)
    if row is None:
        return jsonify({"error": f"Персонажа з ID={char_id} не знайдено."}), 404
    return jsonify(dict(row)), 200


# Створення нового запису персонажа через REST API
@app.route("/api/characters", methods=["POST"])
def api_create_character():
    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        return jsonify({"error": "Некоректний запит. Очікується JSON-об'єкт."}), 400

    name = str(data.get("name", "")).strip()
    status = str(data.get("status", "")).strip()
    species = str(data.get("species", "")).strip()
    gender = str(data.get("gender", "Unknown")).strip() or "Unknown"
    origin = str(data.get("origin", "Unknown")).strip() or "Unknown"
    location = str(data.get("location", "Unknown")).strip() or "Unknown"
    image_url = str(data.get("image_url", "")).strip()
    notes = str(data.get("notes", "")).strip()
    external_id = data.get("external_id")
    episodes_count = data.get("episodes_count", 0)

    if not name:
        return jsonify({"error": "Поле 'name' є обов'язковим."}), 400
    if status.lower() not in VALID_STATUSES:
        return jsonify({"error": "Поле 'status' має бути Alive, Dead або Unknown."}), 400
    if not species:
        return jsonify({"error": "Поле 'species' є обов'язковим."}), 400

    if external_id is not None:
        if not isinstance(external_id, int) or external_id <= 0:
            return jsonify({"error": "Поле 'external_id' повинно бути додатним цілим числом."}), 400
        if database.get_character_by_external_id(external_id):
            return jsonify({"error": f"Персонаж із external_id={external_id} вже існує."}), 400

    if not isinstance(episodes_count, int) or episodes_count < 0:
        episodes_count = 0

    new_id = database.add_character(
        external_id=external_id,
        name=name,
        status=status.capitalize(),
        species=species,
        gender=gender,
        origin=origin,
        location=location,
        image_url=image_url,
        episodes_count=episodes_count,
        notes=notes
    )
    created = database.get_character_by_id(new_id)
    return jsonify(dict(created)), 201


# Часткове оновлення персонажа через REST API
@app.route("/api/characters/<int:char_id>", methods=["PATCH"])
def api_patch_character(char_id):
    existing = database.get_character_by_id(char_id)
    if existing is None:
        return jsonify({"error": f"Персонажа з ID={char_id} не знайдено."}), 404

    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        return jsonify({"error": "Некоректний запит. Очікується JSON-об'єкт."}), 400

    name = str(data.get("name", existing["name"])).strip()
    status = str(data.get("status", existing["status"])).strip()
    species = str(data.get("species", existing["species"])).strip()
    location = str(data.get("location", existing["location"])).strip()
    notes = str(data.get("notes", existing["notes"])).strip()

    if not name:
        return jsonify({"error": "Поле 'name' не може бути порожнім."}), 400
    if status.lower() not in VALID_STATUSES:
        return jsonify({"error": "Поле 'status' має бути Alive, Dead або Unknown."}), 400
    if not species:
        return jsonify({"error": "Поле 'species' не може бути порожнім."}), 400

    database.update_character(char_id, name, status.capitalize(), species, location or "Unknown", notes)
    updated = database.get_character_by_id(char_id)
    return jsonify(dict(updated)), 200


# Видалення персонажа через REST API
@app.route("/api/characters/<int:char_id>", methods=["DELETE"])
def api_delete_character(char_id):
    existing = database.get_character_by_id(char_id)
    if existing is None:
        return jsonify({"error": f"Персонажа з ID={char_id} не знайдено."}), 404

    database.delete_character(char_id)
    return jsonify({"message": f"Персонажа #{char_id} успішно видалено."}), 200


# Обробник неіснуючих маршрутів REST API (повертає JSON замість HTML)
@app.errorhandler(404)
def handle_404(error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "API-ресурс не знайдено."}), 404
    return render_template("index.html", error="Сторінку не знайдено (помилка 404)."), 404


if __name__ == "__main__":
    app.run(debug=True, port=5000)

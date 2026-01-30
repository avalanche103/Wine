"""Веб-приложение учёта вина."""
from datetime import datetime, date
from flask import Flask, render_template, redirect, url_for, request, flash
import config as config_module
from models import db, Cellar, Bottle, Consumption
from forms import CellarForm, BottleForm, ConsumptionForm

app = Flask(__name__)
app.config.from_object(config_module)
db.init_app(app)


def migrate_bottles_table():
    """Добавить новые колонки в таблицу bottles, если их ещё нет (миграция со старой схемы)."""
    from sqlalchemy import text, inspect
    with db.engine.connect() as conn:
        inspector = inspect(db.engine)
        if "bottles" not in inspector.get_table_names():
            return
        columns = [c["name"] for c in inspector.get_columns("bottles")]
        adds = []
        if "country" not in columns:
            adds.append(("country", "VARCHAR(100)"))
        if "subregion" not in columns:
            adds.append(("subregion", "VARCHAR(100)"))
        if "cost_usd" not in columns:
            adds.append(("cost_usd", "NUMERIC(10, 2)"))
        if "purchased_at" not in columns:
            adds.append(("purchased_at", "DATE"))
        if "external_rating" not in columns:
            adds.append(("external_rating", "NUMERIC(5, 2)"))
        if "market_value_usd" not in columns:
            adds.append(("market_value_usd", "NUMERIC(10, 2)"))
        if "drink_window_start" not in columns:
            adds.append(("drink_window_start", "INTEGER"))
        if "drink_window_end" not in columns:
            adds.append(("drink_window_end", "INTEGER"))
        for col_name, col_type in adds:
            conn.execute(text(f"ALTER TABLE bottles ADD COLUMN {col_name} {col_type}"))
        conn.commit()


@app.cli.command("init-db")
def init_db():
    """Создать таблицы и тестовые данные."""
    db.create_all()
    if not Cellar.query.first():
        db.session.add(Cellar(name="Основная полка", description="Кухня"))
        db.session.commit()
    print("База данных инициализирована.")


@app.route("/")
def index():
    """Главная — сводка по коллекции и потреблению."""
    total_bottles = db.session.query(db.func.sum(Bottle.quantity)).scalar() or 0
    cellars = Cellar.query.all()
    recent_consumptions = (
        Consumption.query.order_by(Consumption.consumed_at.desc()).limit(10).all()
    )
    return render_template(
        "index.html",
        total_bottles=total_bottles,
        cellars=cellars,
        recent_consumptions=recent_consumptions,
    )


# ——— Места хранения ———
@app.route("/cellars")
def cellars_list():
    cellars = Cellar.query.all()
    return render_template("cellars_list.html", cellars=cellars)


@app.route("/cellars/add", methods=["GET", "POST"])
def cellar_add():
    form = CellarForm()
    if form.validate_on_submit():
        c = Cellar(name=form.name.data, description=form.description.data or None)
        db.session.add(c)
        db.session.commit()
        flash("Место хранения добавлено.", "success")
        return redirect(url_for("cellars_list"))
    return render_template("cellar_form.html", form=form, title="Добавить место хранения")


@app.route("/cellars/<int:id>/edit", methods=["GET", "POST"])
def cellar_edit(id):
    cellar = Cellar.query.get_or_404(id)
    form = CellarForm(obj=cellar)
    if form.validate_on_submit():
        cellar.name = form.name.data
        cellar.description = form.description.data or None
        db.session.commit()
        flash("Место хранения обновлено.", "success")
        return redirect(url_for("cellars_list"))
    return render_template("cellar_form.html", form=form, title="Редактировать место", cellar=cellar)


@app.route("/cellars/<int:id>/delete", methods=["POST"])
def cellar_delete(id):
    cellar = Cellar.query.get_or_404(id)
    if cellar.bottles.count() > 0:
        flash("Нельзя удалить место с бутылками. Сначала перенесите вино.", "error")
        return redirect(url_for("cellars_list"))
    db.session.delete(cellar)
    db.session.commit()
    flash("Место хранения удалено.", "success")
    return redirect(url_for("cellars_list"))


# ——— Бутылки (коллекция) ———
@app.route("/bottles")
def bottles_list():
    q = Bottle.query
    if request.args.get("cellar"):
        q = q.filter_by(cellar_id=request.args["cellar"])
    if request.args.get("color"):
        q = q.filter_by(color=request.args["color"])
    bottles = q.order_by(Bottle.name).all()
    cellars = Cellar.query.all()
    # Средняя оценка (звёзды) по потреблениям для каждого вина
    stars_rows = (
        db.session.query(Consumption.bottle_id, db.func.avg(Consumption.rating).label("avg_rating"))
        .filter(Consumption.rating.isnot(None))
        .group_by(Consumption.bottle_id)
        .all()
    )
    stars_by_bottle = {r.bottle_id: round(r.avg_rating, 1) for r in stars_rows}
    current_year = datetime.utcnow().year
    return render_template(
        "bottles_list.html",
        bottles=bottles,
        cellars=cellars,
        stars_by_bottle=stars_by_bottle,
        current_year=current_year,
    )


@app.route("/bottles/add", methods=["GET", "POST"])
def bottle_add():
    form = BottleForm()
    form.cellar_id.choices = [(0, "— не выбрано —")] + [
        (c.id, c.name) for c in Cellar.query.order_by(Cellar.name).all()
    ]
    if form.validate_on_submit():
        b = Bottle(
            name=form.name.data,
            producer=form.producer.data or None,
            country=form.country.data or None,
            region=form.region.data or None,
            subregion=form.subregion.data or None,
            vintage=form.vintage.data or None,
            grape=form.grape.data or None,
            color=form.color.data or None,
            quantity=form.quantity.data or 1,
            cost_usd=form.cost_usd.data,
            purchased_at=form.purchased_at.data,
            notes=form.notes.data or None,
            cellar_id=form.cellar_id.data if form.cellar_id.data else None,
            external_rating=form.external_rating.data,
            market_value_usd=form.market_value_usd.data,
            drink_window_start=form.drink_window_start.data,
            drink_window_end=form.drink_window_end.data,
        )
        db.session.add(b)
        db.session.commit()
        flash("Вино добавлено в коллекцию.", "success")
        return redirect(url_for("bottles_list"))
    return render_template("bottle_form.html", form=form, title="Добавить вино")


@app.route("/bottles/<int:id>")
def bottle_detail(id):
    bottle = Bottle.query.get_or_404(id)
    consumptions = bottle.consumptions.order_by(Consumption.consumed_at.desc()).all()
    stars_avg = (
        db.session.query(db.func.avg(Consumption.rating))
        .filter(Consumption.bottle_id == id, Consumption.rating.isnot(None))
        .scalar()
    )
    stars_avg = round(stars_avg, 1) if stars_avg is not None else None
    return render_template(
        "bottle_detail.html",
        bottle=bottle,
        consumptions=consumptions,
        stars_avg=stars_avg,
        current_year=datetime.utcnow().year,
    )


@app.route("/bottles/<int:id>/edit", methods=["GET", "POST"])
def bottle_edit(id):
    bottle = Bottle.query.get_or_404(id)
    form = BottleForm(obj=bottle)
    form.cellar_id.choices = [(0, "— не выбрано —")] + [
        (c.id, c.name) for c in Cellar.query.order_by(Cellar.name).all()
    ]
    if form.cellar_id.data is None:
        form.cellar_id.data = 0
    if form.validate_on_submit():
        bottle.name = form.name.data
        bottle.producer = form.producer.data or None
        bottle.country = form.country.data or None
        bottle.region = form.region.data or None
        bottle.subregion = form.subregion.data or None
        bottle.vintage = form.vintage.data or None
        bottle.grape = form.grape.data or None
        bottle.color = form.color.data or None
        bottle.quantity = form.quantity.data or 1
        bottle.cost_usd = form.cost_usd.data
        bottle.purchased_at = form.purchased_at.data
        bottle.notes = form.notes.data or None
        bottle.cellar_id = form.cellar_id.data if form.cellar_id.data else None
        bottle.external_rating = form.external_rating.data
        bottle.market_value_usd = form.market_value_usd.data
        bottle.drink_window_start = form.drink_window_start.data
        bottle.drink_window_end = form.drink_window_end.data
        db.session.commit()
        flash("Вино обновлено.", "success")
        return redirect(url_for("bottle_detail", id=id))
    return render_template("bottle_form.html", form=form, title="Редактировать вино", bottle=bottle)


@app.route("/bottles/<int:id>/delete", methods=["POST"])
def bottle_delete(id):
    bottle = Bottle.query.get_or_404(id)
    for c in bottle.consumptions:
        db.session.delete(c)
    db.session.delete(bottle)
    db.session.commit()
    flash("Вино удалено из коллекции.", "success")
    return redirect(url_for("bottles_list"))


# ——— Потребление ———
@app.route("/consumption")
def consumption_list():
    consumptions = (
        Consumption.query.order_by(Consumption.consumed_at.desc()).limit(100).all()
    )
    return render_template("consumption_list.html", consumptions=consumptions)


@app.route("/consumption/add", methods=["GET", "POST"])
def consumption_add():
    form = ConsumptionForm()
    bottles = Bottle.query.filter(Bottle.quantity > 0).order_by(Bottle.name).all()
    form.bottle_id.choices = [(b.id, f"{b.name} ({b.vintage or 'н/д'}) — {b.quantity} шт.") for b in bottles]
    if not form.bottle_id.choices:
        flash("Нет вина в коллекции. Сначала добавьте бутылки.", "error")
        return redirect(url_for("bottles_list"))
    if form.validate_on_submit():
        bottle = Bottle.query.get(form.bottle_id.data)
        if not bottle or bottle.quantity < form.quantity.data:
            flash("Недостаточно бутылок в коллекции.", "error")
            return render_template("consumption_form.html", form=form, title="Записать потребление")
        cons = Consumption(
            bottle_id=form.bottle_id.data,
            consumed_at=datetime.combine(form.consumed_at.data, datetime.min.time()),
            quantity=form.quantity.data,
            notes=form.notes.data or None,
            rating=form.rating.data,
        )
        bottle.quantity -= form.quantity.data
        if bottle.quantity <= 0:
            bottle.quantity = 0
        db.session.add(cons)
        db.session.commit()
        flash("Потребление записано.", "success")
        return redirect(url_for("consumption_list"))
    return render_template("consumption_form.html", form=form, title="Записать потребление")


@app.before_request
def run_migration():
    """Выполнить миграцию таблицы bottles при первом запросе (если нужно)."""
    if not hasattr(app, "_bottles_migrated"):
        with app.app_context():
            migrate_bottles_table()
        app._bottles_migrated = True


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        migrate_bottles_table()
        if not Cellar.query.first():
            db.session.add(Cellar(name="Основная полка", description="Кухня"))
            db.session.commit()
    app.run(debug=True, port=5000)

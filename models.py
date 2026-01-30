"""Модели данных для учёта вина."""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Cellar(db.Model):
    """Место хранения (полка, погреб, винный шкаф)."""
    __tablename__ = "cellars"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255))
    bottles = db.relationship("Bottle", backref="cellar", lazy="dynamic")

    def __repr__(self):
        return f"<Cellar {self.name}>"


class Bottle(db.Model):
    """Бутылка вина в коллекции."""
    __tablename__ = "bottles"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    producer = db.Column(db.String(200))
    country = db.Column(db.String(100))
    region = db.Column(db.String(100))
    subregion = db.Column(db.String(100))
    vintage = db.Column(db.Integer)
    grape = db.Column(db.String(150))
    color = db.Column(db.String(20))  # red, white, rosé, orange, sparkling
    quantity = db.Column(db.Integer, default=1)
    cost_usd = db.Column(db.Numeric(10, 2))
    purchased_at = db.Column(db.Date)
    notes = db.Column(db.Text)
    cellar_id = db.Column(db.Integer, db.ForeignKey("cellars.id"))
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    consumptions = db.relationship("Consumption", backref="bottle", lazy="dynamic")
    # Внешние параметры (парсинг/расчёт из внешних источников)
    external_rating = db.Column(db.Numeric(5, 2))  # рейтинг из источников
    market_value_usd = db.Column(db.Numeric(10, 2))  # текущая мировая цена
    drink_window_start = db.Column(db.Integer)  # год начала окна потребления
    drink_window_end = db.Column(db.Integer)  # год конца окна потребления

    @property
    def cost_total(self):
        """Стоимость: цена за бутылку * количество (для одной партии)."""
        if self.cost_usd is None:
            return None
        return float(self.cost_usd) * (self.quantity or 0)

    def drink_recommendation(self, current_year=None):
        """Рекомендация: Keep / Drink / Drink Soon / Past Peak по окну потребления."""
        if current_year is None:
            current_year = datetime.utcnow().year
        if self.drink_window_start is None or self.drink_window_end is None:
            return None
        if current_year < self.drink_window_start:
            return "Keep"
        if current_year > self.drink_window_end:
            return "Past Peak"
        years_left = self.drink_window_end - current_year
        if years_left < 1:
            return "Drink Soon"
        return "Drink"

    def __repr__(self):
        return f"<Bottle {self.name} {self.vintage}>"


class Consumption(db.Model):
    """Запись о потреблении вина."""
    __tablename__ = "consumptions"
    id = db.Column(db.Integer, primary_key=True)
    bottle_id = db.Column(db.Integer, db.ForeignKey("bottles.id"), nullable=False)
    consumed_at = db.Column(db.DateTime, default=datetime.utcnow)
    quantity = db.Column(db.Integer, default=1)
    notes = db.Column(db.Text)
    rating = db.Column(db.Integer)  # 1-5

    def __repr__(self):
        return f"<Consumption bottle_id={self.bottle_id} at {self.consumed_at}>"

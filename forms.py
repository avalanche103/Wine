"""Формы для ввода данных."""
from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, FloatField, TextAreaField, SelectField, DateField
from wtforms.validators import DataRequired, Optional, NumberRange
from datetime import date


class CellarForm(FlaskForm):
    """Форма места хранения."""
    name = StringField("Название", validators=[DataRequired(message="Введите название")])
    description = StringField("Описание", validators=[Optional()])


class BottleForm(FlaskForm):
    """Форма бутылки вина."""
    name = StringField("Название вина", validators=[DataRequired(message="Введите название")])
    producer = StringField("Производитель", validators=[Optional()])
    country = StringField("Страна", validators=[Optional()])
    region = StringField("Регион", validators=[Optional()])
    subregion = StringField("Субрегион", validators=[Optional()])
    vintage = IntegerField("Год урожая", validators=[Optional()])
    grape = StringField("Сорт винограда", validators=[Optional()])
    color = SelectField(
        "Тип",
        choices=[
            ("red", "Красное"),
            ("white", "Белое"),
            ("rosé", "Розовое"),
            ("orange", "Оранжевое"),
            ("sparkling", "Игристое"),
        ],
        validators=[Optional()],
    )
    quantity = IntegerField("Количество бутылок", default=1, validators=[NumberRange(min=0)])
    cost_usd = FloatField("Стоимость ($)", validators=[Optional(), NumberRange(min=0)])
    purchased_at = DateField("Дата приобретения", validators=[Optional()])
    notes = TextAreaField("Заметки", validators=[Optional()])
    cellar_id = SelectField("Место хранения", coerce=int, validators=[Optional()])
    # Внешние параметры (парсинг / ручной ввод)
    external_rating = FloatField("Rating (внешний)", validators=[Optional(), NumberRange(min=0)])
    market_value_usd = FloatField("Market Value ($)", validators=[Optional(), NumberRange(min=0)])
    drink_window_start = IntegerField("Drink Window — начало (год)", validators=[Optional()])
    drink_window_end = IntegerField("Drink Window — конец (год)", validators=[Optional()])


class ConsumptionForm(FlaskForm):
    """Форма записи потребления."""
    bottle_id = SelectField("Вино", coerce=int, validators=[DataRequired()])
    consumed_at = DateField("Дата", default=date.today, validators=[DataRequired()])
    quantity = IntegerField("Количество бутылок", default=1, validators=[NumberRange(min=1)])
    notes = TextAreaField("Заметки", validators=[Optional()])
    rating = IntegerField("Оценка (1–5)", validators=[Optional(), NumberRange(min=1, max=5)])

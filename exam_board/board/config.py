import os


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'exam-board-secret-key')
    SQLALCHEMY_DATABASE_URI = 'sqlite:///board.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DEFAULT_CATEGORIES = ['Недвижимость', 'Транспорт', 'Электроника', 'Одежда', 'Услуги', 'Прочее']

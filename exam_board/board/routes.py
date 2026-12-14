import re

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from .auth import is_safe_next, login_required
from .extensions import db
from .models import Ad, Category, User

bp = Blueprint('main', __name__)

ID = '<int(min=1, max=2147483647):ad_id>'
PRICE_RE = re.compile(r'-?[0-9]+([.,][0-9]+)?')


def parse_ad_form(form, categories):
    title = form.get('title', '').strip()
    description = form.get('description', '').strip()
    price_raw = form.get('price', '').strip()
    category_raw = form.get('category_id', '').strip()
    errors = []

    if not title:
        errors.append('Введите заголовок объявления')
    elif len(title) > 100:
        errors.append('Заголовок не длиннее 100 символов')

    if len(description) > 2000:
        errors.append('Описание не длиннее 2000 символов')

    price = None
    if not price_raw:
        errors.append('Укажите цену')
    elif not PRICE_RE.fullmatch(price_raw):
        errors.append('Цена должна быть числом')
    else:
        price = float(price_raw.replace(',', '.'))
        if price < 0:
            errors.append('Цена не может быть отрицательной')
        elif price > 1000000000:
            errors.append('Цена слишком большая')

    by_id = {str(c.id): c for c in categories}
    category = by_id.get(category_raw)
    if category is None:
        errors.append('Выберите категорию из списка')

    data = None
    if not errors:
        data = {'title': title, 'description': description, 'price': price, 'category_id': category.id}
    return data, errors


@bp.route('/')
def index():
    ads = Ad.query.order_by(Ad.id.desc()).all()
    return render_template('index.html', ads=ads)


@bp.route(f'/ad/{ID}')
def ad_detail(ad_id):
    ad = db.get_or_404(Ad, ad_id)
    return render_template('ad.html', ad=ad)


@bp.route('/new', methods=['GET', 'POST'])
@login_required
def new_ad():
    categories = Category.query.order_by(Category.name).all()
    form = {}
    if request.method == 'POST':
        form = request.form
        data, errors = parse_ad_form(form, categories)
        if not errors:
            ad = Ad(user_id=g.user.id, **data)
            db.session.add(ad)
            db.session.commit()
            flash('Объявление опубликовано', 'success')
            return redirect(url_for('main.ad_detail', ad_id=ad.id))
        for error in errors:
            flash(error, 'error')
    return render_template('ad_form.html', form=form, categories=categories,
                           page_title='Подать объявление', submit_text='Опубликовать')


@bp.route(f'/ad/{ID}/edit', methods=['GET', 'POST'])
@login_required
def edit_ad(ad_id):
    ad = db.get_or_404(Ad, ad_id)
    if ad.user_id != g.user.id:
        abort(403)
    categories = Category.query.order_by(Category.name).all()
    form = {
        'title': ad.title,
        'description': ad.description,
        'price': ('%g' % ad.price),
        'category_id': str(ad.category_id),
    }
    if request.method == 'POST':
        form = request.form
        data, errors = parse_ad_form(form, categories)
        if not errors:
            ad.title = data['title']
            ad.description = data['description']
            ad.price = data['price']
            ad.category_id = data['category_id']
            db.session.commit()
            flash('Объявление изменено', 'success')
            return redirect(url_for('main.ad_detail', ad_id=ad.id))
        for error in errors:
            flash(error, 'error')
    return render_template('ad_form.html', form=form, categories=categories,
                           page_title='Редактировать объявление', submit_text='Сохранить')


@bp.route(f'/ad/{ID}/delete', methods=['POST'])
@login_required
def delete_ad(ad_id):
    ad = db.get_or_404(Ad, ad_id)
    if ad.user_id != g.user.id:
        abort(403)
    db.session.delete(ad)
    db.session.commit()
    flash('Объявление удалено', 'success')
    return redirect(url_for('main.index'))


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if g.user:
        return redirect(url_for('main.index'))
    username = ''
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm', '')
        errors = []

        if not username:
            errors.append('Введите логин')
        elif len(username) > 30:
            errors.append('Логин не длиннее 30 символов')
        elif User.query.filter_by(username=username).first():
            errors.append('Этот логин уже занят')

        if not password:
            errors.append('Введите пароль')
        elif len(password) < 6:
            errors.append('Пароль должен быть не короче 6 символов')
        elif len(password) > 128:
            errors.append('Пароль не длиннее 128 символов')

        if password != confirm:
            errors.append('Пароли не совпадают')

        if not errors:
            user = User(username=username)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash('Регистрация прошла успешно. Теперь войдите', 'success')
            return redirect(url_for('main.login'))
        for error in errors:
            flash(error, 'error')
    return render_template('register.html', username=username)


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if g.user:
        return redirect(url_for('main.index'))
    next_url = request.values.get('next', '')
    username = ''
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or not password:
            flash('Введите логин и пароль', 'error')
        else:
            user = User.query.filter_by(username=username).first()
            if user is None or not user.check_password(password):
                flash('Неверный логин или пароль', 'error')
            else:
                session.clear()
                session['user_id'] = user.id
                flash(f'Вы вошли как {user.username}', 'success')
                if is_safe_next(next_url):
                    return redirect(next_url)
                return redirect(url_for('main.index'))
    return render_template('login.html', username=username, next_url=next_url)


@bp.route('/logout', methods=['POST'])
def logout():
    if g.user:
        session.clear()
        flash('Вы вышли из аккаунта', 'success')
    return redirect(url_for('main.index'))

from flask import Blueprint, render_template, request, redirect, session
import psycopg2
import os
from werkzeug.security import generate_password_hash, check_password_hash
lab5 = Blueprint('lab5', __name__)
def db_connect():
    conn = psycopg2.connect(
        host='127.0.0.1',
        database='razmachnina_mm_knowledge_base',
        user='razmachnina_mm_knowledge_base',
        password=os.getenv('DB_PASSWORD')
    )
    cur = conn.cursor()
    return conn, cur


def db_close(conn, cur):
    cur.close()
    conn.close()

@lab5.route('/lab5')
def lab():
    login = session.get('login', 'anon')
    return render_template('lab5/lab5.html', login=login)

@lab5.route('/lab5/register', methods = ['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('lab5/register.html')
    
    name = request.form.get('name', '').strip()
    login = request.form.get('login')
    password = request.form.get('password')

    if not name or not login or not password:
        return render_template('lab5/register.html', error='Заполните все поля')

    conn, cur = db_connect()

    cur.execute(
        "SELECT login FROM users WHERE login = %s;",
        (login,)
    )
    if cur.fetchone():
        db_close(conn, cur)
        return render_template('lab5/register.html', error="Такой пользователь уже существует")
    
    password_hash = generate_password_hash(password)

    cur.execute(
        "INSERT INTO users (name, login, password) VALUES (%s, %s, %s);",
        (name, login, password_hash)
    )

    conn.commit()
    db_close(conn, cur)
    return render_template('lab5/success.html', login=login)

@lab5.route('/lab5/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('lab5/login.html')

    login = request.form.get('login')
    password = request.form.get('password')

    if not login or not password:
        return render_template('lab5/login.html',
                               error='Заполните все поля')

    conn, cur = db_connect()

    cur.execute("SELECT id, login, password FROM users WHERE login=%s;",
                (login,))
    user = cur.fetchone()

    db_close(conn, cur)

    if not user:
        return render_template('lab5/login.html',
                               error='Пользователь не найден')

    if not check_password_hash(user[2], password):
        return render_template('lab5/login.html',
                               error='Неверный пароль')

    session['login'] = login
    session['user_id'] = user[0]

    return render_template('lab5/success_login.html', login=login)

@lab5.route('/lab5/create', methods=['GET', 'POST'])
def create_article():
    if 'user_id' not in session:
        return redirect('/lab5/login')

    if request.method == 'GET':
        return render_template('lab5/create_article.html')

    title = request.form.get('title', '').strip()
    article_text = request.form.get('article_text', '').strip()
    is_favorite = 'is_favorite' in request.form
    is_public = 'is_public' in request.form
    
    if not title or not article_text:
        return render_template(
            'lab5/create_article.html',
            error='Заполните все поля'
        )

    if len(title) > 50:
        return render_template(
            'lab5/create_article.html',
            error='Название не должно превышать 50 символов'
        )

    conn, cur = db_connect()

    try:
        cur.execute(
            "INSERT INTO articles "
            "(user_id, title, article_text, is_favorite, is_public, likes) "
            "VALUES (%s, %s, %s, %s, %s, 0);",
            (session['user_id'], title, article_text,
            is_favorite, is_public)
        )
        conn.commit()
    finally:
        db_close(conn, cur)

    return redirect('/lab5')

@lab5.route('/lab5/list')
def articles():
    if 'user_id' not in session:
        return redirect('/lab5/login')

    conn, cur = db_connect()

    try:
        cur.execute(
            "SELECT id, title, article_text FROM articles "
            "WHERE user_id = %s ORDER BY id;",
            (session['user_id'],)
        )
        articles = cur.fetchall()
    finally:
        db_close(conn, cur)

    return render_template('lab5/articles.html',
                           articles=articles)

@lab5.route('/lab5/logout', methods=['POST'])
def logout():
    session.pop('login', None)
    session.pop('user_id', None)
    return redirect('/lab5')

@lab5.route('/lab5/edit/<int:article_id>', methods=['GET', 'POST'])
def edit_article(article_id):
    if 'user_id' not in session:
        return redirect('/lab5/login')

    conn, cur = db_connect()

    try:
        cur.execute(
            "SELECT title, article_text FROM articles "
            "WHERE id = %s AND user_id = %s;",
            (article_id, session['user_id'])
        )
        article = cur.fetchone()

        if not article:
            return 'Статья не найдена', 404

        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            article_text = request.form.get('article_text', '').strip()
            is_favorite = 'is_favorite' in request.form
            is_public = 'is_public' in request.form

            if not title or not article_text or len(title) > 50:
                return render_template(
                    'lab5/edit_article.html',
                    article=(title, article_text),
                    error='Заполните все поля. Название — до 50 символов.'
                )

            cur.execute(
                "UPDATE articles SET title = %s, article_text = %s "
                "WHERE id = %s AND user_id = %s;",
                (title, article_text, article_id, session['user_id'])
            )
            conn.commit()
            return redirect('/lab5/list')

        return render_template(
            'lab5/edit_article.html',
            article=article
        )
    finally:
        db_close(conn, cur)

@lab5.route('/lab5/delete/<int:article_id>', methods=['POST'])
def delete_article(article_id):
    if 'user_id' not in session:
        return redirect('/lab5/login')

    conn, cur = db_connect()

    try:
        cur.execute(
            "DELETE FROM articles WHERE id = %s AND user_id = %s;",
            (article_id, session['user_id'])
        )
        conn.commit()
    finally:
        db_close(conn, cur)

    return redirect('/lab5/list')

@lab5.route('/lab5/users')
def users():
    if 'user_id' not in session:
        return redirect('/lab5/login')

    conn, cur = db_connect()

    try:
        cur.execute("SELECT login, name FROM users ORDER BY id;")
        users = cur.fetchall()
    finally:
        db_close(conn, cur)

    return render_template('lab5/users.html', users=users)

@lab5.route('/lab5/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect('/lab5/login')

    conn, cur = db_connect()

    try:
        cur.execute(
            "SELECT name, password FROM users WHERE id = %s;",
            (session['user_id'],)
        )
        user = cur.fetchone()

        if not user:
            return redirect('/lab5/login')

        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            current = request.form.get('current', '')
            password = request.form.get('password', '')
            confirm = request.form.get('confirm', '')

            if not name or len(name) > 100:
                return render_template(
                    'lab5/profile.html',
                    name=name,
                    error='Введите имя длиной до 100 символов'
                )

            if not check_password_hash(user[1], current):
                return render_template(
                    'lab5/profile.html',
                    name=name,
                    error='Неверный текущий пароль'
                )

            if password != confirm:
                return render_template(
                    'lab5/profile.html',
                    name=name,
                    error='Пароли не совпадают'
                )

            if password:
                password_hash = generate_password_hash(password)

                cur.execute(
                    "UPDATE users SET name = %s, password = %s "
                    "WHERE id = %s;",
                    (name, password_hash, session['user_id'])
                )
            else:
                cur.execute(
                    "UPDATE users SET name = %s WHERE id = %s;",
                    (name, session['user_id'])
                )

            conn.commit()

            return render_template(
                'lab5/profile.html',
                name=name,
                message='Данные успешно изменены'
            )

        return render_template(
            'lab5/profile.html',
            name=user[0] or ''
        )
    finally:
        db_close(conn, cur)
from flask import Blueprint, render_template, request, redirect, session
import psycopg2
import os
lab5 = Blueprint('lab5', __name__)

@lab5.route('/lab5')
def lab():
    login = session.get('login', 'anon')
    return render_template('lab5/lab5.html', login=login)

@lab5.route('/lab5/register', methods = ['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('lab5/register.html')
    
    login = request.form.get('login')
    password = request.form.get('password')

    if not login or not password:
        return render_template('lab5/register.html', error='Заполните все поля')
    
    conn = psycopg2.connect(
        host='127.0.0.1',
        database='razmachnina_mm_knowledge_base',
        user='razmachnina_mm_knowledge_base',
        password=os.getenv('DB_PASSWORD')
    )
    cur = conn.cursor()

    cur.execute(f"SELECT login FROM users WHERE login='{login}';")
    if cur.fetchone():
        cur.close()
        conn.close()
        return render_template('lab5/register.html', error="Такой пользователь уже существует")
    
    cur.execute(f"INSERT INTO users (login, password) VALUES ('{login}', '{password}');")
    conn.commit()
    cur.close()
    conn.close()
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

    conn = psycopg2.connect(
        host='127.0.0.1',
        database='razmachnina_mm_knowledge_base',
        user='razmachnina_mm_knowledge_base',
        password=os.getenv('DB_PASSWORD')
    )
    cur = conn.cursor()

    cur.execute("SELECT id, login, password FROM users WHERE login=%s;",
                (login,))
    user = cur.fetchone()

    cur.close()
    conn.close()

    if not user:
        return render_template('lab5/login.html',
                               error='Пользователь не найден')

    if user[2] != password:
        return render_template('lab5/login.html',
                               error='Неверный пароль')

    session['login'] = login
    session['user_id'] = user[0]

    return render_template('lab5/success_login.html', login=login)
from flask import Flask, render_template, request, redirect, session, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_connection
from config import SECRET_KEY

app = Flask(__name__)
app.secret_key = SECRET_KEY


# ---------------------- AUTH ----------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hash_pw = generate_password_hash(password)

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO users (username, password) VALUES (%s,%s) ON CONFLICT DO NOTHING;",
                    (username, hash_pw))
        conn.commit()
        cur.close(); conn.close()
        flash("Registration successful! Please login.", "success")
        return redirect('/login')
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, password FROM users WHERE username=%s;", (username,))
        user = cur.fetchone()
        cur.close(); conn.close()

        if user and check_password_hash(user[1], password):
            session['user_id'] = user[0]
            session['username'] = username
            return redirect('/')
        else:
            flash("Invalid credentials!", "danger")
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect('/login')


# ---------------------- EXPENSES ----------------------
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, title, category, amount, date FROM expenses WHERE user_id=%s ORDER BY date DESC;",
                (session['user_id'],))
    data = cur.fetchall()
    cur.execute("SELECT SUM(amount) FROM expenses WHERE user_id=%s;", (session['user_id'],))
    total = cur.fetchone()[0] or 0
    cur.close(); conn.close()

    return render_template('index.html', expenses=data, total=total, username=session['username'])


@app.route('/add', methods=['GET', 'POST'])
def add_expense():
    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':
        title = request.form['title']
        category = request.form['category']
        amount = request.form['amount']
        date = request.form['date']

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO expenses (user_id, title, category, amount, date) VALUES (%s,%s,%s,%s,%s)",
                    (session['user_id'], title, category, amount, date))
        conn.commit()
        cur.close(); conn.close()
        return redirect('/')
    return render_template('add_expense.html')


@app.route('/delete/<int:id>')
def delete_expense(id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM expenses WHERE id=%s AND user_id=%s;", (id, session['user_id']))
    conn.commit()
    cur.close(); conn.close()
    return redirect('/')


if __name__ == '__main__':
    app.run(debug=True)

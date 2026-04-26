from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"

def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, email TEXT, password TEXT)''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT, author TEXT)''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS votes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER)''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message TEXT,
        user TEXT)''')

    conn.commit()
    conn.close()


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (name,email,password) VALUES (?,?,?)",
                       (request.form['name'], request.form['email'], request.form['password']))
        conn.commit()
        conn.close()
        return redirect('/login')
    return render_template('register.html')


@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email=? AND password=?",
                       (request.form['email'], request.form['password']))
        user = cursor.fetchone()
        conn.close()
        if user:
            session['user'] = user[1]
            return redirect('/dashboard')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/')


@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')
    return render_template('dashboard.html')


@app.route('/books')
def books():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT books.id, books.title, books.author, COUNT(votes.id)
        FROM books
        LEFT JOIN votes ON books.id = votes.book_id
        GROUP BY books.id
    ''')
    books = cursor.fetchall()
    conn.close()
    return render_template('books.html', books=books)


@app.route('/add_book', methods=['GET','POST'])
def add_book():
    if 'user' not in session:
        return redirect('/login')
    if request.method == 'POST':
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO books (title,author) VALUES (?,?)",
                       (request.form['title'], request.form['author']))
        conn.commit()
        conn.close()
        return redirect('/books')
    return render_template('add_book.html')


@app.route('/vote/<int:book_id>', methods=['POST'])
def vote(book_id):
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO votes (book_id) VALUES (?)", (book_id,))
    conn.commit()
    conn.close()
    return redirect('/books')


@app.route('/winner')
def winner():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT books.title, books.author, COUNT(votes.id) as vote_count
        FROM books
        LEFT JOIN votes ON books.id = votes.book_id
        GROUP BY books.id
        ORDER BY vote_count DESC
    ''')
    rows = cursor.fetchall()
    conn.close()

    total_votes = sum(r[2] for r in rows)

    rankings = []
    for row in rows:
        percent = round((row[2] / total_votes * 100), 1) if total_votes > 0 else 0
        rankings.append({
            'title': row[0],
            'author': row[1],
            'votes': row[2],
            'percent': percent
        })

    return render_template('winner.html', rankings=rankings, total_votes=total_votes)


@app.route('/feedback', methods=['GET','POST'])
def feedback():
    if 'user' not in session:
        return redirect('/login')
    if request.method == 'POST':
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO feedback (message,user) VALUES (?,?)",
                       (request.form['message'], session['user']))
        conn.commit()
        conn.close()
        return redirect('/view_feedback')
    return render_template('feedback.html')


@app.route('/view_feedback')
def view_feedback():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM feedback")
    feedbacks = cursor.fetchall()
    conn.close()
    return render_template('view_feedback.html', feedbacks=feedbacks)


if __name__ == '__main__':
    init_db()
    app.run(debug=True)

import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, g
from datetime import date
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user

app = Flask(__name__)
app.secret_key = "rahasia_perpustakaan"
DATABASE = "database.db"

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'  # type: ignore

# ---------- Database Connection ----------
def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()

# ---------- User Model ----------
class User(UserMixin):
    def __init__(self, id, username, role):
        self.id = id
        self.username = username
        self.role = role

@login_manager.user_loader
def load_user(user_id):
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user:
        return User(user['id'], user['username'], user['role'])
    return None

# ---------- Inisialisasi Database ----------
def init_db():
    with sqlite3.connect(DATABASE) as conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            author TEXT,
            stock INTEGER
        )""")
        c.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT
        )""")
        c.execute("""
        CREATE TABLE IF NOT EXISTS borrowings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER,
            member_id INTEGER,
            borrow_date DATE,
            return_date DATE,
            FOREIGN KEY (book_id) REFERENCES books(id),
            FOREIGN KEY (member_id) REFERENCES members(id)
        )""")
        # Create users table for login system
        c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT
        )""")
        # Insert default admin user if not exists
        c.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
        if c.fetchone()[0] == 0:
            c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                     ("admin", "admin123", "admin"))
        conn.commit()

# ---------- Authentication Routes ----------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ? AND password = ?", 
                         (username, password)).fetchone()
        
        if user:
            user_obj = User(user['id'], user['username'], user['role'])
            login_user(user_obj)
            flash('Login berhasil!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Username atau password salah!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Anda telah logout!', 'info')
    return redirect(url_for('login'))

# ---------- ROUTES ----------
@app.route("/")
@login_required
def index():
    db = get_db()
    books = db.execute("SELECT COUNT(*) as total_books FROM books").fetchone()["total_books"]
    members = db.execute("SELECT COUNT(*) as total_members FROM members").fetchone()["total_members"]
    borrows = db.execute("SELECT COUNT(*) as total_borrows FROM borrowings WHERE return_date IS NULL").fetchone()["total_borrows"]
    
    # Check for overdue books (books that should have been returned but haven't)
    today = date.today()
    overdue_borrows = db.execute("""
        SELECT COUNT(*) as overdue_count 
        FROM borrowings 
        WHERE due_date < ? 
        AND return_date IS NULL
    """, (today.isoformat(),)).fetchone()["overdue_count"]
    
    return render_template("index.html", books=books, members=members, borrows=borrows, overdue_borrows=overdue_borrows)

# ---------- Buku ----------
@app.route("/books")
@login_required
def books():
    db = get_db()
    
    # Get filter and search parameters
    author_filter = request.args.get('author', '')
    search_query = request.args.get('search', '')
    
    # Build query based on filters
    if author_filter and search_query:
        data = db.execute("""
            SELECT * FROM books 
            WHERE author = ? AND title LIKE ?
            ORDER BY title
        """, (author_filter, f'%{search_query}%')).fetchall()
    elif author_filter:
        data = db.execute("""
            SELECT * FROM books 
            WHERE author = ?
            ORDER BY title
        """, (author_filter,)).fetchall()
    elif search_query:
        data = db.execute("""
            SELECT * FROM books 
            WHERE title LIKE ?
            ORDER BY title
        """, (f'%{search_query}%',)).fetchall()
    else:
        data = db.execute("SELECT * FROM books ORDER BY title").fetchall()
    
    # Get distinct authors for filter dropdown
    authors = db.execute("SELECT DISTINCT author FROM books ORDER BY author").fetchall()
    
    return render_template("books.html", books=data, authors=authors, 
                          current_author=author_filter, current_search=search_query)

@app.route("/books/add", methods=["POST"])
@login_required
def add_book():
    # Only admin can add books
    if current_user.role != 'admin':
        flash('Hanya admin yang bisa menambah buku!', 'error')
        return redirect(url_for('books'))
        
    title = request.form["title"]
    author = request.form["author"]
    stock = int(request.form["stock"])
    db = get_db()
    db.execute("INSERT INTO books (title, author, stock) VALUES (?, ?, ?)", (title, author, stock))
    db.commit()
    flash("Buku berhasil ditambahkan!", "success")
    return redirect(url_for("books"))

@app.route("/books/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit_book(id):
    # Only admin can edit books
    if current_user.role != 'admin':
        flash('Hanya admin yang bisa mengedit buku!', 'error')
        return redirect(url_for('books'))
        
    db = get_db()
    if request.method == "POST":
        title = request.form["title"]
        author = request.form["author"]
        stock = int(request.form["stock"])
        db.execute("UPDATE books SET title=?, author=?, stock=? WHERE id=?", (title, author, stock, id))
        db.commit()
        flash("Buku berhasil diupdate!", "success")
        return redirect(url_for("books"))
    else:
        book = db.execute("SELECT * FROM books WHERE id=?", (id,)).fetchone()
        if book:
            return render_template("edit_book.html", book=book)
        else:
            flash("Buku tidak ditemukan!", "error")
            return redirect(url_for("books"))

@app.route("/books/delete/<int:id>")
@login_required
def delete_book(id):
    # Only admin can delete books
    if current_user.role != 'admin':
        flash('Hanya admin yang bisa menghapus buku!', 'error')
        return redirect(url_for('books'))
        
    db = get_db()
    db.execute("DELETE FROM books WHERE id=?", (id,))
    db.commit()
    flash("Buku berhasil dihapus!", "info")
    return redirect(url_for("books"))

# ---------- Anggota ----------
@app.route("/members")
@login_required
def members():
    db = get_db()
    data = db.execute("SELECT * FROM members").fetchall()
    return render_template("members.html", members=data)

@app.route("/members/add", methods=["POST"])
@login_required
def add_member():
    # Only admin can add members
    if current_user.role != 'admin':
        flash('Hanya admin yang bisa menambah anggota!', 'error')
        return redirect(url_for('members'))
        
    name = request.form["name"]
    email = request.form["email"]
    db = get_db()
    db.execute("INSERT INTO members (name, email) VALUES (?, ?)", (name, email))
    db.commit()
    flash("Anggota berhasil ditambahkan!", "success")
    return redirect(url_for("members"))

@app.route("/members/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit_member(id):
    # Only admin can edit members
    if current_user.role != 'admin':
        flash('Hanya admin yang bisa mengedit anggota!', 'error')
        return redirect(url_for('members'))
        
    db = get_db()
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        db.execute("UPDATE members SET name=?, email=? WHERE id=?", (name, email, id))
        db.commit()
        flash("Anggota berhasil diupdate!", "success")
        return redirect(url_for("members"))
    else:
        member = db.execute("SELECT * FROM members WHERE id=?", (id,)).fetchone()
        if member:
            return render_template("edit_member.html", member=member)
        else:
            flash("Anggota tidak ditemukan!", "error")
            return redirect(url_for("members"))

# ---------- Peminjaman ----------
@app.route("/borrow")
@login_required
def borrow():
    db = get_db()
    books = db.execute("SELECT * FROM books WHERE stock > 0").fetchall()
    members = db.execute("SELECT * FROM members").fetchall()
    return render_template("borrow.html", books=books, members=members)

@app.route("/borrow/add", methods=["POST"])
@login_required
def add_borrow():
    book_id = int(request.form["book_id"])
    member_id = int(request.form["member_id"])
    due_date = request.form["due_date"]
    today = date.today()
    db = get_db()

    db.execute("INSERT INTO borrowings (book_id, member_id, borrow_date, due_date) VALUES (?, ?, ?, ?)", (book_id, member_id, today, due_date))
    db.execute("UPDATE books SET stock = stock - 1 WHERE id = ?", (book_id,))
    db.commit()
    flash("Peminjaman berhasil disimpan!", "success")
    return redirect(url_for("borrow"))

# ---------- Pengembalian ----------
@app.route("/return")
@login_required
def return_book():
    db = get_db()
    data = db.execute("""
        SELECT b.id, m.name, bo.title, b.borrow_date 
        FROM borrowings b
        JOIN books bo ON b.book_id = bo.id
        JOIN members m ON b.member_id = m.id
        WHERE b.return_date IS NULL
    """).fetchall()
    return render_template("return.html", borrowings=data)

@app.route("/return/<int:id>")
@login_required
def return_action(id):
    today = date.today()
    db = get_db()
    # ambil id buku
    row = db.execute("SELECT book_id FROM borrowings WHERE id=?", (id,)).fetchone()
    if row:
        db.execute("UPDATE borrowings SET return_date=? WHERE id=?", (today, id))
        db.execute("UPDATE books SET stock = stock + 1 WHERE id=?", (row["book_id"],))
        db.commit()
        flash("Buku telah dikembalikan!", "success")
    return redirect(url_for("return_book"))

# ---------- MAIN ----------
if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    print("Database initialized successfully")
    print("Starting Flask application...")
    app.run(debug=True, host='127.0.0.1', port=5000)
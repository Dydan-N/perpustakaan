import sqlite3

def view_database():
    # Connect to the database
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    print("=== DATABASE CONTENTS ===\n")
    
    # View books table
    print("1. BOOKS TABLE:")
    cursor.execute("SELECT * FROM books")
    books = cursor.fetchall()
    if books:
        print("ID | Title | Author | Stock")
        print("-" * 40)
        for book in books:
            print(f"{book[0]} | {book[1]} | {book[2]} | {book[3]}")
    else:
        print("No books found")
    print("\n")
    
    # View members table
    print("2. MEMBERS TABLE:")
    cursor.execute("SELECT * FROM members")
    members = cursor.fetchall()
    if members:
        print("ID | Name | Email")
        print("-" * 30)
        for member in members:
            print(f"{member[0]} | {member[1]} | {member[2]}")
    else:
        print("No members found")
    print("\n")
    
    # View borrowings table
    print("3. BORROWINGS TABLE:")
    cursor.execute("SELECT * FROM borrowings")
    borrowings = cursor.fetchall()
    if borrowings:
        print("ID | Book ID | Member ID | Borrow Date | Return Date")
        print("-" * 50)
        for borrowing in borrowings:
            print(f"{borrowing[0]} | {borrowing[1]} | {borrowing[2]} | {borrowing[3]} | {borrowing[4] or 'Not returned'}")
    else:
        print("No borrowings found")
    print("\n")
    
    # View users table
    print("4. USERS TABLE:")
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    if users:
        print("ID | Username | Role")
        print("-" * 30)
        for user in users:
            print(f"{user[0]} | {user[1]} | {user[3]}")
    else:
        print("No users found")
    print("\n")
    
    # Close connection
    conn.close()

if __name__ == "__main__":
    view_database()
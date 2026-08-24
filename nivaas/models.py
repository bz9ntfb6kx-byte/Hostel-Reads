from datetime import date, datetime

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class Book(db.Model):
    __bind_key__ = "public"
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(200), nullable=False)
    genres = db.Column(db.String(300), nullable=False, default="")
    status = db.Column(db.String(20), nullable=False, default="available")
    cover = db.Column(db.String(120), nullable=False, default="from-forest to-tan")

    holds = db.relationship("Hold", backref="book", lazy=True)

    @property
    def genre_list(self):
        return [g.strip() for g in self.genres.split(",") if g.strip()]

    @property
    def initials(self):
        parts = self.author.split()
        if not parts:
            return ""
        if len(parts) == 1:
            return parts[0][:2].upper()
        return (parts[0][0] + parts[-1][0]).upper()


class Hold(db.Model):
    __bind_key__ = "public"
    __tablename__ = "holds"

    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    roll_number = db.Column(db.String(40), nullable=False)
    reserved_on = db.Column(db.Date, nullable=False, default=date.today)
    status = db.Column(db.String(20), nullable=False, default="active")


class Student(db.Model):
    __bind_key__ = "admin"
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    roll_number = db.Column(db.String(40), unique=True, nullable=False)
    batch = db.Column(db.String(40), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    room = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)

    loans = db.relationship("Loan", backref="student", lazy=True)


class Loan(db.Model):
    __bind_key__ = "admin"
    __tablename__ = "loans"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    book_id = db.Column(db.Integer, nullable=False)
    book_title = db.Column(db.String(200), nullable=False)
    issued_on = db.Column(db.Date, nullable=False, default=date.today)
    expected_return = db.Column(db.Date, nullable=False)
    returned_on = db.Column(db.Date, nullable=True)

    @property
    def is_open(self):
        return self.returned_on is None

    @property
    def is_overdue(self):
        return self.is_open and self.expected_return < date.today()


class ContactMessage(db.Model):
    __bind_key__ = "admin"
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    roll_number = db.Column(db.String(40), nullable=True)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class Librarian(db.Model):
    __bind_key__ = "admin"
    __tablename__ = "librarians"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

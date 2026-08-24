"""Load or reset the two library databases from JSON files in /data.

Usage:
    python -m scripts.seed            # create tables and fill dummy data if empty
    python -m scripts.seed --reset    # wipe both DBs and reload dummy JSON
    python -m scripts.seed --empty    # wipe both DBs and leave them empty for production import

To import your own records later, replace data/books.json, data/students.json,
and data/transactions.json, then run: python -m scripts.seed --reset
"""

from __future__ import annotations

import argparse
import json
from datetime import date, datetime
from pathlib import Path

from nivaas import create_app
from nivaas.config import DATA_DIR
from nivaas.models import Book, ContactMessage, Hold, Librarian, Loan, Student, db


def _load_json(name: str):
    path = DATA_DIR / name
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def wipe() -> None:
    db.drop_all()
    db.create_all()


def seed_librarian(app) -> None:
    if Librarian.query.first():
        return
    desk = Librarian(username=app.config["LIBRARIAN_USERNAME"])
    desk.set_password(app.config["LIBRARIAN_PASSWORD"])
    db.session.add(desk)
    db.session.commit()


def seed_books() -> dict[str, Book]:
    by_title: dict[str, Book] = {}
    for row in _load_json("books.json"):
        book = Book(
            title=row["title"],
            author=row["author"],
            genres=", ".join(row["genres"]),
            status="available",
            cover=row.get("cover", "from-forest to-tan"),
        )
        db.session.add(book)
        by_title[book.title] = book
    db.session.commit()
    return by_title


def seed_students() -> dict[str, Student]:
    by_roll: dict[str, Student] = {}
    for row in _load_json("students.json"):
        student = Student(**row)
        db.session.add(student)
        by_roll[student.roll_number] = student
    db.session.commit()
    return by_roll


def seed_activity(books: dict[str, Book], students: dict[str, Student]) -> None:
    bundle = _load_json("transactions.json")

    for row in bundle.get("loans", []):
        student = students[row["roll_number"]]
        book = books[row["book_title"]]
        returned = date.fromisoformat(row["returned_on"]) if row.get("returned_on") else None
        loan = Loan(
            student_id=student.id,
            book_id=book.id,
            book_title=book.title,
            issued_on=date.fromisoformat(row["issued_on"]),
            expected_return=date.fromisoformat(row["expected_return"]),
            returned_on=returned,
        )
        db.session.add(loan)
        if returned is None:
            book.status = "issued"

    for row in bundle.get("holds", []):
        student = students[row["roll_number"]]
        book = books[row["book_title"]]
        hold = Hold(
            book_id=book.id,
            roll_number=student.roll_number,
            reserved_on=date.fromisoformat(row["reserved_on"]),
            status=row.get("status", "active"),
        )
        db.session.add(hold)
        if hold.status == "active":
            book.status = "reserved"

    for row in bundle.get("messages", []):
        db.session.add(
            ContactMessage(
                name=row["name"],
                email=row["email"],
                roll_number=row.get("roll_number"),
                message=row["message"],
                created_at=datetime.fromisoformat(row["created_at"]),
            )
        )

    db.session.commit()


def populate(app, empty: bool = False) -> None:
    db.create_all()
    seed_librarian(app)
    if empty:
        return
    if Book.query.first() or Student.query.first():
        return
    books = seed_books()
    students = seed_students()
    seed_activity(books, students)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Nivaas Library databases")
    parser.add_argument("--reset", action="store_true", help="Wipe both databases and reload dummy JSON")
    parser.add_argument("--empty", action="store_true", help="Wipe both databases and leave them empty")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        INSTANCE = Path(app.instance_path)
        INSTANCE.mkdir(parents=True, exist_ok=True)
        if args.reset or args.empty:
            wipe()
            populate(app, empty=args.empty)
            print("Databases reset." + (" Left empty." if args.empty else " Dummy data loaded."))
        else:
            populate(app)
            print("Databases ready.")


if __name__ == "__main__":
    main()

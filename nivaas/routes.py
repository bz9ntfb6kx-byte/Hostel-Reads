from datetime import date, datetime, timedelta
from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from nivaas.config import Config
from nivaas.models import Book, ContactMessage, Hold, Librarian, Loan, Student, db

public_bp = Blueprint("public", __name__)
desk_bp = Blueprint("desk", __name__, url_prefix="/desk")

FAQS = [
    (
        "Who can borrow?",
        "Only hostel residents with a roll number on the student register. Visitors may read in the common room but cannot take copies out.",
    ),
    (
        "How long may I keep a book?",
        "Fourteen days from the issue date. Return it at the desk or leave it in the returns tray; overdue copies block further loans.",
    ),
    (
        "What does Available / Issued / Reserved mean?",
        "Available is on the shelf tonight. Issued is with a resident. Reserved is held for someone who placed a hold — please do not take it.",
    ),
    (
        "How do I reserve a book?",
        "On the catalogue, choose Hold on an available title and enter your roll number. We check it against the student register before the hold is saved.",
    ),
    (
        "What if a book is overdue?",
        "Bring it back as soon as you can. The desk will not issue another copy until the overdue one is returned. There is no cash fine.",
    ),
    (
        "Can I donate books?",
        "Yes. Use the contact form with a donation note, or leave a labelled stack at the desk. We add titles that fit the reading room.",
    ),
    (
        "Lost or damaged copies?",
        "Tell the desk the same day. We record it against your roll number and decide whether a replacement is needed.",
    ),
]


def _student_by_roll(roll: str) -> Student | None:
    return Student.query.filter_by(roll_number=roll.strip().upper()).first() or Student.query.filter(
        db.func.lower(Student.roll_number) == roll.strip().lower()
    ).first()


def _normalize_name(value: str) -> str:
    return " ".join(value.lower().split())


@public_bp.app_context_processor
def inject_globals():
    return {"year": datetime.now().year}


@public_bp.route("/")
def home():
    available = Book.query.filter_by(status="available").order_by(Book.title).limit(6).all()
    stats = {
        "titles": Book.query.count(),
        "available": Book.query.filter_by(status="available").count(),
        "issued": Book.query.filter_by(status="issued").count(),
        "residents": Student.query.count(),
    }
    return render_template("home.html", books=available, stats=stats, active="home")


@public_bp.route("/books")
def books():
    q = request.args.get("q", "").strip()
    genre = request.args.get("genre", "").strip()
    status = request.args.get("status", "").strip()

    query = Book.query
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Book.title.ilike(like), Book.author.ilike(like)))
    if genre:
        query = query.filter(Book.genres.ilike(f"%{genre}%"))
    if status:
        query = query.filter_by(status=status)

    titles = query.order_by(Book.title).all()
    all_books = Book.query.all()
    genres = sorted({g for book in all_books for g in book.genre_list})
    return render_template(
        "books.html",
        books=titles,
        genres=genres,
        q=q,
        selected_genre=genre,
        selected_status=status,
        active="books",
    )


@public_bp.route("/books/<int:book_id>/hold", methods=["POST"])
def place_hold(book_id: int):
    book = Book.query.get_or_404(book_id)
    roll = request.form.get("roll_number", "").strip()
    if book.status != "available":
        flash("That copy is not on the shelf right now.", "error")
        return redirect(url_for("public.books"))
    student = _student_by_roll(roll)
    if not student:
        flash("That roll number is not on the hostel register. Holds are for residents only.", "error")
        return redirect(url_for("public.books"))
    existing = Hold.query.filter_by(book_id=book.id, roll_number=student.roll_number, status="active").first()
    if existing:
        flash("You already have a hold on this title.", "error")
        return redirect(url_for("public.books"))
    hold = Hold(book_id=book.id, roll_number=student.roll_number, reserved_on=date.today(), status="active")
    book.status = "reserved"
    db.session.add(hold)
    db.session.commit()
    flash(f"Hold placed for {student.name}. Collect {book.title} at the desk.", "success")
    return redirect(url_for("public.books"))


@public_bp.route("/about")
def about():
    return render_template("about.html", active="about")


@public_bp.route("/faqs")
def faqs():
    return render_template("faqs.html", faqs=FAQS, active="faqs")


@public_bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        roll = request.form.get("roll_number", "").strip()
        message = request.form.get("message", "").strip()
        if not name or not email or not message:
            flash("Name, official email, and a message are required.", "error")
            return redirect(url_for("public.contact"))
        student = Student.query.filter(db.func.lower(Student.email) == email).first()
        if not student or _normalize_name(student.name) != _normalize_name(name):
            flash("Name and official email must match a resident on the hostel register.", "error")
            return redirect(url_for("public.contact"))
        if roll and _normalize_name(roll) != _normalize_name(student.roll_number):
            flash("That roll number does not match the resident for this email.", "error")
            return redirect(url_for("public.contact"))
        db.session.add(
            ContactMessage(
                name=student.name,
                email=student.email,
                roll_number=student.roll_number,
                message=message,
            )
        )
        db.session.commit()
        flash("The desk has your note. We read every message.", "success")
        return redirect(url_for("public.contact"))
    return render_template("contact.html", active="contact")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("librarian_id"):
            return redirect(url_for("desk.login"))
        return view(*args, **kwargs)

    return wrapped


@desk_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("librarian_id"):
        return redirect(url_for("desk.overview"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        librarian = Librarian.query.filter_by(username=username).first()
        if librarian and librarian.check_password(password):
            session["librarian_id"] = librarian.id
            return redirect(url_for("desk.overview"))
        flash("Those desk credentials are not recognised.", "error")
    return render_template("desk/login.html", active="desk")


@desk_bp.route("/logout")
def logout():
    session.clear()
    flash("Signed out of the desk.", "success")
    return redirect(url_for("public.home"))


@desk_bp.route("/")
@login_required
def overview():
    open_loans = Loan.query.filter_by(returned_on=None).order_by(Loan.expected_return).all()
    holds = Hold.query.filter_by(status="active").order_by(Hold.reserved_on.desc()).all()
    notes = ContactMessage.query.order_by(ContactMessage.created_at.desc()).limit(6).all()
    students_by_roll = {s.roll_number: s for s in Student.query.all()}
    books_by_id = {b.id: b for b in Book.query.all()}
    stats = {
        "open_loans": len(open_loans),
        "holds": len(holds),
        "available": Book.query.filter_by(status="available").count(),
        "residents": Student.query.count(),
    }
    return render_template(
        "desk/overview.html",
        stats=stats,
        open_loans=open_loans[:6],
        holds=holds[:6],
        notes=notes,
        students_by_roll=students_by_roll,
        books_by_id=books_by_id,
        desk_active="overview",
    )


@desk_bp.route("/issued", methods=["GET", "POST"])
@login_required
def issued():
    if request.method == "POST":
        student_id = request.form.get("student_id")
        book_id = request.form.get("book_id")
        issued_on = date.fromisoformat(request.form["issued_on"])
        expected = date.fromisoformat(request.form["expected_return"])
        student = Student.query.get(student_id)
        book = Book.query.get(book_id)
        if not student or not book:
            flash("Choose both a resident and a title.", "error")
            return redirect(url_for("desk.issued"))
        if book.status == "issued":
            flash("That copy is already out.", "error")
            return redirect(url_for("desk.issued"))
        loan = Loan(
            student_id=student.id,
            book_id=book.id,
            book_title=book.title,
            issued_on=issued_on,
            expected_return=expected,
        )
        active_hold = Hold.query.filter_by(book_id=book.id, status="active").first()
        if active_hold:
            active_hold.status = "fulfilled"
        book.status = "issued"
        db.session.add(loan)
        db.session.commit()
        flash(f"Recorded loan of {book.title} to {student.name}.", "success")
        return redirect(url_for("desk.issued"))

    view = request.args.get("view", "open")
    loans = Loan.query.order_by(Loan.issued_on.desc()).all()
    if view == "open":
        loans = [loan for loan in loans if loan.is_open]
    elif view == "overdue":
        loans = [loan for loan in loans if loan.is_overdue]
    students = Student.query.order_by(Student.name).all()
    issuable = Book.query.filter(Book.status.in_(["available", "reserved"])).order_by(Book.title).all()
    today = date.today()
    return render_template(
        "desk/issued.html",
        loans=loans,
        view=view,
        students=students,
        issuable=issuable,
        today=today.isoformat(),
        due=(today + timedelta(days=Config.LOAN_DAYS)).isoformat(),
        desk_active="issued",
    )


@desk_bp.route("/issued/<int:loan_id>/return", methods=["POST"])
@login_required
def mark_returned(loan_id: int):
    loan = Loan.query.get_or_404(loan_id)
    loan.returned_on = date.today()
    book = Book.query.get(loan.book_id)
    if book:
        remaining = Hold.query.filter_by(book_id=book.id, status="active").first()
        book.status = "reserved" if remaining else "available"
    db.session.commit()
    flash(f"{loan.book_title} marked returned.", "success")
    return redirect(url_for("desk.issued", view=request.args.get("view", "open")))


@desk_bp.route("/reservations")
@login_required
def reservations():
    show_history = request.args.get("history") == "1"
    query = Hold.query.order_by(Hold.reserved_on.desc())
    if not show_history:
        query = query.filter_by(status="active")
    holds = query.all()
    students_by_roll = {s.roll_number: s for s in Student.query.all()}
    books_by_id = {b.id: b for b in Book.query.all()}
    return render_template(
        "desk/reservations.html",
        holds=holds,
        show_history=show_history,
        students_by_roll=students_by_roll,
        books_by_id=books_by_id,
        desk_active="reservations",
    )


@desk_bp.route("/reservations/<int:hold_id>/cancel", methods=["POST"])
@login_required
def cancel_hold(hold_id: int):
    hold = Hold.query.get_or_404(hold_id)
    hold.status = "cancelled"
    book = Book.query.get(hold.book_id)
    if book and book.status == "reserved":
        other = Hold.query.filter_by(book_id=book.id, status="active").first()
        if not other:
            book.status = "available"
    db.session.commit()
    flash("Hold cancelled.", "success")
    return redirect(url_for("desk.reservations"))


@desk_bp.route("/students")
@login_required
def students():
    residents = Student.query.order_by(Student.name).all()
    open_loans = Loan.query.filter_by(returned_on=None).all()
    loans_by_student: dict[int, list[Loan]] = {}
    for loan in open_loans:
        loans_by_student.setdefault(loan.student_id, []).append(loan)
    return render_template(
        "desk/students.html",
        residents=residents,
        loans_by_student=loans_by_student,
        desk_active="students",
    )

def test_home_and_books(client):
    home = client.get("/")
    assert home.status_code == 200
    assert b"quiet shelf" in home.data
    books = client.get("/books")
    assert books.status_code == 200
    assert b"1984" in books.data


def test_hold_rejects_unknown_roll(client, app):
    with app.app_context():
        from nivaas.models import Book

        book = Book.query.filter_by(status="available").first()
        book_id = book.id
    response = client.post(f"/books/{book_id}/hold", data={"roll_number": "99XX000"}, follow_redirects=True)
    assert b"not on the hostel register" in response.data


def test_hold_accepts_resident_roll(client, app):
    with app.app_context():
        from nivaas.models import Book

        book = Book.query.filter_by(title="Norwegian Wood").one()
        book_id = book.id
    response = client.post(f"/books/{book_id}/hold", data={"roll_number": "24CS028"}, follow_redirects=True)
    assert b"Hold placed" in response.data
    with app.app_context():
        from nivaas.models import Book

        assert Book.query.get(book_id).status == "reserved"


def test_contact_requires_matching_name_and_email(client):
    bad = client.post(
        "/contact",
        data={
            "name": "Not A Resident",
            "email": "diya@hostel.edu",
            "message": "Please ignore",
        },
        follow_redirects=True,
    )
    assert b"must match a resident" in bad.data
    good = client.post(
        "/contact",
        data={
            "name": "Diya Banerjee",
            "email": "diya@hostel.edu",
            "message": "More GATE books please.",
        },
        follow_redirects=True,
    )
    assert b"The desk has your note" in good.data


def test_desk_requires_login(client):
    assert client.get("/desk/").status_code == 302


def test_desk_login_and_overdue_view(client):
    login = client.post("/desk/login", data={"username": "desk", "password": "nivaas214"}, follow_redirects=True)
    assert login.status_code == 200
    assert b"Desk overview" in login.data
    overdue = client.get("/desk/issued?view=overdue")
    assert overdue.status_code == 200
    assert b"A Brief History of Time" in overdue.data

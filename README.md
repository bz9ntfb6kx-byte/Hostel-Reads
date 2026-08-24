# Nivaas Library

A hostel reading-room site for Nivaas: public catalogue, resident holds, and a librarian desk. Built with Flask, two SQLite databases, and **compiled** Tailwind CSS (no browser CDN compiler).

## Two databases

| File | Bind | What it stores |
| --- | --- | --- |
| `instance/public.db` | `public` | Books (title, author, genres, status) and holds |
| `instance/admin.db` | `admin` | Students, loans, contact notes, librarian login |

Holds are checked against the student register in the admin database. Contact messages are stored only when **name and official email** match a resident.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install
npm run build:css
python run.py
```

Open [http://127.0.0.1:48721](http://127.0.0.1:48721).

While changing templates, keep CSS in sync with `npm run watch:css`.

## Dummy data and production import

First start seeds both databases from JSON if they are empty.

| Command | Effect |
| --- | --- |
| `python -m scripts.seed` | Create tables; load dummy data only if empty |
| `python -m scripts.seed --reset` | Wipe both databases and reload `data/*.json` |
| `python -m scripts.seed --empty` | Wipe both databases and leave them empty |

To use real records later:

1. Replace `data/books.json`, `data/students.json`, and `data/transactions.json` with your files (same shape as the samples).
2. Run `python -m scripts.seed --reset`.

Student batches in the sample register use labels such as `bmath 1` and `bsds 2`.

## Desk login (sample)

- Username: `desk`
- Password: `nivaas214`

Try a hold with roll number `24CS028` (Siddharth Bose has no open loan). Try contact as `Diya Banerjee` / `diya@hostel.edu`.

## Pages

- `/` home and shelf highlights
- `/books` catalogue, filters, hold by roll number
- `/about` `/faqs` `/contact`
- `/desk` overview, issued books (including overdue), reservations, student register

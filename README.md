# Library Management System API (Django + DRF)

This is a small LMS API project built for interview assessment.

## Stack

- Django
- Django REST Framework
- JWT auth via `djangorestframework-simplejwt`
- SQLite (easy to run locally)
- Swagger/ReDoc using `drf-yasg`

## Quick Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## API Base

- Base URL: `http://127.0.0.1:8000/api/`
- Swagger UI: `http://127.0.0.1:8000/swagger/`
- ReDoc: `http://127.0.0.1:8000/redoc/`

## Main Endpoints

### Auth

- `POST /api/register/`
- `POST /api/token/`
- `POST /api/token/refresh/`

### Books

- `GET /api/books/`
- `GET /api/books/<id>/`
- `POST /api/books/` (librarian only)
- `PUT /api/books/<id>/` (librarian only)
- `DELETE /api/books/<id>/` (librarian only)

### Authors & Genres

- `GET /api/authors/`
- `POST /api/authors/` (librarian only)
- `GET /api/genres/`
- `POST /api/genres/` (librarian only)

### Borrow Requests

- `POST /api/borrow/` (student only)
- `GET /api/borrow/` (students: own, librarian: all)
- `PATCH /api/borrow/<id>/approve/` (librarian)
- `PATCH /api/borrow/<id>/reject/` (librarian)
- `PATCH /api/borrow/<id>/return/`

### Reviews

- `POST /api/books/<id>/reviews/`
- `GET /api/books/<id>/reviews/`

## Notes

- Book detail endpoint includes nested author and genre data.
- Book listing supports:
  - filter by `author` and `genres`
  - search by `title` and `isbn` using `?search=...`
  - ordering via `?ordering=title` or `?ordering=available_copies`
  - simple `title` filtering with `?title=...`
- Borrow request throttling is enabled (`5/day` per user on borrow viewset).
- Available copies update is handled through model signals on approve/return transitions.

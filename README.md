# Coderr Backend

REST API for **Coderr**, a freelancer platform where business users offer services in three packages (basic, standard, premium) and customer users order and review them.

Built with **Django** and the **Django REST Framework**. The frontend is a separate project and is not part of this repository.

## Tech Stack

- Python 3.12
- Django 6.1
- Django REST Framework 3.18 (token authentication)
- django-filter (filtering)
- django-cors-headers (access from the frontend)
- python-dotenv (configuration through a `.env` file)
- SQLite (development database)

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/LouKy404/Coderr_Backend.git
cd Coderr_Backend
```

### 2. Create and activate a virtual environment

```bash
python -m venv env
```

Windows (PowerShell):

```powershell
env\Scripts\activate
```

macOS / Linux:

```bash
source env/bin/activate
```

### 3. Install the dependencies

```bash
pip install -r requirements.txt
```

### 4. Create the `.env` file

Copy the example file:

```bash
cp .env.example .env
```

Generate a secret key and paste it as `SECRET_KEY` into `.env`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

| Variable | Description | Example |
|---|---|---|
| `SECRET_KEY` | Django secret key (required) | random string |
| `DEBUG` | Debug mode, also serves uploaded files | `True` |
| `ALLOWED_HOSTS` | Comma-separated host names | `localhost,127.0.0.1` |
| `DB_NAME` | File name of the SQLite database | `db.sqlite3` |
| `CORS_ALLOWED_ORIGINS` | Comma-separated frontend URLs | `http://127.0.0.1:5500,http://localhost:5500` |

The `.env` file contains secrets and is excluded from Git.

### 5. Create the database

```bash
python manage.py migrate
```

### 6. Create an admin user (optional)

```bash
python manage.py createsuperuser
```

The admin panel is available at `http://127.0.0.1:8000/admin/`.

### 7. Start the server

```bash
python manage.py runserver
```

The API is now available at `http://127.0.0.1:8000/api/`.

## Connecting the Frontend

The frontend expects the API at `http://127.0.0.1:8000/api/` (`API_BASE_URL` in the frontend's `shared/scripts/config.js`).

If the frontend runs on a different address than the default Live Server address (`127.0.0.1:5500`), add it to `CORS_ALLOWED_ORIGINS` in `.env`.

The guest login buttons of the frontend use the accounts listed in `GUEST_LOGINS` in the same `config.js`. These accounts do not exist in a new database. Register them once (customer and business type) with the frontend registration form or the registration endpoint.

## Running the Tests

```bash
python manage.py test
```

Run the tests of a single app:

```bash
python manage.py test offers_app
```

## Project Structure

```
Coderr_Backend/
├── core/            # Project settings and main URL configuration
├── auth_app/        # Registration and login
├── profile_app/     # User profiles (business / customer)
├── offers_app/      # Offers with three packages each
├── orders_app/      # Orders and order counts
├── reviews_app/     # Reviews of business users
├── base_info_app/   # Platform statistics for the start page
├── manage.py
├── requirements.txt
└── .env.example
```

Every app keeps its API code in an `api/` folder (`serializers.py`, `views.py`, `urls.py` and, where needed, `permissions.py`, `filters.py` and `pagination.py`).

## Authentication

The API uses token authentication. Registration and login return a token, which must be sent with every protected request:

```
Authorization: Token <your-token>
```

All endpoints require a token unless marked as public below.

## API Endpoints

All URLs start with `/api/` and end with a trailing slash.

### Authentication

| Method | Endpoint | Description | Access |
|---|---|---|---|
| POST | `/api/registration/` | Register a new user (`type`: `customer` or `business`) | public |
| POST | `/api/login/` | Log in and receive a token | public |

### Profiles

| Method | Endpoint | Description | Access |
|---|---|---|---|
| GET | `/api/profile/{pk}/` | Get a user profile | authenticated |
| PATCH | `/api/profile/{pk}/` | Update a profile, including the profile picture | profile owner |
| GET | `/api/profiles/business/` | List all business profiles | authenticated |
| GET | `/api/profiles/customer/` | List all customer profiles | authenticated |

The profile picture is uploaded as `multipart/form-data` in the field `file`.

### Offers

| Method | Endpoint | Description | Access |
|---|---|---|---|
| GET | `/api/offers/` | List offers (paginated) | public |
| POST | `/api/offers/` | Create an offer with exactly three packages | business users |
| GET | `/api/offers/{id}/` | Get a single offer | authenticated |
| PATCH | `/api/offers/{id}/` | Update an offer and its packages | offer owner |
| DELETE | `/api/offers/{id}/` | Delete an offer | offer owner |
| GET | `/api/offerdetails/{id}/` | Get a single package | authenticated |

Query parameters for `GET /api/offers/`:

| Parameter | Description |
|---|---|
| `creator_id` | Only offers of this user |
| `min_price` | Only offers whose cheapest package costs at least this price |
| `max_delivery_time` | Only offers whose fastest package is delivered within this many days |
| `search` | Search in title and description |
| `ordering` | `updated_at`, `min_price` (prefix `-` for descending order) |
| `page` | Page number |
| `page_size` | Offers per page (default: 6) |

### Orders

| Method | Endpoint | Description | Access |
|---|---|---|---|
| GET | `/api/orders/` | List the orders of the current user (as customer or business) | authenticated |
| POST | `/api/orders/` | Order a package (`offer_detail_id`) | customer users |
| PATCH | `/api/orders/{id}/` | Update the order status | business user of the order |
| GET | `/api/order-count/{business_user_id}/` | Number of orders in progress | authenticated |
| GET | `/api/completed-order-count/{business_user_id}/` | Number of completed orders | authenticated |

### Reviews

| Method | Endpoint | Description | Access |
|---|---|---|---|
| GET | `/api/reviews/` | List reviews | authenticated |
| POST | `/api/reviews/` | Review a business user | customer users |
| PATCH | `/api/reviews/{id}/` | Update rating and description | reviewer |
| DELETE | `/api/reviews/{id}/` | Delete a review | reviewer |

Query parameters for `GET /api/reviews/`:

| Parameter | Description |
|---|---|
| `business_user_id` | Only reviews of this business user |
| `reviewer_id` | Only reviews written by this user |
| `ordering` | `updated_at`, `rating` (prefix `-` for descending order) |

### Base Info

| Method | Endpoint | Description | Access |
|---|---|---|---|
| GET | `/api/base-info/` | Number of reviews, average rating, number of business profiles and offers | public |

## Special Features

- **Order snapshot:** When an order is created, the title, price, revisions, delivery time, features and type of the package are copied into the order. Later changes to the offer do not change existing orders.
- **Fixed package set:** An offer must be created with exactly one `basic`, one `standard` and one `premium` package. When an offer is updated, packages are matched by their `offer_type`.
- **Calculated fields:** `min_price` and `min_delivery_time` of an offer are calculated from its packages by the database, so they can be used for filtering and ordering.
- **Status-only order updates:** Only the field `status` (`in_progress`, `completed`, `cancelled`) can be changed on an order. Any other field returns `400 Bad Request`.
- **One review per business user:** A customer can review each business user only once. The rating must be between 1 and 5.
- **Public endpoints:** Registration, login, the offer list and the base info are public, because the frontend shows them before a user logs in.
- **Prices as numbers:** Decimal values such as prices are returned as numbers instead of strings (`COERCE_DECIMAL_TO_STRING = False`).

## Notes

- `db.sqlite3`, `media/` and `.env` are excluded from Git.
- Uploaded files are only served by Django while `DEBUG=True`.

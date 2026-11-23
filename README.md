# foodApp

foodApp is an online food ordering system built with Django. Users can browse food items, build a cart, pick their delivery location on a map, and pay online through eSewa or with cash on delivery.

I built it to practice a full order flow in Django, from signing up to checkout, and to work with two real integrations: a payment gateway and a maps API.

## Features

- User registration and login with Django authentication
- Browse and explore food items
- Add items to the cart, update quantities, and remove items
- Choose a delivery location on a live Google Map
- Checkout and order placement
- Pay online with eSewa or choose cash on delivery

## Tech Stack

- **Backend:** Python, Django
- **Frontend:** HTML, CSS, JavaScript
- **Database:** SQLite (Django's default)
- **Integrations:** eSewa payments, Google Maps

## Run It Locally

```bash
git clone https://github.com/Sujana-deve/foodApp.git
cd foodApp

python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000. Log in at `/admin/` and add some food items first, since the menu starts empty.

## Notes

- Payments use eSewa's sandbox, so no real money moves.
- The project runs locally and is not deployed.

## What's Next

- Real-time order tracking
- Reviews and ratings
- A better admin dashboard
- A more mobile-friendly layout

---

Built by [Sujana Sharma](https://github.com/Sujana-deve).

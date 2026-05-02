🍔 QuickBites – Food Ordering System

QuickBites is a full-stack food ordering web application built with Django and a responsive frontend using HTML, CSS, and JavaScript. It provides a smooth experience for users to browse food, manage carts, and place orders with flexible payment options.

🚀 Features
🔐 User Registration & Login (Django Authentication)
🍕 Browse and explore food items
🛒 Add to cart, update, and remove items
💳 Multiple payment options (Online & Cash on Delivery)
📍 Location selection using Map API
📦 Order placement and checkout system
🛠️ Tech Stack
Backend: Django (Python)
Frontend: HTML, CSS, JavaScript
Database: SQLite (default Django DB)
APIs: Map API for location services
⚙️ Setup Instructions
git clone https://github.com/sujana-deve/quickbites.git
cd quickbites

python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows

pip install -r requirements.txt
python manage.py migrate
python manage.py runserver

Open in browser:
http://127.0.0.1:8000/

📌 Future Improvements
Real-time order tracking
Reviews & ratings
Improved admin dashboard
Mobile-friendly enhancements

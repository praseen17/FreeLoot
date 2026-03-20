# FreeLoot

FreeLoot is a premium, modern movie and TV show streaming platform built with Python, Django, and MySQL. It features a stunning glassmorphism-inspired dark theme, advanced video playback capabilities, Google OAuth integration, and seamless payment processing via Razorpay.

## Features

- **Modern Cinematic UI**: A responsive, dark-themed UI enhanced with glassmorphism effects, hover micro-animations, and smooth transitions.
- **Custom Video Player**: HTML5 video player with robust controls, playback speed adjustments, and keyboard shortcuts (Space, Arrow keys, F).
- **Authentication**: Supports standard Email/Password accounts as well as frictionless Google OAuth login.
- **Monetization**: Integrated Razorpay gateway to support multiple subscription tiers (Free, Basic, Mid, Premium).
- **Social & Community**: Built-in spoiler-friendly threaded comments, user review system, helpful voting, and 5-star ratings.
- **Watch Progress**: Automatically saves exactly where you left off on any movie.

## Technology Stack

- **Backend Framework**: Python, Django 5.x
- **Database**: MySQL (or SQLite defaults)
- **Frontend**: Django Templates, Vanilla JavaScript, Custom CSS (No heavy CSS frameworks)
- **Payments**: Razorpay API
- **Authentication**: `django-allauth` for Google OAuth

## Installation & Local Setup

### 1. Prerequisites
- Python 3.10+
- Django 5.x
- MySQL Server (if using MySQL in production) or SQLite3 (for quick local development)

### 2. Clone the Repository
```bash
git clone https://github.com/praseen17/freeloot.git
cd freeloot
```

### 3. Setup Virtual Environment
```bash
python -m venv venv
# On Windows
venv\Scripts\activate
# On macOS/Linux
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Environment Variables
Create a `.env` file in the root of the project (next to `manage.py`) with the following keys:
```ini
DEBUG=True
SECRET_KEY=your_django_secret_key

# Database (optional if using sqlite)
DB_NAME=freeloot
DB_USER=root
DB_PASSWORD=password
DB_HOST=localhost

# Google OAuth
GOOGLE_CLIENT_ID=your_google_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_google_client_secret

# Razorpay Keys
RAZORPAY_KEY_ID=rzp_test_YourKeyHere
RAZORPAY_KEY_SECRET=YourSecretHere
```

### 6. Database Setup
```bash
python manage.py makemigrations
python manage.py migrate
```

### 7. Create Superuser (Admin)
```bash
python manage.py createsuperuser
```

### 8. Run the Server
```bash
python manage.py runserver 8000
```
Visit `http://localhost:8000` to see the site.

---

## Testing Credentials

If you wish to test the site locally using dummy accounts without registering real emails, you can easily use Django's local admin panel to generate accounts.

**Admin Credentials:**
- Navigate to `http://localhost:8000/admin/`
- Login using the details you created via `createsuperuser`

**Test User Accounts:**
- For quick front-end testing, simply register natively with fake info:
  - **Email**: `testuser@freeloot.app`
  - **Password**: `freelootTEST123`

**Razorpay Test Mode:**
When subscribing to a premium plan via Razorpay locally, use Razorpay's official test cards to simulate successful transactions:
- **Card**: Valid Indian Number or `4111 1111 1111 1111`
- **CVV**: `123`
- **Expiry**: Any future date (e.g. `12/28`)
- **OTP**: Any random number (e.g. `123456`) when the Razorpay prompt asks for Bank OTP.

## Video Player Keyboard Shortcuts
The player automatically hooks into your keyboard for seamless control:
- **`Space`/`K`**: Play / Pause
- **`Arrow Right`**: Fast Forward 10 Seconds
- **`Arrow Left`**: Rewind 10 Seconds
- **`Arrow Up`**: Volume Up 
- **`Arrow Down`**: Volume Down
- **`F`**: Toggle Fullscreen

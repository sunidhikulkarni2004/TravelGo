"""
TravelGo – Flask Application Entry Point
All routes, authentication, and request handling lives here.
"""
import os
import json
import logging
from datetime import datetime, timezone

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, jsonify)
from flask_login import (LoginManager, UserMixin, login_user, logout_user,
                          login_required, current_user)
from dotenv import load_dotenv

load_dotenv()

from config import config
from services import dynamodb_service as db_svc
from services import sns_service as sns_svc
from models.booking_model import build_transport_booking, build_hotel_booking

# ─── App setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
env = os.environ.get('FLASK_ENV', 'development')
app.config.from_object(config[env])

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s %(name)s: %(message)s'
)
logger = logging.getLogger('travelgo')

# Flask-Login
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'


# ─── User class (Flask-Login compatible) ──────────────────────────────────────
class User(UserMixin):
    def __init__(self, user_dict: dict):
        self.id = user_dict['UserID']
        self.name = user_dict['Name']
        self.email = user_dict['Email']


@login_manager.user_loader
def load_user(user_id: str):
    user_dict = db_svc.get_user_by_id(user_id)
    if user_dict:
        return User(user_dict)
    return None


# ─── Context processors ───────────────────────────────────────────────────────
@app.context_processor
def inject_now():
    from config import Config
    return {'now': datetime.now(timezone.utc), 'config': Config}


# ══════════════════════════════════════════════
#  HOME
# ══════════════════════════════════════════════
@app.route('/')
def index():
    return render_template('index.html')


# ══════════════════════════════════════════════
#  AUTHENTICATION
# ══════════════════════════════════════════════
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if not all([name, email, password, confirm]):
            flash('All fields are required.', 'error')
            return render_template('register.html')

        if password != confirm:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('register.html')

        try:
            user_dict = db_svc.create_user(name, email, password)
            user = User(user_dict)
            login_user(user)
            flash(f'Welcome aboard, {name}! Your account is ready.', 'success')
            return redirect(url_for('dashboard'))
        except ValueError as e:
            flash(str(e), 'error')

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        user_dict = db_svc.get_user_by_email(email)
        if user_dict and db_svc.verify_password(user_dict, password):
            user = User(user_dict)
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            flash(f'Welcome back, {user.name}!', 'success')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'error')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ══════════════════════════════════════════════
#  DASHBOARD
# ══════════════════════════════════════════════
@app.route('/dashboard')
@login_required
def dashboard():
    bookings = db_svc.get_user_bookings(current_user.id)
    recent = sorted(bookings, key=lambda b: b.get('CreatedAt', ''), reverse=True)[:3]
    return render_template('dashboard.html', user=current_user, recent_bookings=recent)


# ══════════════════════════════════════════════
#  SEARCH ROUTES
# ══════════════════════════════════════════════
@app.route('/search/bus', methods=['GET', 'POST'])
@login_required
def bus_search():
    results = []
    query = {}
    if request.method == 'POST':
        source = request.form.get('source', '').strip()
        destination = request.form.get('destination', '').strip()
        date = request.form.get('date', '').strip()
        query = {'source': source, 'destination': destination, 'date': date}
        results = db_svc.search_transport('bus', source, destination, date)
        if not results:
            flash(f'No buses found from {source} to {destination}. Try different dates or cities.', 'info')
    return render_template('bus_search.html', results=results, query=query)


@app.route('/search/train', methods=['GET', 'POST'])
@login_required
def train_search():
    results = []
    query = {}
    if request.method == 'POST':
        source = request.form.get('source', '').strip()
        destination = request.form.get('destination', '').strip()
        date = request.form.get('date', '').strip()
        query = {'source': source, 'destination': destination, 'date': date}
        results = db_svc.search_transport('train', source, destination, date)
        if not results:
            flash(f'No trains found from {source} to {destination}.', 'info')
    return render_template('train_search.html', results=results, query=query)


@app.route('/search/flight', methods=['GET', 'POST'])
@login_required
def flight_search():
    results = []
    query = {}
    if request.method == 'POST':
        source = request.form.get('source', '').strip()
        destination = request.form.get('destination', '').strip()
        date = request.form.get('date', '').strip()
        query = {'source': source, 'destination': destination, 'date': date}
        results = db_svc.search_transport('flight', source, destination, date)
        if not results:
            flash(f'No flights found from {source} to {destination}.', 'info')
    return render_template('flight_search.html', results=results, query=query)


@app.route('/search/hotel', methods=['GET', 'POST'])
@login_required
def hotel_search():
    results = []
    query = {}
    if request.method == 'POST':
        city = request.form.get('city', '').strip()
        budget = request.form.get('budget', '').strip()
        category = request.form.get('category', '').strip()
        check_in = request.form.get('check_in', '').strip()
        check_out = request.form.get('check_out', '').strip()
        query = {'city': city, 'budget': budget, 'category': category,
                 'check_in': check_in, 'check_out': check_out}
        results = db_svc.search_hotels(city, budget or None, category or None)
        if not results:
            flash(f'No hotels found in {city} matching your criteria.', 'info')
    return render_template('hotel_search.html', results=results, query=query)


# ══════════════════════════════════════════════
#  SEAT SELECTION
# ══════════════════════════════════════════════
@app.route('/select-seats/<listing_id>')
@login_required
def seat_selection(listing_id):
    listing = db_svc.get_listing(listing_id)
    if not listing:
        flash('Listing not found.', 'error')
        return redirect(url_for('dashboard'))
    return render_template('seat_selection.html', listing=listing)


# ══════════════════════════════════════════════
#  BOOKING WORKFLOW
# ══════════════════════════════════════════════
@app.route('/booking/summary', methods=['POST'])
@login_required
def booking_summary():
    booking_type = request.form.get('booking_type', 'transport')

    if booking_type == 'hotel':
        hotel_id = request.form.get('hotel_id')
        hotel = db_svc.get_hotel(hotel_id)
        if not hotel:
            flash('Hotel not found.', 'error')
            return redirect(url_for('hotel_search'))
        check_in = request.form.get('check_in', '')
        check_out = request.form.get('check_out', '')
        rooms = int(request.form.get('rooms', 1))
        # Store in session for payment
        session['pending_booking'] = {
            'type': 'hotel',
            'hotel_id': hotel_id,
            'check_in': check_in,
            'check_out': check_out,
            'rooms': rooms,
        }
        return render_template('booking_summary.html',
                                booking_type='hotel',
                                hotel=hotel,
                                check_in=check_in,
                                check_out=check_out,
                                rooms=rooms)
    else:
        listing_id = request.form.get('listing_id')
        selected_seats_raw = request.form.get('selected_seats', '[]')
        try:
            selected_seats = json.loads(selected_seats_raw)
        except Exception:
            selected_seats = []

        if not selected_seats:
            flash('Please select at least one seat.', 'error')
            return redirect(url_for('seat_selection', listing_id=listing_id))

        listing = db_svc.get_listing(listing_id)
        if not listing:
            flash('Listing not found.', 'error')
            return redirect(url_for('dashboard'))

        seat_price = float(listing.get('Price', 0)) * len(selected_seats)
        session['pending_booking'] = {
            'type': 'transport',
            'listing_id': listing_id,
            'seats': selected_seats,
        }
        return render_template('booking_summary.html',
                                booking_type='transport',
                                listing=listing,
                                selected_seats=selected_seats,
                                seat_price=seat_price)


@app.route('/booking/pay', methods=['POST'])
@login_required
def process_payment():
    payment_method = request.form.get('payment_method', 'card')
    pending = session.get('pending_booking')

    if not pending:
        flash('No pending booking found. Please start over.', 'error')
        return redirect(url_for('dashboard'))

    user_dict = db_svc.get_user_by_id(current_user.id)

    if pending['type'] == 'hotel':
        hotel = db_svc.get_hotel(pending['hotel_id'])
        booking_data = build_hotel_booking(
            user_id=current_user.id,
            hotel=hotel,
            check_in=pending['check_in'],
            check_out=pending['check_out'],
            rooms=pending['rooms'],
            payment_method=payment_method,
        )
    else:
        listing = db_svc.get_listing(pending['listing_id'])
        seat_price = float(listing.get('Price', 0)) * len(pending['seats'])
        booking_data = build_transport_booking(
            user_id=current_user.id,
            listing=listing,
            seats=pending['seats'],
            payment_method=payment_method,
            base_price=seat_price,
        )

    # Persist booking
    booking = db_svc.create_booking(booking_data)

    # Send SNS notification
    if user_dict:
        sns_svc.send_booking_confirmation(
            email=user_dict['Email'],
            name=user_dict['Name'],
            booking=booking,
        )

    # Clear pending session
    session.pop('pending_booking', None)

    logger.info(f"Booking confirmed: {booking['BookingID']} for user {current_user.id}")
    return redirect(url_for('confirmation', booking_id=booking['BookingID']))


@app.route('/booking/confirmation/<booking_id>')
@login_required
def confirmation(booking_id):
    booking = db_svc.get_booking(booking_id)
    if not booking or booking['UserID'] != current_user.id:
        flash('Booking not found.', 'error')
        return redirect(url_for('my_bookings'))
    return render_template('confirmation.html', booking=booking)


# ══════════════════════════════════════════════
#  MY BOOKINGS
# ══════════════════════════════════════════════
@app.route('/my-bookings')
@login_required
def my_bookings():
    bookings = db_svc.get_user_bookings(current_user.id)
    bookings_sorted = sorted(bookings, key=lambda b: b.get('CreatedAt', ''), reverse=True)
    return render_template('my_bookings.html', bookings=bookings_sorted)


# ══════════════════════════════════════════════
#  USER PROFILE
# ══════════════════════════════════════════════
@app.route('/profile')
@login_required
def profile():
    bookings = db_svc.get_user_bookings(current_user.id)
    confirmed = [b for b in bookings if b.get('BookingStatus') == 'CONFIRMED']
    cancelled = [b for b in bookings if b.get('BookingStatus') == 'CANCELLED']
    total_spent = sum(float(b.get('TotalPrice', 0)) for b in confirmed)
    return render_template('profile.html',
                           booking_count=len(bookings),
                           confirmed_count=len(confirmed),
                           cancelled_count=len(cancelled),
                           total_spent=total_spent)


@app.route('/booking/cancel/<booking_id>', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    booking = db_svc.get_booking(booking_id)
    if not booking or booking['UserID'] != current_user.id:
        flash('Booking not found.', 'error')
        return redirect(url_for('my_bookings'))

    db_svc.cancel_booking(booking_id)

    # SNS cancellation notification
    user_dict = db_svc.get_user_by_id(current_user.id)
    if user_dict:
        sns_svc.send_booking_cancellation(
            email=user_dict['Email'],
            name=user_dict['Name'],
            booking=booking,
        )

    flash('Your booking has been cancelled.', 'success')
    return redirect(url_for('my_bookings'))


# ══════════════════════════════════════════════
#  API ENDPOINTS (AJAX)
# ══════════════════════════════════════════════
@app.route('/api/listing/<listing_id>')
@login_required
def api_listing(listing_id):
    listing = db_svc.get_listing(listing_id)
    if listing:
        return jsonify(listing)
    return jsonify({'error': 'Not found'}), 404


# ══════════════════════════════════════════════
#  ERROR HANDLERS
# ══════════════════════════════════════════════
@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(500)
def server_error(e):
    logger.error(f'Server error: {e}')
    return render_template('500.html'), 500


# ══════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

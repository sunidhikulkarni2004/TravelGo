"""
DynamoDB Service - handles all database operations for TravelGo
Supports both real AWS DynamoDB and in-memory mock mode for local development.
"""
import boto3
import uuid
import hashlib
import json
from datetime import datetime
from typing import Optional
from botocore.exceptions import ClientError
from config import Config


# ──────────────────────────────────────────────
#  In-memory mock store (USE_MOCK_DATA = true)
# ──────────────────────────────────────────────
MOCK_DB = {
    'users': {},
    'transport': {},
    'hotels': {},
    'bookings': {},
}

# ── Seed transport listings ──────────────────
_SEED_TRANSPORT = [
    # Buses
    {'ListingID': 'BUS001', 'TransportType': 'bus', 'Source': 'Bangalore', 'Destination': 'Mumbai',
     'Price': 850, 'AvailableSeats': ['A1','A2','A3','A4','B1','B2','B3','B4','C1','C2','C3','C4',
                                       'D1','D2','D3','D4','E1','E2','E3','E4'],
     'BookedSeats': ['A1','B3'], 'Date': '2026-03-20', 'Operator': 'RedBus Express',
     'DepartureTime': '21:00', 'ArrivalTime': '08:00+1', 'Duration': '11h', 'BusType': 'Sleeper'},
    {'ListingID': 'BUS002', 'TransportType': 'bus', 'Source': 'Bangalore', 'Destination': 'Mumbai',
     'Price': 650, 'AvailableSeats': ['A1','A2','A3','A4','B1','B2','B3','B4','C1','C2','C3','C4'],
     'BookedSeats': ['A2','C1','C2'], 'Date': '2026-03-20', 'Operator': 'VRL Travels',
     'DepartureTime': '19:30', 'ArrivalTime': '06:30+1', 'Duration': '11h', 'BusType': 'Semi-Sleeper'},
    {'ListingID': 'BUS003', 'TransportType': 'bus', 'Source': 'Delhi', 'Destination': 'Jaipur',
     'Price': 450, 'AvailableSeats': ['A1','A2','A3','A4','B1','B2','B3','B4'],
     'BookedSeats': ['A3'], 'Date': '2026-03-21', 'Operator': 'RSRTC',
     'DepartureTime': '06:00', 'ArrivalTime': '11:00', 'Duration': '5h', 'BusType': 'AC Seater'},
    {'ListingID': 'BUS004', 'TransportType': 'bus', 'Source': 'Mumbai', 'Destination': 'Pune',
     'Price': 300, 'AvailableSeats': ['A1','A2','A3','A4','B1','B2','B3','B4'],
     'BookedSeats': [], 'Date': '2026-03-22', 'Operator': 'Neeta Travels',
     'DepartureTime': '07:00', 'ArrivalTime': '10:30', 'Duration': '3.5h', 'BusType': 'AC Seater'},
    # Trains
    {'ListingID': 'TRN001', 'TransportType': 'train', 'Source': 'Delhi', 'Destination': 'Mumbai',
     'Price': 1200, 'AvailableSeats': ['SL1','SL2','SL3','SL4','SL5','SL6','3A1','3A2','3A3','2A1','2A2'],
     'BookedSeats': ['SL2','3A1'], 'Date': '2026-03-20', 'Operator': 'Rajdhani Express',
     'TrainNo': '12951', 'DepartureTime': '16:55', 'ArrivalTime': '08:15+1', 'Duration': '15h 20m', 'Class': 'Sleeper/AC'},
    {'ListingID': 'TRN002', 'TransportType': 'train', 'Source': 'Bangalore', 'Destination': 'Chennai',
     'Price': 500, 'AvailableSeats': ['S1','S2','S3','S4','S5','S6','3A1','3A2'],
     'BookedSeats': ['S1','S3'], 'Date': '2026-03-21', 'Operator': 'Shatabdi Express',
     'TrainNo': '12007', 'DepartureTime': '06:00', 'ArrivalTime': '11:00', 'Duration': '5h', 'Class': 'CC/EC'},
    {'ListingID': 'TRN003', 'TransportType': 'train', 'Source': 'Kolkata', 'Destination': 'Delhi',
     'Price': 950, 'AvailableSeats': ['SL1','SL2','SL3','SL4','3A1','3A2','3A3','2A1'],
     'BookedSeats': ['SL4'], 'Date': '2026-03-22', 'Operator': 'Duronto Express',
     'TrainNo': '12213', 'DepartureTime': '20:05', 'ArrivalTime': '17:05+1', 'Duration': '21h', 'Class': 'Sleeper/AC'},
    # Flights
    {'ListingID': 'FLT001', 'TransportType': 'flight', 'Source': 'Delhi', 'Destination': 'Mumbai',
     'Price': 4500, 'AvailableSeats': ['1A','1B','1C','2A','2B','2C','3A','3B','3C','4A','4B','4C',
                                       '5A','5B','5C','6A','6B','6C'],
     'BookedSeats': ['1A','2B'], 'Date': '2026-03-20', 'Operator': 'IndiGo',
     'FlightNo': '6E-204', 'DepartureTime': '07:00', 'ArrivalTime': '09:05', 'Duration': '2h 5m', 'Class': 'Economy'},
    {'ListingID': 'FLT002', 'TransportType': 'flight', 'Source': 'Bangalore', 'Destination': 'Hyderabad',
     'Price': 3200, 'AvailableSeats': ['1A','1B','2A','2B','3A','3B','4A','4B','5A','5B'],
     'BookedSeats': ['3A'], 'Date': '2026-03-21', 'Operator': 'Air India',
     'FlightNo': 'AI-505', 'DepartureTime': '10:30', 'ArrivalTime': '11:45', 'Duration': '1h 15m', 'Class': 'Economy'},
    {'ListingID': 'FLT003', 'TransportType': 'flight', 'Source': 'Mumbai', 'Destination': 'Goa',
     'Price': 2800, 'AvailableSeats': ['1A','1B','1C','2A','2B','2C','3A','3B','3C'],
     'BookedSeats': ['1C','2A'], 'Date': '2026-03-22', 'Operator': 'SpiceJet',
     'FlightNo': 'SG-112', 'DepartureTime': '08:15', 'ArrivalTime': '09:45', 'Duration': '1h 30m', 'Class': 'Economy'},
    {'ListingID': 'FLT004', 'TransportType': 'flight', 'Source': 'Delhi', 'Destination': 'Bangalore',
     'Price': 5200, 'AvailableSeats': ['1A','1B','1C','2A','2B','2C','3A','3B','3C','4A','4B'],
     'BookedSeats': ['2C','4B'], 'Date': '2026-03-23', 'Operator': 'Vistara',
     'FlightNo': 'UK-815', 'DepartureTime': '14:00', 'ArrivalTime': '17:00', 'Duration': '3h', 'Class': 'Economy'},
]

_SEED_HOTELS = [
    {'HotelID': 'HTL001', 'Name': 'The Leela Palace', 'City': 'Bangalore',
     'Category': 'Luxury', 'Price': 8500, 'RoomsAvailable': 5,
     'Rating': 4.8, 'Amenities': ['Pool', 'Spa', 'WiFi', 'Gym', 'Restaurant'],
     'Image': None, 'Description': 'Award-winning 5-star luxury hotel in the heart of Bangalore.'},
    {'HotelID': 'HTL002', 'Name': 'Ibis Bangalore City Centre', 'City': 'Bangalore',
     'Category': 'Budget', 'Price': 2200, 'RoomsAvailable': 12,
     'Rating': 4.1, 'Amenities': ['WiFi', 'Restaurant', 'AC'],
     'Image': None, 'Description': 'Modern budget hotel with great connectivity.'},
    {'HotelID': 'HTL003', 'Name': 'Taj Mahal Palace', 'City': 'Mumbai',
     'Category': 'Luxury', 'Price': 15000, 'RoomsAvailable': 3,
     'Rating': 4.9, 'Amenities': ['Pool', 'Spa', 'WiFi', 'Gym', 'Multiple Restaurants', 'Sea View'],
     'Image': None, 'Description': 'Iconic heritage luxury hotel overlooking the Gateway of India.'},
    {'HotelID': 'HTL004', 'Name': 'Ginger Mumbai', 'City': 'Mumbai',
     'Category': 'Budget', 'Price': 1800, 'RoomsAvailable': 20,
     'Rating': 3.9, 'Amenities': ['WiFi', 'AC', 'Restaurant'],
     'Image': None, 'Description': 'Smart budget hotel with excellent city access.'},
    {'HotelID': 'HTL005', 'Name': 'The Imperial New Delhi', 'City': 'Delhi',
     'Category': 'Luxury', 'Price': 12000, 'RoomsAvailable': 6,
     'Rating': 4.7, 'Amenities': ['Pool', 'Spa', 'WiFi', 'Gym', 'Bar', 'Restaurant'],
     'Image': None, 'Description': 'Heritage luxury hotel near Janpath, Delhi.'},
    {'HotelID': 'HTL006', 'Name': 'OYO Flagship Delhi', 'City': 'Delhi',
     'Category': 'Budget', 'Price': 1200, 'RoomsAvailable': 30,
     'Rating': 3.5, 'Amenities': ['WiFi', 'AC'],
     'Image': None, 'Description': 'Comfortable budget stays across Delhi.'},
    {'HotelID': 'HTL007', 'Name': 'Taj Holiday Village Goa', 'City': 'Goa',
     'Category': 'Luxury', 'Price': 9500, 'RoomsAvailable': 8,
     'Rating': 4.6, 'Amenities': ['Pool', 'Beach Access', 'Spa', 'WiFi', 'Restaurant'],
     'Image': None, 'Description': 'Beachfront luxury resort in Candolim, North Goa.'},
    {'HotelID': 'HTL008', 'Name': 'Zostel Goa', 'City': 'Goa',
     'Category': 'Hostel', 'Price': 600, 'RoomsAvailable': 25,
     'Rating': 4.3, 'Amenities': ['WiFi', 'Common Kitchen', 'Lounge'],
     'Image': None, 'Description': 'Vibrant backpacker hostel near Baga Beach.'},
]

# Seed the mock database
for t in _SEED_TRANSPORT:
    MOCK_DB['transport'][t['ListingID']] = t
for h in _SEED_HOTELS:
    MOCK_DB['hotels'][h['HotelID']] = h


def _get_dynamodb():
    """Return a DynamoDB resource."""
    return boto3.resource(
        'dynamodb',
        region_name=Config.AWS_REGION,
        aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
    )


# ══════════════════════════════════════════════
#  USER OPERATIONS
# ══════════════════════════════════════════════

def create_user(name: str, email: str, password: str) -> dict:
    """Create a new user. Returns the user dict or raises ValueError on dup."""
    user_id = str(uuid.uuid4())
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    created_at = datetime.utcnow().isoformat()

    user = {
        'UserID': user_id,
        'Name': name,
        'Email': email.lower(),
        'PasswordHash': password_hash,
        'CreatedAt': created_at,
    }

    if Config.USE_MOCK_DATA:
        # Check duplicate email
        for u in MOCK_DB['users'].values():
            if u['Email'] == email.lower():
                raise ValueError('Email already registered.')
        MOCK_DB['users'][user_id] = user
        return user

    # Real DynamoDB
    db = _get_dynamodb()
    table = db.Table(Config.USERS_TABLE)
    # Check duplicate
    resp = table.scan(FilterExpression=boto3.dynamodb.conditions.Attr('Email').eq(email.lower()))
    if resp['Items']:
        raise ValueError('Email already registered.')
    table.put_item(Item=user)
    return user


def get_user_by_email(email: str) -> Optional[dict]:
    """Fetch user by email."""
    if Config.USE_MOCK_DATA:
        for u in MOCK_DB['users'].values():
            if u['Email'] == email.lower():
                return u
        return None

    db = _get_dynamodb()
    table = db.Table(Config.USERS_TABLE)
    resp = table.scan(FilterExpression=boto3.dynamodb.conditions.Attr('Email').eq(email.lower()))
    items = resp.get('Items', [])
    return items[0] if items else None


def get_user_by_id(user_id: str) -> Optional[dict]:
    """Fetch user by UserID."""
    if Config.USE_MOCK_DATA:
        return MOCK_DB['users'].get(user_id)

    db = _get_dynamodb()
    table = db.Table(Config.USERS_TABLE)
    resp = table.get_item(Key={'UserID': user_id})
    return resp.get('Item')


def verify_password(user: dict, password: str) -> bool:
    return user['PasswordHash'] == hashlib.sha256(password.encode()).hexdigest()


# ══════════════════════════════════════════════
#  TRANSPORT SEARCH
# ══════════════════════════════════════════════

def search_transport(transport_type: str, source: str, destination: str, date: str) -> list:
    """Search transport listings."""
    results = []

    if Config.USE_MOCK_DATA:
        for item in MOCK_DB['transport'].values():
            if (item['TransportType'].lower() == transport_type.lower() and
                    item['Source'].lower() == source.lower() and
                    item['Destination'].lower() == destination.lower()):
                results.append(item)
        return results

    db = _get_dynamodb()
    table = db.Table(Config.TRANSPORT_TABLE)
    from boto3.dynamodb.conditions import Attr
    fe = (Attr('TransportType').eq(transport_type) &
          Attr('Source').eq(source) &
          Attr('Destination').eq(destination))
    if date:
        fe = fe & Attr('Date').eq(date)
    resp = table.scan(FilterExpression=fe)
    return resp.get('Items', [])


def get_listing(listing_id: str) -> Optional[dict]:
    """Get a single transport listing by ID."""
    if Config.USE_MOCK_DATA:
        return MOCK_DB['transport'].get(listing_id)

    db = _get_dynamodb()
    table = db.Table(Config.TRANSPORT_TABLE)
    resp = table.get_item(Key={'ListingID': listing_id})
    return resp.get('Item')


# ══════════════════════════════════════════════
#  HOTEL SEARCH
# ══════════════════════════════════════════════

def search_hotels(city: str, budget: str = None, category: str = None) -> list:
    """Search hotel listings."""
    results = []
    budget_map = {
        '0-2000': (0, 2000),
        '2000-5000': (2000, 5000),
        '5000-10000': (5000, 10000),
        '10000+': (10000, 999999),
    }

    if Config.USE_MOCK_DATA:
        for item in MOCK_DB['hotels'].values():
            if item['City'].lower() != city.lower():
                continue
            if category and item['Category'].lower() != category.lower():
                continue
            if budget and budget in budget_map:
                lo, hi = budget_map[budget]
                if not (lo <= item['Price'] <= hi):
                    continue
            results.append(item)
        return results

    db = _get_dynamodb()
    table = db.Table(Config.HOTELS_TABLE)
    from boto3.dynamodb.conditions import Attr
    fe = Attr('City').eq(city)
    if category:
        fe = fe & Attr('Category').eq(category)
    resp = table.scan(FilterExpression=fe)
    items = resp.get('Items', [])
    if budget and budget in budget_map:
        lo, hi = budget_map[budget]
        items = [i for i in items if lo <= int(i['Price']) <= hi]
    return items


def get_hotel(hotel_id: str) -> Optional[dict]:
    """Get a single hotel by ID."""
    if Config.USE_MOCK_DATA:
        return MOCK_DB['hotels'].get(hotel_id)

    db = _get_dynamodb()
    table = db.Table(Config.HOTELS_TABLE)
    resp = table.get_item(Key={'HotelID': hotel_id})
    return resp.get('Item')


# ══════════════════════════════════════════════
#  BOOKING OPERATIONS
# ══════════════════════════════════════════════

def create_booking(booking_data: dict) -> dict:
    """Create a booking record."""
    booking_id = 'BK' + str(uuid.uuid4()).replace('-', '')[:10].upper()
    booking_data['BookingID'] = booking_id
    booking_data['CreatedAt'] = datetime.utcnow().isoformat()
    booking_data['BookingStatus'] = 'CONFIRMED'

    if Config.USE_MOCK_DATA:
        MOCK_DB['bookings'][booking_id] = booking_data
        # Mark seats as booked in transport listing
        listing_id = booking_data.get('ListingID')
        if listing_id and listing_id in MOCK_DB['transport']:
            listing = MOCK_DB['transport'][listing_id]
            selected = booking_data.get('Seats', [])
            booked = listing.get('BookedSeats', [])
            booked.extend(selected)
            listing['BookedSeats'] = booked
        return booking_data

    db = _get_dynamodb()
    table = db.Table(Config.BOOKINGS_TABLE)
    table.put_item(Item=booking_data)
    return booking_data


def get_user_bookings(user_id: str) -> list:
    """Get all bookings for a user."""
    if Config.USE_MOCK_DATA:
        return [b for b in MOCK_DB['bookings'].values() if b.get('UserID') == user_id]

    db = _get_dynamodb()
    table = db.Table(Config.BOOKINGS_TABLE)
    from boto3.dynamodb.conditions import Attr
    resp = table.scan(FilterExpression=Attr('UserID').eq(user_id))
    return resp.get('Items', [])


def get_booking(booking_id: str) -> Optional[dict]:
    """Get a single booking by ID."""
    if Config.USE_MOCK_DATA:
        return MOCK_DB['bookings'].get(booking_id)

    db = _get_dynamodb()
    table = db.Table(Config.BOOKINGS_TABLE)
    resp = table.get_item(Key={'BookingID': booking_id})
    return resp.get('Item')


def cancel_booking(booking_id: str) -> bool:
    """Cancel a booking."""
    if Config.USE_MOCK_DATA:
        if booking_id in MOCK_DB['bookings']:
            MOCK_DB['bookings'][booking_id]['BookingStatus'] = 'CANCELLED'
            return True
        return False

    db = _get_dynamodb()
    table = db.Table(Config.BOOKINGS_TABLE)
    table.update_item(
        Key={'BookingID': booking_id},
        UpdateExpression='SET BookingStatus = :s',
        ExpressionAttributeValues={':s': 'CANCELLED'}
    )
    return True


# ══════════════════════════════════════════════
#  TABLE INITIALISATION (production setup)
# ══════════════════════════════════════════════

def init_tables():
    """Create DynamoDB tables if they don't exist (production use)."""
    if Config.USE_MOCK_DATA:
        return

    db = _get_dynamodb()
    client = boto3.client(
        'dynamodb',
        region_name=Config.AWS_REGION,
        aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
    )
    existing = [t['TableName'] for t in client.list_tables()['TableNames']]

    table_defs = [
        (Config.USERS_TABLE, 'UserID'),
        (Config.TRANSPORT_TABLE, 'ListingID'),
        (Config.HOTELS_TABLE, 'HotelID'),
        (Config.BOOKINGS_TABLE, 'BookingID'),
    ]
    for table_name, pk in table_defs:
        if table_name not in existing:
            db.create_table(
                TableName=table_name,
                KeySchema=[{'AttributeName': pk, 'KeyType': 'HASH'}],
                AttributeDefinitions=[{'AttributeName': pk, 'AttributeType': 'S'}],
                BillingMode='PAY_PER_REQUEST',
            )

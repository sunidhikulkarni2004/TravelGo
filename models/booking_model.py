"""
Booking model helper – builds booking data dicts before persisting.
"""
import uuid
from datetime import datetime


def build_transport_booking(user_id: str, listing: dict, seats: list,
                             payment_method: str, base_price: float) -> dict:
    """Construct a transport booking dict ready for DynamoDB."""
    tax = round(base_price * 0.05, 2)
    convenience_fee = 49.0
    total = round(base_price + tax + convenience_fee, 2)

    return {
        'BookingID': '',          # filled by create_booking()
        'UserID': user_id,
        'TransportType': listing.get('TransportType', ''),
        'ListingID': listing.get('ListingID', ''),
        'Operator': listing.get('Operator', ''),
        'Source': listing.get('Source', ''),
        'Destination': listing.get('Destination', ''),
        'TravelDate': listing.get('Date', ''),
        'DepartureTime': listing.get('DepartureTime', ''),
        'ArrivalTime': listing.get('ArrivalTime', ''),
        'Seats': seats,
        'SeatCount': len(seats),
        'BasePrice': base_price,
        'Tax': tax,
        'ConvenienceFee': convenience_fee,
        'TotalPrice': total,
        'PaymentMethod': payment_method,
        'BookingStatus': 'CONFIRMED',
        'CreatedAt': datetime.utcnow().isoformat(),
    }


def build_hotel_booking(user_id: str, hotel: dict, check_in: str, check_out: str,
                         rooms: int, payment_method: str) -> dict:
    """Construct a hotel booking dict ready for DynamoDB."""
    nights = _calc_nights(check_in, check_out)
    base_price = hotel.get('Price', 0) * rooms * nights
    tax = round(base_price * 0.12, 2)     # 12% GST on hotels
    total = round(base_price + tax, 2)

    return {
        'BookingID': '',
        'UserID': user_id,
        'TransportType': 'hotel',
        'ListingID': hotel.get('HotelID', ''),
        'HotelName': hotel.get('Name', ''),
        'City': hotel.get('City', ''),
        'Category': hotel.get('Category', ''),
        'CheckIn': check_in,
        'CheckOut': check_out,
        'Rooms': rooms,
        'Nights': nights,
        'BasePrice': base_price,
        'Tax': tax,
        'ConvenienceFee': 0,
        'TotalPrice': total,
        'PaymentMethod': payment_method,
        'BookingStatus': 'CONFIRMED',
        'CreatedAt': datetime.utcnow().isoformat(),
    }


def _calc_nights(check_in: str, check_out: str) -> int:
    """Calculate number of nights between check-in and check-out."""
    try:
        fmt = '%Y-%m-%d'
        delta = datetime.strptime(check_out, fmt) - datetime.strptime(check_in, fmt)
        return max(1, delta.days)
    except Exception:
        return 1

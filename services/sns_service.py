"""
SNS Service - handles AWS SNS notifications for TravelGo
Falls back to console logging when USE_MOCK_DATA is True.
"""
import boto3
import logging
from config import Config

logger = logging.getLogger(__name__)


def _get_sns_client():
    return boto3.client(
        'sns',
        region_name=Config.AWS_REGION,
        aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
    )


def send_booking_confirmation(email: str, name: str, booking: dict) -> bool:
    """Send booking confirmation notification."""
    transport_type = booking.get('TransportType', 'Travel')
    source = booking.get('Source', '')
    destination = booking.get('Destination', '')
    date = booking.get('TravelDate', '')
    seats = booking.get('Seats', [])
    booking_id = booking.get('BookingID', '')
    total = booking.get('TotalPrice', 0)

    if transport_type == 'hotel':
        subject = f"TravelGo – Hotel Booking Confirmed! [{booking_id}]"
        message = (
            f"Dear {name},\n\n"
            f"🎉 Your TravelGo hotel booking is CONFIRMED!\n\n"
            f"Hotel: {booking.get('HotelName', '')}\n"
            f"Check-in: {booking.get('CheckIn', '')}\n"
            f"Check-out: {booking.get('CheckOut', '')}\n"
            f"Rooms: {booking.get('Rooms', 1)}\n"
            f"Total Paid: ₹{total:,.0f}\n"
            f"Booking ID: {booking_id}\n\n"
            f"Have a wonderful stay!\n— TravelGo Team"
        )
    else:
        seats_str = ', '.join(seats) if seats else 'N/A'
        subject = f"TravelGo – {transport_type.title()} Booking Confirmed! [{booking_id}]"
        message = (
            f"Dear {name},\n\n"
            f"🎉 Your TravelGo booking is CONFIRMED!\n\n"
            f"Journey: {source} → {destination}\n"
            f"Date: {date}\n"
            f"Seats: {seats_str}\n"
            f"Total Paid: ₹{total:,.0f}\n"
            f"Booking ID: {booking_id}\n\n"
            f"Safe travels!\n— TravelGo Team"
        )

    return _send_notification(subject, message, email)


def send_booking_cancellation(email: str, name: str, booking: dict) -> bool:
    """Send booking cancellation notification."""
    booking_id = booking.get('BookingID', '')
    subject = f"TravelGo – Booking Cancelled [{booking_id}]"
    message = (
        f"Dear {name},\n\n"
        f"Your TravelGo booking {booking_id} has been CANCELLED.\n\n"
        f"If you did not request this, please contact support immediately.\n\n"
        f"— TravelGo Team"
    )
    return _send_notification(subject, message, email)


def _send_notification(subject: str, message: str, email: str) -> bool:
    """Internal: actually send via SNS or log in mock mode."""
    if Config.USE_MOCK_DATA or not Config.SNS_TOPIC_ARN:
        logger.info("=== [SNS MOCK] ===")
        logger.info(f"Subject: {subject}")
        logger.info(f"To: {email}")
        logger.info(f"Message:\n{message}")
        return True

    try:
        client = _get_sns_client()
        client.publish(
            TopicArn=Config.SNS_TOPIC_ARN,
            Subject=subject,
            Message=message,
            MessageAttributes={
                'email': {
                    'DataType': 'String',
                    'StringValue': email,
                }
            }
        )
        logger.info(f"SNS notification sent to {email}: {subject}")
        return True
    except Exception as exc:
        logger.error(f"SNS publish failed: {exc}")
        return False

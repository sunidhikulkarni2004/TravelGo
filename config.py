import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'travelgo-super-secret-key-2024')
    AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID', '')
    AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY', '')
    AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
    
    # DynamoDB Tables
    USERS_TABLE = os.environ.get('USERS_TABLE', 'TravelGo_Users')
    TRANSPORT_TABLE = os.environ.get('TRANSPORT_TABLE', 'TravelGo_TransportListings')
    HOTELS_TABLE = os.environ.get('HOTELS_TABLE', 'TravelGo_Hotels')
    BOOKINGS_TABLE = os.environ.get('BOOKINGS_TABLE', 'TravelGo_Bookings')
    
    # SNS
    SNS_TOPIC_ARN = os.environ.get('SNS_TOPIC_ARN', '')
    
    # CloudWatch
    CLOUDWATCH_LOG_GROUP = os.environ.get('CLOUDWATCH_LOG_GROUP', 'TravelGo-Logs')
    CLOUDWATCH_LOG_STREAM = os.environ.get('CLOUDWATCH_LOG_STREAM', 'app-stream')
    
    # Use local/mock mode when AWS credentials are not set
    USE_MOCK_DATA = os.environ.get('USE_MOCK_DATA', 'true').lower() == 'true'

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}

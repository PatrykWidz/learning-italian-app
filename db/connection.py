import logging
import os
import time

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.exc import DatabaseError
from sqlalchemy.orm import declarative_base, sessionmaker

# Load a local .env file if present (no-op inside Kubernetes, where env vars come from the manifests)
load_dotenv()

mysql_port = int(os.getenv('MYSQL_PORT', '3306'))
mysql_user = os.getenv('MYSQL_USER', 'root')
mysql_password = os.getenv('MYSQL_PASSWORD', 'password')
mysql_host = os.getenv('MYSQL_HOST', 'localhost')
mysql_database = os.getenv('MYSQL_DATABASE', 'learning_italian')

# Database URL format: 'mysql+mysqlconnector://username:password@localhost:3306/yourdatabase'
DATABASE_URL = f'mysql+mysqlconnector://{mysql_user}:{mysql_password}@{mysql_host}:{mysql_port}/{mysql_database}'

# Create a database engine to interact with MySQL.
# pool_pre_ping drops stale connections, e.g. after the MySQL pod restarts.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

#Create Base
Base = declarative_base()

# Create a session factory to handle database operations
Session = sessionmaker(bind=engine)

def init_db(retries=int(os.getenv('DB_CONNECT_RETRIES', '30')), delay=2):
    """Creates tables if they don't exist, waiting for the database to become reachable."""
    for attempt in range(1, retries + 1):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except DatabaseError as e:
            if attempt == retries:
                raise
            logging.warning("Database not ready (attempt %d/%d): %s", attempt, retries, e.orig)
            time.sleep(delay)

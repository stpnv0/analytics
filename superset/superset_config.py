import os
from urllib.parse import quote_plus


def env(name):
    return quote_plus(os.environ[name], safe="")


SQLALCHEMY_DATABASE_URI = (
    f"postgresql+psycopg2://{env('POSTGRES_USER')}:{env('POSTGRES_PASSWORD')}"
    f"@postgres:5432/{env('POSTGRES_DB')}"
)
SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]
CACHE_CONFIG = {
    "CACHE_TYPE": "RedisCache",
    "CACHE_REDIS_URL": "redis://redis:6379/0",
    "CACHE_KEY_PREFIX": "aviation:",
    "CACHE_DEFAULT_TIMEOUT": 10,
}
DATA_CACHE_CONFIG = dict(CACHE_CONFIG, CACHE_KEY_PREFIX="flight-data:")
WTF_CSRF_ENABLED = True

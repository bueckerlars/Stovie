"""Constants shared by all processes. Stdlib only, so the health process can import it cheaply."""

DATA_DIR = "./data"  # the container image sets APP_DATA_DIR=/data
DB_FILENAME = "stovie.db"
API_PORT = 8000
HEALTH_PORT = 8081

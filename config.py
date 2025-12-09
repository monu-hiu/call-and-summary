import os

class Config:
    SECRET_KEY = "f93d2db694ee993240cd2ad278461f2ee7b917b9d05e6cd87f6ac92bde6db80f"   # change this
    UPLOAD_FOLDER = os.path.join(os.getcwd(), "uploads")
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB limit

    # MySQL Connection
    MYSQL_HOST = "localhost"
    MYSQL_USER = "root"
    MYSQL_PASSWORD = "Sonu@16808"
    MYSQL_DB = "call_summary"

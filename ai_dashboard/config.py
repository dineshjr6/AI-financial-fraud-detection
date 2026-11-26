import os

class Config:
    DEBUG = True
    DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "payments_sample.csv")
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret")

config = Config()

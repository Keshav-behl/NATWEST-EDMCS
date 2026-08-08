import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://govchain:govchain@localhost:5432/govchain"
)
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL", "postgresql://govchain:govchain@localhost:5432/govchain_test"
)

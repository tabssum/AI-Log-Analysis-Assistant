
from sqlalchemy import text
from database import engine

try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), current_user, version()")
        )
        row = result.fetchone()

        print("PostgreSQL connection successful!")
        print("Database:", row[0])
        print("User:", row[1])
        print("Version:", row[2])

except Exception as error:
    print("Database connection failed!")
    print(error)

import os
import sys
import time

import psycopg


def main():
    host = os.environ.get("POSTGRES_HOST", "db")
    port = os.environ.get("POSTGRES_PORT", "5432")
    user = os.environ.get("POSTGRES_USER", "equitylens")
    password = os.environ.get("POSTGRES_PASSWORD", "equitylens")
    dbname = os.environ.get("POSTGRES_DB", "equitylens")

    deadline = time.time() + 60
    while time.time() < deadline:
        try:
            conn = psycopg.connect(
                host=host, port=port, user=user, password=password, dbname=dbname, connect_timeout=3
            )
            conn.close()
            print("Database is ready.")
            return
        except Exception as exc:
            print(f"Waiting for database... ({exc})")
            time.sleep(2)

    print("Database did not become ready in time.", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()


import sys
import getpass
from datetime import datetime

try:
    import psycopg2
    from psycopg2 import sql
except ImportError:
    print("ERROR: run  pip install psycopg2-binary")
    sys.exit(1)


def get_connection():
    host = input("Host [localhost]: ").strip() or "localhost"
    port = input("Port [5432]: ").strip() or "5432"
    dbname = input("Database: ").strip()
    user = input("User: ").strip()
    pwd = getpass.getpass("Password: ")
    return psycopg2.connect(host=host, port=port, dbname=dbname,
                            user=user, password=pwd)


def get_columns(conn, table, schema="public"):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema=%s AND table_name=%s ORDER BY ordinal_position",
            (schema, table),
        )
        return [r[0] for r in cur.fetchall()]


def export_table(conn, table, path, schema="public"):
    columns = get_columns(conn, table, schema)
    if not columns:
        raise ValueError(f"Table '{schema}.{table}' not found.")

    copy_sql = sql.SQL(
        "COPY {}.{} ({}) TO STDOUT WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8')"
    ).format(
        sql.Identifier(schema),
        sql.Identifier(table),
        sql.SQL(", ").join(map(sql.Identifier, columns)),
    )
    with open(path, "w", newline="", encoding="utf-8") as f:
        with conn.cursor() as cur:
            cur.copy_expert(copy_sql, f)
    conn.commit()
    print(f"[DONE] Exported {schema}.{table} -> {path}")


def import_table(conn, table, path, schema="public", truncate=False):
    columns = get_columns(conn, table, schema)
    if not columns:
        raise ValueError(f"Table '{schema}.{table}' not found.")

    if truncate:
        with conn.cursor() as cur:
            cur.execute(
                sql.SQL("TRUNCATE TABLE {}.{}").format(
                    sql.Identifier(schema), sql.Identifier(table)
                )
            )

    copy_sql = sql.SQL(
        "COPY {}.{} ({}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8')"
    ).format(
        sql.Identifier(schema),
        sql.Identifier(table),
        sql.SQL(", ").join(map(sql.Identifier, columns)),
    )
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            with conn.cursor() as cur:
                cur.copy_expert(copy_sql, f)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    print(f"[DONE] Imported {path} -> {schema}.{table}")


def main():
    conn = get_connection()
    try:
        while True:
            print("\n1) Export   2) Import   3) Exit")
            choice = input("Choose [1-3]: ").strip()

            if choice == "3":
                break
            if choice not in ("1", "2"):
                print("Invalid choice.")
                continue

            schema = input("Schema [public]: ").strip() or "public"
            table = input("Table name: ").strip()
            if not table:
                print("Table name required.")
                continue

            default_path = f"{table}_{datetime.now():%Y%m%d_%H%M%S}.csv"
            path = input(f"CSV file path [{default_path}]: ").strip() or default_path

            try:
                if choice == "1":
                    export_table(conn, table, path, schema)
                else:
                    t = input("Truncate table before import? (y/N): ").strip().lower()
                    import_table(conn, table, path, schema, truncate=(t == "y"))
            except Exception as e:
                print(f"[ERROR] {e}")
    finally:
        conn.close()
        print("Connection closed.")


if __name__ == "__main__":
    main()


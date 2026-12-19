import csv
import os

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection
from psycopg2.extras import execute_values

NULL_MARKER = r"\N"

TABLES = [
    ("school_school", None),
    ("courses_course", None),
    ("accounts_user", "id"),
    ("courses_courseclass", "id"),
    ("pages_announcement", "id"),
    ("student_student", "id"),
    ("student_registration", "id"),
    ("student_notification", "id"),
    ("accounts_user_saved_classes", "id"),
]


class Command(BaseCommand):
    help = "Import initial CSV data into PostgreSQL database"

    def handle(self, *args, **options):
        self.stdout.write("Starting data import...")
        base_dir = settings.BASE_DIR / "data_exports"

        with connection.cursor() as cur:
            for table_name, id_column in TABLES:
                csv_path = base_dir / f"{table_name}.csv"
                if not os.path.exists(csv_path):
                    self.stdout.write(
                        self.style.WARNING(f"Skipped (not found): {csv_path}")
                    )
                    continue

                with open(csv_path, newline="", encoding="utf-8-sig") as file:
                    reader = csv.reader(file)
                    headers = next(reader)
                    rows = [
                        [None if value == NULL_MARKER else value for value in row]
                        for row in reader
                    ]

                if not rows:
                    continue

                columns = ", ".join(headers)
                query = f"""
                    INSERT INTO {table_name} ({columns})
                    OVERRIDING SYSTEM VALUE VALUES %s
                    ON CONFLICT DO NOTHING
                """
                # 取得底層原生 psycopg2 cursor 執行高速批量寫入
                execute_values(cur.cursor, query, rows, page_size=1000)

                if id_column:
                    cur.execute(f"""
                        SELECT setval(
                            pg_get_serial_sequence('{table_name}', '{id_column}'),
                            COALESCE((SELECT MAX({id_column}) FROM {table_name}), 0) + 1,
                            false
                        )
                    """)
                self.stdout.write(
                    self.style.SUCCESS(f"Imported {len(rows)} rows into {table_name}")
                )

        self.stdout.write(self.style.SUCCESS("All imports completed!"))

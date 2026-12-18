import csv
import os

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection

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
    help = "Export database tables to CSV files for deployment seeding"

    def handle(self, *args, **options):
        self.stdout.write("Starting data export...")
        base_dir = settings.BASE_DIR / "data_exports"
        os.makedirs(base_dir, exist_ok=True)

        with connection.cursor() as cur:
            for table_name, _ in TABLES:
                csv_path = base_dir / f"{table_name}.csv"
                cur.execute(f"SELECT * FROM {table_name};")
                headers = [desc[0] for desc in cur.description]

                rows = [
                    [
                        NULL_MARKER
                        if value is None
                        else (value.strip() if isinstance(value, str) else value)
                        for value in row
                    ]
                    for row in cur.fetchall()
                ]

                with open(csv_path, "w", newline="", encoding="utf-8-sig") as file:
                    writer = csv.writer(file)
                    writer.writerow(headers)
                    writer.writerows(rows)

                self.stdout.write(
                    self.style.SUCCESS(f"Exported {len(rows)} rows to {csv_path}")
                )

        self.stdout.write(self.style.SUCCESS("All exports completed!"))

import psycopg2
from psycopg2 import sql
import sys
import os

def get_db_connection():
    """
    Establishes a connection to the PostgreSQL database.
    Update these parameters with your actual database credentials.
    """
    try:
        conn = psycopg2.connect(
            host="localhost",       # Your database host
            database="erbeasy", # Your database name
            user="vincent",   # Your username
            password="123456", # Your password
            port="5432"             # Your database port
        )
        return conn
    except psycopg2.Error as e:
        print(f"❌ Error connecting to PostgreSQL: {e}")
        sys.exit(1)

def export_table_to_csv(table_name, csv_file_path):
    """
    Exports the entire content of a table to a CSV file.
    """
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Use sql.Identifier to safely handle table names and prevent SQL injection
            query = sql.SQL("COPY {} TO STDOUT WITH CSV HEADER").format(
                sql.Identifier(table_name)
            )
            
            # Open file in write mode and stream data
            with open(csv_file_path, 'w', newline='', encoding='utf-8') as f:
                cur.copy_expert(query, f)
                
            print(f"✅ Successfully exported table '{table_name}' to '{csv_file_path}'")
            
    except Exception as e:
        print(f"❌ Error exporting data: {e}")
    finally:
        conn.close()

def import_csv_to_table(csv_file_path, table_name):
    """
    Imports data from a CSV file into a specific table.
    Checks for existing data and asks for confirmation to truncate.
    """
    if not os.path.exists(csv_file_path):
        print(f"❌ Error: File '{csv_file_path}' not found.")
        return

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # 1. Check if the table has existing data
            # We use a simple EXISTS query for efficiency
            check_query = sql.SQL("SELECT EXISTS (SELECT 1 FROM {})").format(
                sql.Identifier(table_name)
            )
            cur.execute(check_query)
            has_data = cur.fetchone()[0] # Returns True or False
            
            # 2. Ask for confirmation if data exists
            if has_data:
                print(f"\n⚠️  WARNING: Table '{table_name}' already contains data.")
                confirm = input("🔄 Do you want to TRUNCATE (delete all existing rows) before importing? (yes/no): ").strip().lower()
                
                if confirm == 'yes':
                    # Execute TRUNCATE
                    truncate_query = sql.SQL("TRUNCATE TABLE {} RESTART IDENTITY CASCADE").format(
                        sql.Identifier(table_name)
                    )
                    cur.execute(truncate_query)
                    print(f"🗑️  Table '{table_name}' has been truncated.")
                else:
                    print("❌ Import cancelled by user.")
                    return

            # 3. Proceed with COPY import
            copy_query = sql.SQL("COPY {} FROM STDIN WITH CSV HEADER").format(
                sql.Identifier(table_name)
            )
            
            # Open file in read mode and stream data to DB
            with open(csv_file_path, 'r', encoding='utf-8') as f:
                cur.copy_expert(copy_query, f)
                
            conn.commit() # Commit the transaction
            print(f"✅ Successfully imported '{csv_file_path}' into table '{table_name}'")
            
    except Exception as e:
        conn.rollback() # Rollback if any error occurs
        print(f"❌ Error importing data: {e}")
    finally:
        conn.close()

def main():
    print("=== PostgreSQL CSV Manager ===")
    
    # 1. Ask user for the operation type
    while True:
        action = input("\nDo you want to [1] Export or [2] Import? (Enter 1 or 2): ").strip()
        if action in ['1', '2']:
            break
        print("⚠️ Invalid input. Please enter 1 or 2.")

    # 2. Ask for the table name
    table_name = input("👉 Enter the Table Name: ").strip()
    
    # 3. Perform the selected action
    if action == '1':
        # Export Logic
        default_filename = f"{table_name}_export.csv"
        csv_file = input(f"👉 Enter output CSV filename (default: {default_filename}): ").strip()
        if not csv_file:
            csv_file = default_filename
            
        export_table_to_csv(table_name, csv_file)
        
    elif action == '2':
        # Import Logic
        csv_file = input("👉 Enter the path to the CSV file to import: ").strip()
        import_csv_to_table(csv_file, table_name)

if __name__ == "__main__":
    main()

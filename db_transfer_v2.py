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
        print(f"Error: connecting to PostgreSQL: {e}")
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
                
            print(f"uccessfully exported table '{table_name}' to '{csv_file_path}'")
            
    except Exception as e:
        print(f"Error: exporting data: {e}")
    finally:
        conn.close()

def import_csv_to_table(csv_file_path, table_name):
    """
    Imports data from a CSV file into a specific table.
    Note: The table must already exist in the database.
    """
    if not os.path.exists(csv_file_path):
        print(f"Error: File '{csv_file_path}' not found.")
        return

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Use sql.Identifier to safely handle table names
            # HEADER TRUE tells Postgres to skip the first row (column names)
            query = sql.SQL("COPY {} FROM STDIN WITH CSV HEADER").format(
                sql.Identifier(table_name)
            )
            
            # Open file in read mode and stream data to DB
            with open(csv_file_path, 'r', encoding='utf-8') as f:
                cur.copy_expert(query, f)
                
            conn.commit() # Commit the transaction
            print(f"Successfully imported '{csv_file_path}' into table '{table_name}'")
            
    except Exception as e:
        conn.rollback() # Rollback if any error occurs
        print(f"Error: importing data: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    # --- Configuration ---
    # Input the table name you want to work with
    target_table = input("Enter the Table Name: ").strip()
    
    # Define file paths
    output_csv = f"{target_table}_export.csv"
    
    print(f"\n--- Starting operations for table: {target_table} ---\n")
    
    # 1. Export Operation
    # Exports the table to a CSV file
    export_table_to_csv(target_table, output_csv)
    
    # 2. Import Operation (Example)
    # This demonstrates importing the file we just created back into the same table.
    # In a real scenario, you might import into a different table or a fresh database.
    confirm = input(f"\nDo you want to re-import '{output_csv}' into '{target_table}'? (yes/no): ").lower()
    
    if confirm == 'yes':
        import_csv_to_table(output_csv, target_table)

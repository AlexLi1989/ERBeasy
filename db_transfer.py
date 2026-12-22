import psycopg2
from psycopg2 import sql
import sys
import os

# Create DB Connection
def get_db_connection():

    try:
        conn = psycopg2.connect(
            host="localhost",       
            database="erbeasy", 
            user="vincent",   
            password="123456", 
            port="5432"             
        )
        return conn
    except psycopg2.Error as e:
        print(f"Error: connecting to Database {e}")
        sys.exit(1)

# Export table to CSV
def export_table_to_csv(table_name, csv_file_path):

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:

            query = sql.SQL("COPY {} TO STDOUT WITH CSV HEADER").format(
                sql.Identifier(table_name)
            )
            
            with open(csv_file_path, 'w', newline='', encoding='utf-8') as f:
                cur.copy_expert(query, f)
                
            print(f"Successfully exported: '{table_name}' to '{csv_file_path}'")
            
    except Exception as e:
        print(f"Error: exporting data: {e}")
    finally:
        conn.close()

# Import CSV to table
def import_csv_to_table(csv_file_path, table_name):

    if not os.path.exists(csv_file_path):
        print(f"Error: File '{csv_file_path}' not found.")
        return

    conn = get_db_connection()
    try:
        with conn.cursor() as cur:

            check_query = sql.SQL("SELECT EXISTS (SELECT 1 FROM {})").format(
                sql.Identifier(table_name)
            )
            cur.execute(check_query)
            has_data = cur.fetchone()[0] 
            
            # Check whether data already exists
            if has_data:
                print(f"\nWarning: Table '{table_name}' already has data.")
                confirm = input("Do you want to TRUNCATE before importing? (yes/no): ").strip().lower()
                
                if confirm == 'yes':
                    # Execute TRUNCATE
                    truncate_query = sql.SQL("TRUNCATE TABLE {} RESTART IDENTITY CASCADE").format(
                        sql.Identifier(table_name)
                    )
                    cur.execute(truncate_query)
                    print(f"Table '{table_name}' has been truncated.")
                else:
                    print("Cancelled by user.")
                    return


            copy_query = sql.SQL("COPY {} FROM STDIN WITH CSV HEADER").format(
                sql.Identifier(table_name)
            )

            with open(csv_file_path, 'r', encoding='utf-8') as f:
                cur.copy_expert(copy_query, f)
                
            conn.commit() # Commit the transaction
            print(f"Successfully imported '{csv_file_path}' into table '{table_name}'")
            
    except Exception as e:
        conn.rollback() # Rollback if any error occurs
        print(f"Error: importing data: {e}")
    finally:
        conn.close()

# Main program
def main():
    print("=== PostgreSQL CSV Manager ===")
    

    while True:
        action = input("\nDo you want to [1] Export or [2] Import? (Enter 1 or 2): ").strip()
        if action in ['1', '2']:
            break
        print("Error: Invalid input. Please enter 1 or 2.")

    table_name = input("Enter the Table Name: ").strip()
    
    if action == '1':
        # Export


        default_filename = f"{table_name}.csv"
        csv_file = input(f"Enter output CSV filename (default: {default_filename}): ").strip()
        if not csv_file:
            csv_file = default_filename

        # csv_file = ""
        while not csv_file:
            csv_file = input("Enter output CSV filename: ").strip()

        export_table_to_csv(table_name, csv_file)
        
    elif action == '2':
        # Import
        csv_file = input("Enter the importing CSV file: ").strip()
        import_csv_to_table(csv_file, table_name)

if __name__ == "__main__":
    main()

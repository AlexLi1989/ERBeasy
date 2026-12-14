import psycopg2
from psycopg2 import sql
from psycopg2.extras import RealDictCursor
import json
import datetime
import sys
import argparse

# ==========================================
# 1. 数据库配置 (请填写你的目标库信息)
# ==========================================
DB_CONFIG = {
    'dbname': 'your_database_name',
    'user': 'your_username',
    'password': 'your_password',
    'host': 'localhost',
    'port': '5432'
}

# ==========================================
# 2. 辅助函数
# ==========================================
def get_db_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"[错误] 数据库连接失败: {e}")
        sys.exit(1)

class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (datetime.date, datetime.datetime)):
            return obj.isoformat()
        return super().default(obj)

# ==========================================
# 3. 检查表是否存在外键
# ==========================================
def check_foreign_keys(table_name):
    """
    检查指定表是否有外键 (作为子表或被引用作为父表)
    """
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # 检查该表作为子表是否依赖其他表
            query = """
                SELECT 
                    tc.table_name AS child_table,
                    ccu.table_name AS parent_table
                FROM information_schema.table_constraints AS tc 
                JOIN information_schema.constraint_column_usage AS ccu
                  ON ccu.constraint_name = tc.constraint_name
                  AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY' 
                AND tc.table_name = %s;
            """
            cur.execute(query, (table_name,))
            child_fks = cur.fetchall()
            
            # 检查该表作为父表是否被其他表引用
            query2 = """
                SELECT 
                    tc.table_name AS child_table,
                    ccu.table_name AS parent_table
                FROM information_schema.table_constraints AS tc 
                JOIN information_schema.constraint_column_usage AS ccu
                  ON ccu.constraint_name = tc.constraint_name
                  AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY' 
                AND ccu.table_name = %s;
            """
            cur.execute(query2, (table_name,))
            parent_fks = cur.fetchall()
            
            return child_fks, parent_fks
    except Exception as e:
        print(f"[错误] 检查外键失败: {e}")
        return [], []
    finally:
        conn.close()

# ==========================================
# 4. 导出功能
# ==========================================
def export_table_data(table_name, output_file):
    print(f"[导出] 正在导出表 '{table_name}' ...")
    
    # 检查外键并提醒
    child_fks, parent_fks = check_foreign_keys(table_name)
    if child_fks:
        print(f"  [警告 ⚠️] 该表存在外键约束，它依赖以下父表: {[p[1] for p in child_fks]}")
    if parent_fks:
        print(f"  [警告 ⚠️] 其他表依赖此表: {[p[0] for p in parent_fks]}")

    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            query = sql.SQL("SELECT * FROM {}").format(sql.Identifier(table_name))
            cur.execute(query)
            rows = cur.fetchall()
            
            data = [dict(row) for row in rows]
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, cls=DateTimeEncoder, indent=4, ensure_ascii=False)
                
        print(f"  [成功 ✅] 已导出 {len(data)} 条记录到 {output_file}\n")
    except Exception as e:
        print(f"  [失败 ❌] 导出 '{table_name}' 失败: {e}\n")
    finally:
        conn.close()

# ==========================================
# 5. 安全的导入功能 (带 Alert 提醒)
# ==========================================
def import_table_data_safe(table_name, input_file):
    print(f"[导入] 准备导入表 '{table_name}' ...")
    
    # 1. 检查外键并给出 Alert
    child_fks, parent_fks = check_foreign_keys(table_name)
    
    if child_fks or parent_fks:
        print("\n" + "="*50)
        print(f"🚨 [ALERT / 警告] 表 '{table_name}' 拥有外键约束！ 🚨")
        if child_fks:
            parents = [fk[1] for fk in child_fks]
            print(f"  -> 它依赖 (子表) 的父表: {parents}")
            print(f"  -> 建议先导入这些父表，否则可能出现外键冲突。")
        if parent_fks:
            children = [fk[0] for fk in parent_fks]
            print(f"  -> 依赖它 (父表) 的子表: {children}")
        print("  -> 程序将使用 'DISABLE TRIGGER' 方式绕过冲突进行导入。")
        print("="*50 + "\n")
    
    # 2. 读取数据
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"  [失败 ❌] 读取文件失败 {input_file}: {e}\n")
        return

    if not data:
        print(f"  [跳过] {input_file} 中没有数据。\n")
        return

    # 3. 执行导入
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            print(f"  -> 正在临时禁用表 '{table_name}' 的触发器 (包括外键检查)...")
            cur.execute(sql.SQL("ALTER TABLE {} DISABLE TRIGGER ALL;").format(sql.Identifier(table_name)))
            
            columns = list(data[0].keys())
            query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                sql.Identifier(table_name),
                sql.SQL(', ').join(map(sql.Identifier, columns)),
                sql.SQL(', ').join(sql.Placeholder() * len(columns))
            )
            
            values = [tuple(row[col] for col in columns) for row in data]
            cur.executemany(query, values)
            conn.commit()
            
            print(f"  -> 正在恢复表 '{table_name}' 的触发器...")
            cur.execute(sql.SQL("ALTER TABLE {} ENABLE TRIGGER ALL;").format(sql.Identifier(table_name)))
            conn.commit()
            
            print(f"  [成功 ✅] 成功导入 {len(values)} 条记录到 '{table_name}'。\n")
            
    except Exception as e:
        conn.rollback()
        print(f"  [失败 ❌] 导入 '{table_name}' 失败: {e}\n")
        try:
            with conn.cursor() as cur:
                cur.execute(sql.SQL("ALTER TABLE {} ENABLE TRIGGER ALL;").format(sql.Identifier(table_name)))
                conn.commit()
        except:
            pass
    finally:
        conn.close()

# ==========================================
# 6. 重置序列 (防止插入后主键冲突)
# ==========================================
def reset_sequences(conn, table_name):
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT a.attname
                FROM   pg_index i
                JOIN   pg_attribute a ON a.attrelid = i.indrelid
                                     AND a.attnum = ANY(i.indkey)
                WHERE  i.indrelid = %s::regclass
                AND    i.indisprimary;
            """, (table_name,))
            pk_result = cur.fetchone()
            
            if pk_result:
                pk_col = pk_result[0]
                reset_query = sql.SQL("""
                    SELECT setval(pg_get_serial_sequence(%s, %s), coalesce(max({}), 0) + 1, false) 
                    FROM {};
                """).format(sql.Identifier(pk_col), sql.Identifier(table_name))
                
                cur.execute(reset_query, (table_name, pk_col))
                conn.commit()
                print(f"  [系统] 已重置 '{table_name}' 的主键序列 ({pk_col})。")
    except Exception as e:
        print(f"  [警告] 重置 '{table_name}' 序列失败: {e}")

# ==========================================
# 7. 主程序 (支持手动输入表名)
# ==========================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PostgreSQL 数据安全导入/导出工具")
    parser.add_argument('action', choices=['export', 'import'], help="操作类型: export (导出) 或 import (导入)")
    # 新增: 可以手动指定表名，用逗号分隔。如果不指定，则采用默认全部表
    parser.add_argument('--tables', type=str, help="手动输入表名，多个表用逗号分隔。例如: --tables courses_course,student_student")
    args = parser.parse_args()

    # 处理输入的表格
    if args.tables:
        # 去掉空格，转换成列表
        target_tables = [t.strip() for t in args.tables.split(',')]
    else:
        # 如果用户没输入，默认使用之前截图里的这 6 张表
        target_tables = [
            'school_school', 'accounts_user', 'student_student', 
            'courses_course', 'courses_courseclass', 'student_registration'
        ]

    print(f"将要操作的表: {target_tables}\n")
    print("-" * 50)

    if args.action == 'export':
        for table in target_tables:
            export_table_data(table, f"{table}_export.json")
            
    elif args.action == 'import':
        for table in target_tables:
            import_table_data_safe(table, f"{table}_export.json")
            
        print("\n正在重置自增序列...")
        conn = get_db_connection()
        for table in target_tables:
            reset_sequences(conn, table)
        conn.close()
        
        print("\n[完成] 导入流程完成！")

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

# Force your exact connection string directly
DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/electromart"

# Initialize FastMCP Server
mcp = FastMCP("Electromart-Analytics-Server")

def get_db_connection():
    return psycopg2.connect(DATABASE_URL)

@mcp.tool()
def list_ecom_tables() -> str:
    """
    List all tables in the electromart database. 
    Use this first to understand what business data (catalog, orders, billing, shops) is available.
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name;
                """)
                tables = [row[0] for row in cur.fetchall()]
                return "Tables in electromart:\n" + "\n".join(f"- {t}" for t in tables)
    except Exception as e:
        return f"Error fetching tables: {str(e)}"

@mcp.tool()
def describe_table(table_name: str) -> str:
    """
    Get column names and data types for a specific table.
    Always run this before querying a table to make sure column names are right.
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT column_name, data_type 
                    FROM information_schema.columns 
                    WHERE table_schema = 'public' AND table_name = %s
                    ORDER BY ordinal_position;
                """, (table_name,))
                columns = cur.fetchall()
                if not columns:
                    return f"Table '{table_name}' not found."
                
                result = f"Schema for {table_name}:\n"
                for col, dtype in columns:
                    result += f"  - {col} ({dtype})\n"
                return result
    except Exception as e:
        return f"Error describing table: {str(e)}"

@mcp.tool()
def query_database(sql_query: str) -> str:
    """
    Execute a read-only SQL SELECT query to answer business questions about electromart.
    Only SELECT or WITH statements are allowed.
    """
    # Quick structural protection
    clean_query = sql_query.strip().lower()
    if not (clean_query.startswith("select") or clean_query.startswith("with")):
        return "Error: Only read-only operations (SELECT) are permitted."

    try:
        with get_db_connection() as conn:
            # Using RealDictCursor so rows return as key-value pairs for cleaner output
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql_query)
                rows = cur.fetchall()
                
                if not rows:
                    return "Query executed successfully. 0 rows returned."
                
                # Format output as clean lines
                total_rows = len(rows)
                truncated_rows = rows[:40] # Cap output to save context window space
                
                output = f"Returned {total_rows} rows (showing top {len(truncated_rows)}):\n\n"
                
                # Create a simple plain-text table header
                headers = truncated_rows[0].keys()
                output += " | ".join(headers) + "\n" + "-" * 50 + "\n"
                
                for row in truncated_rows:
                    output += " | ".join(str(row[h]) for h in headers) + "\n"
                    
                if total_rows > 40:
                    output += f"\n... [{total_rows - 40} more rows truncated for space]"
                    
                return output
    except Exception as e:
        return f"SQL Execution Error: {str(e)}"

# ... (keep your existing imports, FastMCP initialization, and tools up here) ...

if __name__ == "__main__":
    # Check if we are running a manual local test
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        print("Checking database connection...")
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' LIMIT 5;")
            rows = cur.fetchall()
            print("Successfully connected to PostgreSQL 'electromart'!")
            print("Sample tables found:", [r[0] for r in rows])
            cur.close()
            conn.close()
        except Exception as e:
            print(f"Database connection failed: {e}")
    else:
        # Normal MCP server startup path
        mcp.run()
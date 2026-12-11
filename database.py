"""Sample SQLite data and trusted resource metadata."""
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / 'analytics.db'
RESOURCES = {
    'finance_data': {'department': 'Finance', 'sensitivity': 'high'},
    'sales_data': {'department': 'Sales', 'sensitivity': 'medium'},
    'public_analytics': {'department': 'Public', 'sensitivity': 'low'},
}
TENANTS = ('Company A', 'Company B')


def get_resource(table, tenant):
    if table not in RESOURCES or tenant not in TENANTS:
        return None
    return {'table': table, 'tenant': tenant, **RESOURCES[table]}


def initialize_database(path=DB_PATH):
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS finance_data (
            id INTEGER PRIMARY KEY, tenant TEXT, month TEXT, revenue REAL, expenses REAL);
        CREATE TABLE IF NOT EXISTS sales_data (
            id INTEGER PRIMARY KEY, tenant TEXT, product TEXT, units INTEGER, revenue REAL);
        CREATE TABLE IF NOT EXISTS public_analytics (
            id INTEGER PRIMARY KEY, tenant TEXT, metric TEXT, value INTEGER);
        ''')
        conn.executemany('INSERT OR IGNORE INTO finance_data VALUES (?, ?, ?, ?, ?)', [
            (1, 'Company A', 'November', 150000, 90000),
            (2, 'Company B', 'November', 125000, 80000)])
        conn.executemany('INSERT OR IGNORE INTO sales_data VALUES (?, ?, ?, ?, ?)', [
            (1, 'Company A', 'Laptop', 15, 600000),
            (2, 'Company B', 'Monitor', 30, 360000)])
        conn.executemany('INSERT OR IGNORE INTO public_analytics VALUES (?, ?, ?, ?)', [
            (1, 'Company A', 'Monthly visitors', 1200),
            (2, 'Company B', 'Monthly visitors', 950)])


def read_records(table, tenant, path=DB_PATH):
    # SQL identifiers cannot be bound as parameters; validate against an allowlist.
    if get_resource(table, tenant) is None:
        raise ValueError('Unknown resource')
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(f'SELECT * FROM {table} WHERE tenant = ?', (tenant,))
        return [dict(row) for row in rows]

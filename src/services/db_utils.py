from fastapi import HTTPException
from psycopg2.extras import RealDictCursor


def rows(conn, statement, args=()):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(statement, args)
        return [dict(row) for row in cur.fetchall()]


def one(conn, statement, args=(), message="Record not found"):
    result = rows(conn, statement, args)
    if not result:
        raise HTTPException(404, message)
    return result[0]


def execute(conn, statement, args=()):
    with conn.cursor() as cur:
        cur.execute(statement, args)

"""A disposable SQLite user list, loopback JSON API and Python client."""
from contextlib import closing, contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import sqlite3
from threading import Thread


def seed(db, id_type, ids):
    column = "INTEGER" if id_type == "integer" else "TEXT"
    db.execute(f"CREATE TABLE users (identifier {column} PRIMARY KEY)")
    db.executemany("INSERT INTO users VALUES (?)", [(value,) for value in ids])
    db.commit()


def read_ids(db, order):
    query = {"asc": "SELECT identifier FROM users ORDER BY identifier ASC",
             "desc": "SELECT identifier FROM users ORDER BY identifier DESC"}
    return [row[0] for row in db.execute(query[order])]


@contextmanager
def serve(db, contract, settings):
    """One loopback server per suite. Only its handler reads the DB while running."""
    class Handler(BaseHTTPRequestHandler):
        timeout = 3

        def do_GET(self):
            if self.path != contract["endpoint"]:
                self.send_error(404)
                return
            ids = read_ids(db, settings["Database"]["order"])
            records = [{contract["id_field"]: value} for value in ids]
            body = json.dumps({settings["Backend"]["write_key"]: records}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()


def fetch(port, path):
    with closing(HTTPConnection("127.0.0.1", port, timeout=3)) as client:
        client.request("GET", path)
        response = client.getresponse()
        data = response.read()
        return response.status, json.loads(data) if response.status == 200 else None


def decode(body, key, field):
    if not isinstance(body, dict) or not isinstance(body.get(key), list):
        return None
    rows = body[key]
    if any(not isinstance(row, dict) or field not in row for row in rows):
        return None
    return [row[field] for row in rows]

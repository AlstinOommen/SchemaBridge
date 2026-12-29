"""Loopback-only experiment server. Run with Python 3.12."""

import csv
import json
import sys
from inspect import signature
from pathlib import Path
from wsgiref.simple_server import make_server

import experiment
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent
PORT = 8712


def application(env, start):
    def respond(status, data, mime="application/json"):
        start(
            status,
            [
                ("Content-Type", mime + "; charset=utf-8"),
                ("Cache-Control", "no-store"),
                ("X-Content-Type-Options", "nosniff"),
                (
                    "Content-Security-Policy",
                    "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
                ),
            ],
        )
        return [data]

    origin = f"http://127.0.0.1:{PORT}"
    if env.get("HTTP_HOST") != origin[7:] or env.get("HTTP_ORIGIN", origin) != origin:
        return respond("403 Forbidden", b"{}")
    if env["PATH_INFO"] == "/" and env["REQUEST_METHOD"] == "GET":
        return respond("200 OK", (ROOT / "index.html").read_bytes(), "text/html")
    if env["PATH_INFO"] not in ("/run", "/export") or env["REQUEST_METHOD"] != "POST":
        return respond("404 Not Found", b"{}")
    try:
        n = int(env.get("CONTENT_LENGTH") or 0)
        if not 0 < n <= 65000 or env.get("CONTENT_TYPE") != "application/json":
            raise ValueError("Send JSON under 65 KB")
        args = json.loads(env["wsgi.input"].read(n))
        action = experiment.project if env["PATH_INFO"] == "/export" else experiment.run
        params = signature(action).parameters
        if not isinstance(args, dict) or any(
            k not in params or type(v) is not params[k].annotation
            for k, v in args.items()
        ):
            raise ValueError("Unexpected parameter or type")
        signature(action).bind(**args)
        with threadpool_limits(limits=1):
            result = action(**args)
        return respond("200 OK", json.dumps(result, allow_nan=False).encode())
    except (ValueError, TypeError, csv.Error, RecursionError) as exc:
        return respond(
            "400 Bad Request", json.dumps({"error": str(exc)[:150]}).encode()
        )


if __name__ == "__main__":
    if sys.argv[1:] == ["evaluate"]:
        with threadpool_limits(limits=1):
            print(json.dumps(experiment.evaluate(), indent=2, allow_nan=False))
    else:
        try:
            listener = make_server("127.0.0.1", PORT, application)
        except OSError as exc:
            if exc.errno not in (48, 98, 10048):
                raise
            listener = make_server("127.0.0.1", 0, application)
            PORT = listener.server_port
        with listener as server:
            print(f"Open http://127.0.0.1:{PORT}", flush=True)
            if "--open" in sys.argv:
                import webbrowser

                webbrowser.open(f"http://127.0.0.1:{PORT}/")
            server.serve_forever()

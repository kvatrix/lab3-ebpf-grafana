#!/usr/bin/env python3
"""Публикация двух счётчиков bpftrace в текстовом формате Prometheus."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import re
import subprocess
import threading
import time

PROGRAM = """
tracepoint:sched:sched_process_exec { @execs = count(); }
tracepoint:sched:sched_process_fork { @forks = count(); }
interval:s:1 { print(@execs); print(@forks); }
"""

snapshot = None


class Metrics(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/metrics":
            self.send_error(404)
            return
        current = snapshot
        if current is None or time.monotonic() - current[0] > 5:
            self.send_error(503, "No fresh data from bpftrace")
            return
        _, execs, forks = current
        data = (
            "# HELP lab_exec_total Successful program executions.\n"
            "# TYPE lab_exec_total counter\n"
            f"lab_exec_total {execs}\n"
            "# HELP lab_fork_total Created tasks, including threads.\n"
            "# TYPE lab_fork_total counter\n"
            f"lab_fork_total {forks}\n"
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def main():
    global snapshot
    bridge = subprocess.check_output(["ip", "-j", "-4", "addr", "show", "dev", "docker0"])
    gateway = json.loads(bridge)[0]["addr_info"][0]["local"]
    server = HTTPServer((gateway, 9108), Metrics)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    values = {}
    with subprocess.Popen(["bpftrace", "-q", "-B", "line", "-e", PROGRAM],
                          text=True, stdout=subprocess.PIPE) as trace:
        for line in trace.stdout:
            match = re.fullmatch(r"@(execs|forks): (\d+)", line.strip())
            if match:
                values[match[1]] = int(match[2])
                if len(values) == 2:
                    snapshot = (time.monotonic(), values["execs"], values["forks"])
                    values.clear()
    raise SystemExit("bpftrace stopped")


if __name__ == "__main__":
    main()

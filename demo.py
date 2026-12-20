#!/usr/bin/env python3
"""Два типа нагрузки: запуск программ и создание потоков в одном процессе."""
import subprocess
import threading
import time

for mode in ("exec", "threads", "exec"):
    print("Нагрузка:", mode, flush=True)
    for _ in range(150):
        if mode == "exec":
            subprocess.run(["/bin/true"], check=True)
        else:
            for _ in range(2):
                thread = threading.Thread(target=lambda: None)
                thread.start()
                thread.join()
        time.sleep(0.05)
    if mode == "threads":
        time.sleep(9)

#!/usr/bin/env python3
"""System health monitor: checks CPU, memory, disk and process count (Linux only).
Prints a report and appends alerts to system_health.log. Exit code 1 if any alert."""
import datetime
import os
import shutil
import time

CPU_MAX = 80        # percent
MEM_MAX = 80        # percent
DISK_MAX = 80       # percent
PROC_MAX = 300      # number of running processes
LOG_FILE = "system_health.log"


def cpu_percent(interval=1.0):
    """CPU usage over `interval` seconds, from /proc/stat."""
    def read():
        with open("/proc/stat") as f:
            vals = list(map(int, f.readline().split()[1:]))
        idle = vals[3] + vals[4]          # idle + iowait
        return idle, sum(vals)
    idle1, total1 = read()
    time.sleep(interval)
    idle2, total2 = read()
    total = total2 - total1
    return 100.0 * (1 - (idle2 - idle1) / total) if total else 0.0


def mem_percent():
    """Memory usage, from /proc/meminfo."""
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            key, val = line.split(":")
            info[key] = int(val.split()[0])
    return 100.0 * (1 - info["MemAvailable"] / info["MemTotal"])


def disk_percent(path="/"):
    usage = shutil.disk_usage(path)
    return 100.0 * usage.used / usage.total


def process_count():
    return sum(1 for name in os.listdir("/proc") if name.isdigit())


def fmt(value, unit):
    return f"{value:.1f}{unit}" if unit else str(value)


def main():
    checks = [
        ("CPU usage", cpu_percent(), CPU_MAX, "%"),
        ("Memory usage", mem_percent(), MEM_MAX, "%"),
        ("Disk usage (/)", disk_percent(), DISK_MAX, "%"),
        ("Running processes", process_count(), PROC_MAX, ""),
    ]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    alerts = []
    print(f"System health report - {now}")
    for name, value, limit, unit in checks:
        status = "OK   " if value <= limit else "ALERT"
        print(f"  [{status}] {name}: {fmt(value, unit)} (limit {limit}{unit})")
        if value > limit:
            alerts.append(f"{now} ALERT {name} = {fmt(value, unit)} exceeds {limit}{unit}")
    if alerts:
        with open(LOG_FILE, "a") as f:
            f.write("\n".join(alerts) + "\n")
        print(f"{len(alerts)} alert(s) written to {LOG_FILE}")
    raise SystemExit(1 if alerts else 0)


main()

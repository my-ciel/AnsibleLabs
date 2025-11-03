#!/usr/bin/env python3
import os, time, json, subprocess
from datetime import datetime

LOG = "/var/log/metrics.jsonl"
INTERVAL = 60  # seconds

def read(path):
    try:
        with open(path) as f:
            return f.read()
    except Exception:
        return ""

def ss_summary():
    try:
        out = subprocess.check_output(["ss", "-s"]).decode().strip().splitlines()
        return " | ".join(out)
    except Exception:
        return ""

def df_root():
    try:
        out = subprocess.check_output(["df", "-B1", "/"]).decode().splitlines()[1].split()
        return {"total": int(out[1]), "used": int(out[2]), "avail": int(out[3])}
    except Exception:
        return {}

def cpu_pct(prev, curr):
    p = list(map(int, prev.split()[1:]))
    c = list(map(int, curr.split()[1:]))
    dt = sum(c) - sum(p)
    di = c[3] - p[3]
    return round(100.0 * (1.0 - (di / dt)), 2) if dt > 0 else None

def main():
    os.makedirs("/var/log", exist_ok=True)
    prev = None
    while True:
        ts = datetime.utcnow().isoformat() + "Z"
        lines = read("/proc/stat").splitlines()
        curr = next((ln for ln in lines if ln.startswith("cpu ")), None)
        cpu = cpu_pct(prev, curr) if prev and curr else None
        prev = curr
        # net bytes
        net = {}
        for ln in read("/proc/net/dev").splitlines()[2:]:
            parts = ln.split()
            iface = parts[0].strip(":"); rx = int(parts[1]); tx = int(parts[9])
            net[iface] = {"rx": rx, "tx": tx}
        # mem
        mem = {}
        for ln in read("/proc/meminfo").splitlines():
            k, v = ln.split(":", 1)
            mem[k.strip()] = v.strip()
        payload = {
            "ts": ts,
            "host": os.uname().nodename,
            "cpu_pct": cpu,
            "mem_total": mem.get("MemTotal"),
            "mem_avail": mem.get("MemAvailable"),
            "disk_root": df_root(),
            "ss": ss_summary(),
            "net_bytes": net,
        }
        with open(LOG, "a") as f:
            f.write(json.dumps(payload) + "\n")
        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()

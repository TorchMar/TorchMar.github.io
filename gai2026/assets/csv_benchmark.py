"""在 Windows 下运行 python csv_benchmark.py。只使用标准库和临时生成的模拟日志。"""

# 文章所用的本机实测记录，重新运行时数值会随机器和负载变化。
# CSV 共 15,591,399 字节，含 50,085 次 504。耗时单位为秒，峰值工作集单位为 MiB。
# 轮次   全部读入耗时   峰值工作集    逐行处理耗时   峰值工作集
#   1     1.575955    352.019531     1.442947     17.984375
#   2     1.679694    353.253906     1.341472     18.011719
#   3     1.749968    353.425781     1.452034     18.222656
#   4     1.530521    352.464844     1.411165     17.925781
#   5     1.568262    351.941406     1.362522     18.218750

import csv
import ctypes
import json
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from statistics import median


def make_csv(path):
    rng = random.Random(20261214)
    routes = ["/orders", "/cart", "/items", "/search", "/users",
              "/checkout", "/pay", "/stock", "/shipping", "/returns"]
    expected = {route: [0, 0, 0, 0] for route in routes}
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["route", "status", "latency_ms"])
        for _ in range(1_000_000):
            route = rng.choice(routes)
            status = 504 if rng.randrange(20) == 0 else 200
            ms = rng.randrange(1000)
            writer.writerow([route, status, ms])
            counts = expected[route]
            counts[0] += 1
            counts[1] += status == 504
            counts[2] += ms
            counts[3] = max(ms, counts[3])
    return expected


def update_stats(stats, row):
    ms = int(row["latency_ms"])
    s = stats.setdefault(row["route"], [0, 0, 0, 0])
    s[0] += 1
    s[1] += 500 <= int(row["status"]) < 600
    s[2] += ms
    s[3] = max(s[3], ms)


def read_csv(path, mode):
    stats = {}
    with open(path, encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f)
        if mode == "list":
            rows = list(rows)
        for row in rows:
            update_stats(stats, row)
    return stats


def peak_working_set():
    # Windows PROCESS_MEMORY_COUNTERS，PeakWorkingSetSize 的单位为字节。
    class Counters(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("remaining", ctypes.c_size_t * 7),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    query = kernel.K32GetProcessMemoryInfo
    query.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
    counters = Counters(cb=ctypes.sizeof(Counters))
    if not query(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return counters.PeakWorkingSetSize


def benchmark():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "requests.csv"
        expected = make_csv(path)
        print("CSV bytes:", path.stat().st_size, "expected:", expected)
        path.read_bytes()  # 先读一次，尽量减小文件缓存的影响。
        results = {"list": [], "stream": []}
        for _ in range(5):
            for mode, runs in results.items():
                command = [sys.executable, "-B", __file__, mode, str(path)]
                stats, seconds, peak = json.loads(subprocess.check_output(command))
                if stats != expected:
                    raise ValueError(f"{mode} 的逐路由汇总与生成数据不符")
                runs.append((seconds, peak / 2**20))
                print(f"{mode:6}  {seconds:.6f} s  {peak / 2**20:.6f} MiB")
        for mode, runs in results.items():
            times, peaks = zip(*runs)
            print(f"{mode:6} median  {median(times):.6f} s  {median(peaks):.6f} MiB")


if __name__ == "__main__":
    if sys.platform != "win32":
        sys.exit("本脚本使用 Windows 进程工作集计数器，请在 Windows 上运行。")
    if len(sys.argv) == 3 and sys.argv[1] in ("list", "stream"):
        start = time.perf_counter()
        data = read_csv(sys.argv[2], sys.argv[1])
        elapsed = time.perf_counter() - start
        print(json.dumps([data, elapsed, peak_working_set()]))
    else:
        benchmark()

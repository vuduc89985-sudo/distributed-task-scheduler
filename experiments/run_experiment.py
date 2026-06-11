"""
experiments/run_experiment.py
------------------------------
Generic experiment runner. Launches one master + N workers, submits T tasks,
waits until all are completed, and prints the completion time, throughput,
and average response time.

Used to drive:
  Experiment 1 (Scalability): vary --workers (1,2,4,8) with --tasks 100
  Experiment 2 (Scheduling Policies): vary --policy with fixed --workers

Example:
  python3 run_experiment.py --workers 4 --tasks 100 --policy fifo \
      --type prime_count --input 200000
"""

import subprocess
import sys
import os
import time
import argparse

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(THIS_DIR)
sys.path.insert(0, BASE)

from client import submit_tasks, get_stats  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--tasks", type=int, default=100)
    p.add_argument("--policy", choices=["fifo", "round_robin", "least_loaded"], default="fifo")
    p.add_argument("--type", default="prime_count")
    p.add_argument("--input", default="200000")
    p.add_argument("--cores-per-worker", type=int, default=1)
    p.add_argument("--worker-port", type=int, default=6100)
    p.add_argument("--client-port", type=int, default=6101)
    args = p.parse_args()

    procs = []
    try:
        master = subprocess.Popen(
            [sys.executable, os.path.join(BASE, "master.py"),
             "--worker-port", str(args.worker_port),
             "--client-port", str(args.client_port),
             "--policy", args.policy],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        procs.append(master)
        time.sleep(1.0)

        for i in range(1, args.workers + 1):
            w = subprocess.Popen(
                [sys.executable, os.path.join(BASE, "worker.py"),
                 "--master-port", str(args.worker_port),
                 "--worker-id", str(i),
                 "--cpu-cores", str(args.cores_per_worker)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            procs.append(w)
        time.sleep(1.0)

        tasks = [(args.type, args.input) for _ in range(args.tasks)]
        start = time.time()
        submit_tasks("127.0.0.1", args.client_port, tasks)

        stats = None
        while True:
            stats = get_stats("127.0.0.1", args.client_port)
            if stats["completed"] >= args.tasks:
                break
            time.sleep(0.3)
        elapsed = time.time() - start

        throughput = args.tasks / elapsed if elapsed > 0 else 0.0
        print("workers=%d policy=%s tasks=%d completion_time=%.3fs "
              "throughput=%.3f tasks/s avg_response_time=%.3fs"
              % (args.workers, args.policy, args.tasks, elapsed,
                 throughput, stats["avg_response_time"]))

    finally:
        for proc in procs:
            proc.terminate()
        for proc in procs:
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()

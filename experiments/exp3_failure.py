"""
experiments/exp3_failure.py
-----------------------------
Experiment 3: Failure Recovery (Section 10).

Starts a master + 3 workers, submits 20 long-ish tasks, then sends
SIGKILL (kill -9) to worker 2 mid-execution to simulate a crash.
Verifies that the master detects the failure (heartbeat timeout),
requeues worker 2's RUNNING task(s), and that ALL 20 tasks eventually
complete (no task lost).

Run:
    python3 exp3_failure.py
"""

import subprocess
import sys
import os
import time
import signal

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(THIS_DIR)
sys.path.insert(0, BASE)

from client import submit_tasks, get_stats  # noqa: E402

WORKER_PORT = 6900
CLIENT_PORT = 6901
NUM_TASKS = 20


def main():
    procs = []
    try:
        master = subprocess.Popen(
            [sys.executable, os.path.join(BASE, "master.py"),
             "--worker-port", str(WORKER_PORT),
             "--client-port", str(CLIENT_PORT),
             "--policy", "least_loaded"])
        procs.append(master)
        time.sleep(1.0)

        workers = []
        for i in range(1, 4):
            w = subprocess.Popen(
                [sys.executable, os.path.join(BASE, "worker.py"),
                 "--master-port", str(WORKER_PORT),
                 "--worker-id", str(i),
                 "--cpu-cores", "1"])
            workers.append(w)
            procs.append(w)
        time.sleep(1.0)

        # Long-ish CPU-bound tasks (~1.5-2s each) so we have time to kill a
        # worker mid-flight, while it is RUNNING a task.
        tasks = [("prime_count", "100000000") for _ in range(NUM_TASKS)]
        submit_tasks("127.0.0.1", CLIENT_PORT, tasks)
        print("Submitted %d tasks." % NUM_TASKS)

        time.sleep(0.5)
        print(">>> Killing worker 2 with SIGKILL (simulating crash) ...")
        workers[1].send_signal(signal.SIGKILL)

        start = time.time()
        while True:
            stats = get_stats("127.0.0.1", CLIENT_PORT)
            print("t=%5.1fs  ready=%d running=%d completed=%d  workers=%s"
                  % (time.time() - start, stats["ready"], stats["running"],
                     stats["completed"], stats["workers"]))
            if stats["completed"] >= NUM_TASKS:
                break
            if time.time() - start > 120:
                print("Timed out waiting for completion!")
                break
            time.sleep(1.0)

        if stats["completed"] >= NUM_TASKS:
            print("\nSUCCESS: all %d tasks completed despite worker 2 failing. "
                  "No task lost." % NUM_TASKS)
        else:
            print("\nFAILURE: only %d/%d tasks completed." % (stats["completed"], NUM_TASKS))

    finally:
        for proc in procs:
            if proc.poll() is None:
                proc.terminate()
        for proc in procs:
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()

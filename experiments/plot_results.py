"""
experiments/plot_results.py
----------------------------
Runs Experiment 1 (Scalability) and Experiment 2 (Scheduling Policies),
collecting metrics by calling run_experiment.py as a subprocess, then
plots:
  - exp1_scalability.png : Workers vs Completion Time / Throughput
  - exp2_policies.png    : Workers vs Avg Response Time, one line per policy

Requires matplotlib:
    pip3 install matplotlib --break-system-packages

Run:
    python3 plot_results.py
"""

import subprocess
import sys
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

THIS_DIR = os.path.dirname(os.path.abspath(__file__))


def run_one(workers, policy, tasks=40, task_type="prime_count", input_val="100000",
            wp=6300, cp=6301):
    out = subprocess.run(
        [sys.executable, os.path.join(THIS_DIR, "run_experiment.py"),
         "--workers", str(workers), "--tasks", str(tasks), "--policy", policy,
         "--type", task_type, "--input", input_val,
         "--worker-port", str(wp), "--client-port", str(cp)],
        capture_output=True, text=True
    )
    line = out.stdout.strip()
    print(line if line else out.stderr)
    completion = float(re.search(r"completion_time=([\d.]+)", line).group(1))
    throughput = float(re.search(r"throughput=([\d.]+)", line).group(1))
    avg_rt = float(re.search(r"avg_response_time=([\d.]+)", line).group(1))
    return completion, throughput, avg_rt


def experiment1():
    """Experiment 1: Scalability - fixed 100 tasks, vary number of workers."""
    worker_counts = [1, 2, 4, 8]
    completions, throughputs = [], []
    port = 6400
    for w in worker_counts:
        c, t, _ = run_one(w, "least_loaded", tasks=100,
                           task_type="prime_count", input_val="100000",
                           wp=port, cp=port + 1)
        completions.append(c)
        throughputs.append(t)
        port += 10

    fig, ax1 = plt.subplots()
    ax1.plot(worker_counts, completions, marker="o", color="tab:blue", label="Completion time (s)")
    ax1.set_xlabel("Number of Workers")
    ax1.set_ylabel("Completion time (s)", color="tab:blue")

    ax2 = ax1.twinx()
    ax2.plot(worker_counts, throughputs, marker="s", color="tab:red", label="Throughput (tasks/s)")
    ax2.set_ylabel("Throughput (tasks/s)", color="tab:red")

    plt.title("Experiment 1: Scalability (100 tasks)")
    fig.tight_layout()
    out_path = os.path.join(THIS_DIR, "exp1_scalability.png")
    plt.savefig(out_path)
    plt.close(fig)
    print("Saved", out_path)


def experiment2():
    """Experiment 2: compare FIFO / Round Robin / Least Loaded."""
    worker_counts = [1, 2, 4, 8]
    policies = ["fifo", "round_robin", "least_loaded"]
    port = 6500

    plt.figure()
    for policy in policies:
        avg_rts = []
        for w in worker_counts:
            _, _, avg_rt = run_one(w, policy, tasks=40,
                                    task_type="prime_count", input_val="100000",
                                    wp=port, cp=port + 1)
            avg_rts.append(avg_rt)
            port += 10
        plt.plot(worker_counts, avg_rts, marker="o", label=policy)

    plt.xlabel("Number of Workers")
    plt.ylabel("Average Response Time (s)")
    plt.title("Experiment 2: Scheduling Policy Comparison (40 tasks)")
    plt.legend()
    out_path = os.path.join(THIS_DIR, "exp2_policies.png")
    plt.savefig(out_path)
    plt.close()
    print("Saved", out_path)


if __name__ == "__main__":
    experiment1()
    experiment2()

"""Independent repeat of the 200 runs in pull request 4, and 200 new ones.

same: the 40 plans and seeds 42 to 46 of the pull request. Every row should match the committed one.
new:  40 other plans (random generator seed 4096) and seeds 47 to 51, which the pull request did not use.

Fixed before any run: the green wave "holds" on the new plans if it loses fewer person-hours and vehicle-hours than all 40.
The queue claim "holds" if the 95% interval of the paired difference to the new random mean includes zero.
"""
import csv, json, random, statistics, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import offset_sensitivity as pr  # noqa: E402

FOLDER = ROOT / "review"
SETS = {"same": (pr.PLAN_RNG_SEED, range(42, 47)), "new": (4096, range(47, 52))}


def job(item):
    return pr._job(item)


def run(kind, shard, shards):
    number, seeds = SETS[kind]
    pr.PLAN_RNG_SEED = number
    plans = pr.draw_plans(json.loads(pr.TOPO_FILE.read_text(encoding="utf-8")))
    jobs = [(i, plan, seed, 34000 + n) for n, (i, plan, seed) in enumerate((i, p, s) for i, p in enumerate(plans) for s in seeds)]
    jobs = jobs[shard::shards]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(job, jobs))
    with open(FOLDER / f"{kind}-{shard}.csv", "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "runs")


def compare():
    read = lambda path: list(csv.DictReader(open(path, encoding="utf-8")))
    runs = {(r["exp_id"], int(r["seed"])): r for r in read(ROOT / "results" / "runs.csv")}
    for kind, (_, seeds) in SETS.items():
        rows = sorted((r for f in sorted(FOLDER.glob(f"{kind}-*.csv")) for r in read(f)), key=lambda r: (r["plan_id"], r["seed"]))
        print(f"\n{kind}: {len(rows)} runs, {len({r['plan_id'] for r in rows})} plans, seeds {seeds[0]} to {seeds[-1]}")
        if kind == "same":
            old = read(pr.RUNS_CSV)
            equal = sum(a == b for a, b in zip(rows, sorted(old, key=lambda r: (r["plan_id"], r["seed"]))))
            print(f"  rows equal to the committed file, every column: {equal} of {len(old)}")
        print("  runs with a teleport or a collision:", sum(int(r["teleports"]) + int(r["collisions"]) > 0 for r in rows),
              "| with unfinished trips:", sum(int(r["unfinished_measured"]) + int(r["uninserted_vehicles"]) > 0 for r in rows))
        for m in pr.METRICS:
            mean = lambda e: statistics.mean(float(runs[e, s][m]) for s in seeds)
            plans = {}
            for r in rows:
                plans.setdefault(r["plan_id"], []).append(float(r[m]))
            means = [statistics.mean(v) for v in plans.values()]
            wave, start = mean("EXP-02"), mean("EXP-00")
            gaps = [float(runs["EXP-02", s][m]) - statistics.mean(float(r[m]) for r in rows if int(r["seed"]) == s) for s in seeds]
            half = 2.776 * statistics.stdev(gaps) / len(gaps) ** .5
            print(f"  {m}: all start together {start:.2f} | random mean {statistics.mean(means):.2f} ({min(means):.2f} to {max(means):.2f}) | wave {wave:.2f}, "
                  f"{100 * (wave / statistics.mean(means) - 1):+.1f}% | plans below the wave {sum(v < wave for v in means)} | below all-start-together {sum(v < start for v in means)} "
                  f"| paired gap {statistics.mean(gaps):+.2f} ± {half:.2f}")


if __name__ == "__main__":
    compare() if sys.argv[1] == "compare" else run(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))

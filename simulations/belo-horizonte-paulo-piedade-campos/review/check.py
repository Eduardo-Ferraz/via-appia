"""Repeat of pull request 3, and a test of one assumption: 1,000 cars per hour in each direction of the avenue.

same:   the 360 runs of the pull request. Every row should match the committed one.
avenue: 600 and 1,400 cars per hour in each direction instead, seeds 42 to 51, 600 to 1,200 cars entering the roundabout.

Fixed before any run. The page says that 10 more seconds of side green help from about 800 cars per hour when traffic
heads to the avenue, and make things worse when it arrives from the avenue. Each part holds at another avenue volume if
the 95% range of the change in total hours lost, paired by seed, keeps its sign at 800, 1,000 and 1,200 cars per hour.
"""
import csv, statistics, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import run as model  # noqa: E402

FOLDER = ROOT / "review"


def work(item):
    volume, job = item
    model.AVENUE_VPH = volume
    return {"avenue_vph": volume, **model.run_one(job)}


def jobs():
    same = [(1000, (p, s, lv, sd)) for p in model.PATTERNS for lv in model.LEVELS for s in model.SCENARIOS for sd in model.SEEDS]
    other = [(v, (p, s, lv, sd)) for v in (600, 1400) for p in model.PATTERNS for lv in (600, 800, 1000, 1200)
             for s in ("reference", "side_green_plus_10s") for sd in model.SEEDS]
    # The model uses fixed ports from 34100 up. One of them is taken on GitHub's machines, twice in two tries, and stops everything.
    # No port given: TraCI picks a free one. The port does not enter the simulation.
    return [(v, (*j, None)) for v, j in same + other]


def run(shard, shards):
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(work, jobs()[shard::shards]))
    with open(FOLDER / f"part-{shard}.csv", "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "runs")


def compare():
    read = lambda path: list(csv.DictReader(open(path, encoding="utf-8")))
    rows = [r for f in sorted(FOLDER.glob("part-*.csv")) for r in read(f)]
    order = lambda r: (int(r["avenue_vph"]), r["pattern"], int(r["level"]), r["scenario"], int(r["seed"]))
    rows.sort(key=order)
    with open(FOLDER / "runs.csv", "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    key = lambda r: (r["pattern"], r["level"], r["scenario"], r["seed"])
    old = {key(r): r for r in read(ROOT / "results" / "runs.csv")}
    mine = [{k: v for k, v in r.items() if k != "avenue_vph"} for r in rows if r["avenue_vph"] == "1000"]
    print(f"rows equal to the committed file, every column: {sum(old.get(key(r)) == r for r in mine)} of {len(old)}")
    print("all runs:", len(rows), "| teleports", sum(int(r["teleports"]) for r in rows), "| collisions", sum(int(r["collisions"]) for r in rows),
          "| missing or unfinished trips", sum(int(r["missing_or_unfinished"]) for r in rows))
    print("\n10 more seconds of side green, change in total hours lost, paired by seed")
    print("pattern | avenue cars per hour, each direction | roundabout cars per hour | change ± 95% | blocked in the reference | avenue delay, reference to changed")
    cells = {}
    for r in rows:
        cells.setdefault((r["pattern"], int(r["avenue_vph"]), int(r["level"])), {})[r["scenario"], r["seed"]] = r
    for (pattern, volume, level), found in sorted(cells.items(), reverse=True):
        seeds = [s for sc, s in found if sc == "reference"]
        gap = lambda m: [float(found["side_green_plus_10s", s][m]) - float(found["reference", s][m]) for s in seeds]
        avg = lambda sc, m: statistics.mean(float(found[sc, s][m]) for s in seeds)
        change = gap("total_vehicle_hours_lost")
        half = 2.262 * statistics.stdev(change) / len(change) ** .5
        print(f"{pattern} | {volume} | {level} | {statistics.mean(change):+.1f} ± {half:.1f} | {avg('reference', 'spillback_pct_of_hour'):.0f}% | "
              f"{avg('reference', 'avenue_delay_s'):.0f} s to {avg('side_green_plus_10s', 'avenue_delay_s'):.0f} s")


if __name__ == "__main__":
    compare() if sys.argv[1] == "compare" else run(int(sys.argv[1]), int(sys.argv[2]))

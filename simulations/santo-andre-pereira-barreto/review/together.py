"""Both sets joined: 400 runs, 80 plans, 10 seeds. Decided after seeing each set alone, so read it as a description.

The gap is the wave minus the mean of the 40 random plans, seed by seed. 95% ranges with Student's t.
"""
import csv, statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
read = lambda path: list(csv.DictReader(open(path, encoding="utf-8")))
runs = {(r["exp_id"], int(r["seed"])): r for r in read(ROOT / "results" / "runs.csv")}
rows = [r for kind in ("same", "new") for r in read(ROOT / "review" / f"{kind}.csv")]
clean = {(int(r["seed"]), r["plan_id"]) for r in rows if int(r["teleports"]) + int(r["collisions"]) == 0}
seeds = sorted({int(r["seed"]) for r in rows})
print(len(rows), "runs, seeds", seeds)
for m in ("veh_hours_total", "person_hours_lost", "cross_max_queue_veh", "ped_mean_wait_s", "trolley_nb_speed_kmh"):
    for name, keep in (("all runs", lambda r: True), ("without teleports or collisions", lambda r: (int(r["seed"]), r["plan_id"]) in clean)):
        wave = {s: float(runs["EXP-02", s][m]) for s in seeds}
        gaps = [wave[s] - statistics.mean(float(r[m]) for r in rows if int(r["seed"]) == s and keep(r)) for s in seeds]
        half = 2.262 * statistics.stdev(gaps) / len(gaps) ** .5
        print(f"{m}, {name}: gap {statistics.mean(gaps):+.2f} ± {half:.2f} | by seed", " ".join(f"{g:+.1f}" for g in gaps))

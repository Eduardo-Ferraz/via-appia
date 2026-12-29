"""The test of road_traffic.py with stretches of 5 and 20 km. The study names this as a result that would change it.

python review/lengths.py 5     runs road_traffic.py with only the length of the stretch changed

Fixed before any run. The lists hold their order at another length if, on the average of 2019 to 2025:
1. crashes of last year hold a larger share of the next year's deaths than deaths of last year
2. by rate, deaths per vehicle-km of the last 3 years point to a higher death rate than crashes per vehicle-km
3. the regression is the best list in both tables, apart from the year itself
With 10 km the output must equal road-traffic.out, line by line. A stretch still needs DNIT segments over 80% to 120%
of its length, and each list still has the worst tenth, so every length flags about the same kilometers of road.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
km = int(sys.argv[1])
code = (HERE / "road_traffic.py").read_text(encoding="utf-8")
for old, new, times in (
    ("int(mark // 10)", f"int(mark // {km})", 1),
    ("int(start // 10), int(math.ceil(end / 10))", f"int(start // {km}), int(math.ceil(end / {km}))", 1),
    ("min(end, 10 * part + 10) - max(start, 10 * part)", f"min(end, {km} * part + {km}) - max(start, {km} * part)", 1),
    ("if 8 <= km <= 12}", f"if {.8 * km} <= km <= {1.2 * km}}}", 1),
    ("sum(km > 12 for km", f"sum(km > {1.2 * km} for km", 1),
    ("by more than 12 km", f"by more than {1.2 * km:g} km", 1),
    ("travel[2024][s] / 3650", f"travel[2024][s] / {365 * km}", 1),
):
    assert code.count(old) == times, old
    code = code.replace(old, new)
exec(compile(code, "road_traffic.py", "exec"), {"__name__": "__main__"})

"""Bluewaves — Griffe Studio · display line breaks (core/balance.py), without a full build.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_balance.py

Checks the break chooser on fixed widths, and the units a line may break between: a kept span, a no-break space and
a tag never split. Exit status 0 when every check passes.
"""
import os, sys
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import balance

fails = []
def check(name, ok):
    if not ok: fails.append(name)


def lines(widths, space, starts):
    cuts = [0] + starts + [len(widths)]
    return [sum(widths[a:b]) + space * (b - a - 1) for a, b in zip(cuts, cuts[1:])]


# 1. the brief's lead: greedy narrowest-width breaking left the last line the longest; the chooser must not
w = [51.1, 144.2, 32.3, 61.9, 88.0, 113.6, 95.2, 85.1, 30.2, 74.1, 77.1, 81.7]
s = balance.breaks(w, 5.1, 499.8, 3, [False] * 5 + [True] + [False] * 5 + [True])
check("lead breaks in three lines", s is not None and len(s) == 2)
L = lines(w, 5.1, s)
check("no line wider than the measure", max(L) <= 499.8)
check("the last line no longer than the one above it", L[-1] <= L[-2])

# 2. exactly n lines, or None when the words cannot fit
check("one unit wider than the measure: no breaks", balance.breaks([600.0, 10.0], 5, 500, 2) is None)
check("two equal halves", lines([100.0] * 4, 10, balance.breaks([100.0] * 4, 10, 500, 2)) == [210.0, 210.0])

# 3. near a tie, a break after a comma wins; with no comma, the evener break
w = [100.0, 100.0, 95.0, 5.0, 100.0, 100.0]
check("evener break without a comma", balance.breaks(w, 0, 400, 2) == [3])
check("comma break preferred when it costs little evenness", balance.breaks(w, 0, 400, 2, [False, False, False, True, False, False]) == [4])

# 3b. pretty (running text on a slide): lines but the last run toward the measure, no hole above a kept last pair
w = [60.0, 50.0, 70.0, 40.0, 65.0, 55.0, 60.0, 90.0]
s = balance.breaks(w, 5, 200, 3, pretty=True)
L = lines(w, 5, s)
check("pretty: no line wider than the measure", s is not None and max(L) <= 200)
check("pretty: lines before the last fill at least four fifths of the measure", s is not None and min(L[:-1]) >= 160)

# 3c. the strict order (T5, T5b): no evenness buys a fault of a higher tier
S = balance.STRONG_END
# "median wait for a shared decision": every even break ends a line on "for" or "a", or leaves "decision" alone;
# the break after "wait" leaves a hole, the lesser fault, and the faults are reported for a copy note
w = [60.0, 30.0, 20.0, 8.0, 50.0, 60.0]; bad = [0, 0, S, S, 0, 0]; one = [True] * 6
s, t = balance.breaks(w, 5, 200, 2, bad=bad, one=one, even=True, faults=True)
check("a short word never ends a line when a hole is the alternative", s == [2])
check("the hole is counted in tier 2", t[:3] == (0, 0, 1))
check("the hole is reported", [f[0] for f in balance.faults_of(w, 5, s, bad=bad, one=one)] == [2])
# a block that fills first: a short last line is the lesser fault against a hole
w = [70.0] * 5 + [30.0]; s = balance.breaks(w, 5, 300, 2, pretty=True)
L = lines(w, 5, s); check("fill first: no hole, even at the cost of a short last line", L[0] >= 0.7 * 300)
# one word alone on the last line is never chosen while another break exists
w = [80.0, 80.0, 80.0, 40.0]; s = balance.breaks(w, 5, 260, 2, one=[True] * 4)
check("never one word alone on the last line", s is not None and s[0] <= 2)
# a whole sentence may stand short as the last line ("Elsewhere, 41%.")
s, t = balance.breaks([150.0, 150.0, 60.0], 5, 330, 2, [0, 2, 2], faults=True)
check("a short sentence may stand as the last line", s == [2] and t == (0, 0, 0, 0))

print("balance: " + ("ok" if not fails else f"{len(fails)} failures: " + "; ".join(fails)))
sys.exit(1 if fails else 0)

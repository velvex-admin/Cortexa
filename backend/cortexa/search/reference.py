"""Problems whose best answer is published. The search must find it before it may propose anything (D-91)."""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from math import pi

from cortexa.core.cases import Case
from cortexa.core.errors import CortexaError
from cortexa.search.seek import Axis, thorough

X = dict[str, float]


def _best(axes: list[Axis], cost: Callable[[X], float], limits: Callable[[X], tuple[float, ...]]) -> float:
    """`limits`: figures that must not be above zero."""
    middle = {a.id: a.at(0.5) for a in axes}
    return thorough(axes, cost, lambda x, _: (sum(max(g, 0.0) for g in limits(x)), cost(x)), [middle], turns=100)[1][1]


def vessel() -> float:
    """The cheapest pressure vessel; its plates come in steps of a sixteenth of an inch."""
    def cost(x: X) -> float:
        a, b, r, l = x["a"] / 16, x["b"] / 16, x["r"], x["l"]
        return 0.6224 * a * r * l + 1.7781 * b * r * r + 3.1661 * a * a * l + 19.84 * a * a * r

    def limits(x: X) -> tuple[float, ...]:
        a, b, r, l = x["a"] / 16, x["b"] / 16, x["r"], x["l"]
        return -a + 0.0193 * r, -b + 0.00954 * r, 1 - (pi * r * r * l + 4 / 3 * pi * r**3) / 1296000, l / 240 - 1

    return _best([Axis("a", 1, 99, steps=True), Axis("b", 1, 99, steps=True), Axis("r", 10, 200), Axis("l", 10, 200)], cost, limits)


def spring() -> float:
    """The lightest coil spring under a load."""
    def cost(x: X) -> float:
        return (x["n"] + 2) * x["w"] * x["d"] ** 2

    def limits(x: X) -> tuple[float, ...]:
        d, w, n = x["d"], x["w"], x["n"]
        if w <= d:
            return (10 + d - w,)  # a winding cannot be narrower than its wire
        return (1 - w**3 * n / (71785 * d**4), (4 * w * w - d * w) / (12566 * (w * d**3 - d**4)) + 1 / (5108 * d * d) - 1, 1 - 140.45 * d / (w * w * n), (d + w) / 1.5 - 1)

    return _best([Axis("d", 0.05, 2, log=True), Axis("w", 0.25, 1.3), Axis("n", 2, 15)], cost, limits)


def himmelblau() -> float:
    """Five values, six conditions, two of which decide."""
    def cost(x: X) -> float:
        return 5.3578547 * x["c"] ** 2 + 0.8356891 * x["a"] * x["e"] + 37.293239 * x["a"] - 40792.141

    def limits(x: X) -> tuple[float, ...]:
        a, b, c, d, e = (x[k] for k in "abcde")
        u = 85.334407 + 0.0056858 * b * e + 0.0006262 * a * d - 0.0022053 * c * e
        v = 80.51249 + 0.0071317 * b * e + 0.0029955 * a * b + 0.0021813 * c * c
        w = 9.300961 + 0.0047026 * c * e + 0.0012547 * a * c + 0.0019085 * c * d
        return u - 92, -u, v - 110, 90 - v, w - 25, 20 - w

    return _best([Axis("a", 78, 102), Axis("b", 33, 45), Axis("c", 27, 45), Axis("d", 27, 45), Axis("e", 27, 45)], cost, limits)


NOTE = "The search rounds every size to three figures, as nobody builds closer. That costs up to one per cent."


@lru_cache(maxsize=1)
def cases() -> tuple[Case, ...]:
    return (
        Case("search-vessel", "Search", "The cheapest pressure vessel with plates in steps of 1/16 inch", 6059.714, vessel(), "", 61.0, "Yang and others, True Global Optimality of the Pressure Vessel Design Problem, arXiv 1403.7793, with proof", NOTE),
        Case("search-spring", "Search", "The lightest coil spring under a load, times 1000", 12.665, spring() * 1000, "", 0.13, "Collection of design problems, European Modeling and Simulation Symposium 2016, paper 107, tables and appendix A.3", NOTE),
        Case("search-g04", "Search", "Problem g04: five values under six conditions", -30665.539, himmelblau(), "", 60.0, "Runarsson and Yao, IEEE Transactions on Evolutionary Computation 4 (2000) 284, appendix", NOTE),
    )


def trusted() -> None:
    wrong = [c.name for c in cases() if not c.agrees]
    if wrong:
        raise CortexaError("The search does not find the published best answers on this computer, so it may not propose anything: " + "; ".join(wrong) + ".")

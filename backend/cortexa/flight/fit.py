"""Does a payload fit on a rocket: width and height, adapter, height of the centre of mass, stiffness (D-110).

The usable space under a fairing is a profile: at each height the greatest width that the payload may have. Three answers are possible.
“fits”: even the smallest cylinder around the payload lies inside. “no”: no turning of it can make it fit. “open”: only its true outline
could decide, or a figure is not published. A flight is refused only for a “no”.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

# From the outside of a fairing to its usable space, where only the outside is published: the lowest and the highest share among the
# twelve that could be read (Ariane 6; Soyuz), and the same for the height and for where the nose begins.
WIDTH = (0.85, 0.925)
HEIGHT = (0.77, 0.88)
NOSE = (1.26, 0.72)  # length of the narrowing part, in outer widths
# The smallest circle around n equal circles, in their diameter.
ROUND = (0, 1, 2, 2.155, 2.415, 2.702, 3, 3, 3.305, 3.614, 3.814, 3.924, 4.030, 4.237, 4.329, 4.522, 4.616, 4.793, 4.864, 4.864)


@dataclass
class Load:
    """What stands under the fairing. Heights in metres above the adapter, its separation ring included."""
    name: str
    kg: float
    high_m: float | None = None
    wide_m: float | None = None  # its greatest width
    deep_m: float | None = None  # the other width of a box; None: it is round
    top_m: float | None = None  # its width at the top, if it narrows
    count: int = 1  # how many alike
    cg_m: float | None = None  # height of the centre of mass of the whole
    lateral_hz: float | None = None
    axial_hz: float | None = None
    exact: bool = True  # False: a published size, of which the outline is not known
    folded: bool = True  # False: the size is that of the craft at work, not folded for the launch

    @property
    def around(self) -> float:
        """The circle around one of them."""
        return math.hypot(self.wide_m or 0, self.deep_m) if self.deep_m else float(self.wide_m or 0)

    def layer(self, n: int) -> float:
        """The circle around n of them side by side."""
        if n == 1:
            return self.around
        if self.deep_m:
            return min(math.hypot(a * float(self.wide_m or 0), math.ceil(n / a) * self.deep_m) for a in range(1, n + 1))
        return self.around * (ROUND[n] if n < len(ROUND) else 1.0 + 1.13 * math.sqrt(n - 0.5))


def allowed(profile: list[list[float]], h: float) -> float:
    """The greatest width at a height, both in metres. Above the space: nothing."""
    p = [(z / 1000, d / 1000) for z, d in profile]
    if h > p[-1][0] + 1e-9:
        return 0.0
    for (z0, d0), (z1, d1) in zip(p, p[1:], strict=False):
        if h <= z1 + 1e-9:
            if z1 == z0:
                continue
            return d0 + (d1 - d0) * max(0.0, (h - z0) / (z1 - z0))
    return p[-1][1]


def tall(profile: list[list[float]]) -> float:
    return profile[-1][0] / 1000


def room(profile: list[list[float]], width: float) -> float:
    """How high something may be that is that wide all the way up; 0 if it is too wide everywhere."""
    heights = sorted({z / 1000 for z, _ in profile})
    top = 0.0
    for z in [x * tall(profile) / 400 for x in range(401)] + heights:
        if z > 0 and allowed(profile, z) >= width - 1e-9:
            top = max(top, z)
    return top


def over(profile: list[list[float]], bottom: float, top: float, high: float) -> tuple[float, float]:
    """By how much a body sticks out at the most, and at which height. Not above 0: it lies inside."""
    foot = next((z / 1000 for z, d in profile if d / 1000 >= max(x[1] for x in profile[:4]) / 1000 - 1e-9), 0.0)  # the narrow part around the adapter is not for the payload's body
    worst = (-math.inf, 0.0)
    for z in sorted({min(high, max(foot, x[0] / 1000)) for x in profile} | {high, foot}):
        if z > high + 1e-9:
            continue
        d = bottom + (top - bottom) * (z / high if high else 0.0)
        worst = max(worst, (d - (allowed(profile, z) if z <= tall(profile) + 1e-9 else 0.0), z))
    return worst


def outside_only(name: str, wide: float, long: float | None, tight: bool) -> list[list[float]]:
    """A usable space where only the outside is known: the smallest that is likely, or the largest."""
    i = 0 if tight else 1
    d = WIDTH[i] * wide * 1000
    if long is None:
        return [[0, d], [1e6, d], [1e6 + 1, 0]]
    h = HEIGHT[i] * long * 1000
    return [[0, d], [max(0.0, h - NOSE[i] * wide * 1000), d], [h, 0.15 * d]]


def limit(points: list[list[float]], kg: float) -> float:
    """The greatest height of the centre of mass for a mass."""
    if kg <= points[0][0]:
        return points[0][1]
    for (m0, h0), (m1, h1) in zip(points, points[1:], strict=False):
        if kg <= m1:
            return h0 + (h1 - h0) * (kg - m0) / (m1 - m0)
    return points[-1][1]


def m(v: float) -> str:
    return f"{v * 100:.0f} cm" if abs(v) < 0.995 else f"{v:.2f}".rstrip("0").rstrip(".") + " m"


def said(check: str, state: str, text: str, **more: Any) -> dict[str, Any]:
    return {"check": check, "state": state, "text": text, **more}


def size(space: dict[str, Any], a: Load) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Width and height, with how the pieces are stacked."""
    if not a.high_m or not a.wide_m:
        return [said("size", "none", f"The folded size of {a.name} is not in the register, so it is not judged." if not a.exact else f"No size is entered for {a.name}, so it is not judged.")], {}
    tight, wide = space["tight"], space["generous"]
    known = space["known"]
    best: tuple[float, dict[str, Any]] | None = None
    most = 0
    for n in range(1, a.count + 24):  # how many side by side
        across = a.layer(n)
        up = room(tight, across)
        most = max(most, n * int(up / a.high_m + 1e-6))
        if n <= a.count:
            layers = math.ceil(a.count / n)
            top = a.top_m if a.count == 1 and a.top_m else across
            out, at = over(tight, across, top, layers * a.high_m)
            row = {"per_layer": n, "layers": layers, "high_m": layers * a.high_m, "wide_m": across, "top_m": top, "out_m": out, "at_m": at}
            if best is None or (out <= 1e-9) > (best[0] <= 1e-9) or (out <= 1e-9) == (best[0] <= 1e-9) and (layers < best[1]["layers"] if out <= 1e-9 else out < best[0]):
                best = (out, row)
        if across > 2 * tight[0][1] / 1000 and across > 2 * max(d for _, d in tight) / 1000:
            break
    assert best is not None
    out, how = best
    if a.count > 1:
        how["most"] = most
    who = f"{a.name}, {a.count} of them," if a.count > 1 else a.name
    stack = f", {how['per_layer']} side by side{'' if how['layers'] == 1 else ' in %d layers' % how['layers']}" if a.count > 1 else ""
    if out <= 1e-9:
        return [said("size", "fits", f"{who} {'lie' if a.count > 1 else 'lies'} inside the usable space{stack}, with {m(max(0.0, -out) / 2)} to spare on each side at {m(how['at_m'])} height.")], how
    # it sticks out: is that certain?
    h, across = how["high_m"], how["wide_m"]
    most_wide, most_high = max(d for _, d in wide) / 1000, tall(wide)
    narrow = across if a.exact else a.wide_m if a.count == 1 else 0.0
    reasons = []
    if a.count == 1 and narrow > most_wide + 1e-9:
        reasons.append(f"{m(narrow - most_wide)} too wide: it measures {m(narrow)}, and at most {m(most_wide)} fit")
    if h > most_high + 1e-9:
        reasons.append(f"{m(h - most_high)} too tall: it stands {m(h)} high, and the space ends at {m(most_high)}")
    if not reasons and a.exact:
        big, at = over(wide, across, how["top_m"], h)
        if big > 1e-9:
            reasons.append(f"{m(big)} too wide at {m(at)} height")
    if a.count > 1 and reasons and most:
        reasons.append(f"at most {most} of them fit")
    if reasons and a.folded:  # an unfolded one says nothing about the launch
        return [said("size", "no", f"{who.rstrip(',')}: {'; '.join(reasons)}.")], how
    why = "this is its size at work. Enter its size folded for the launch, then it is judged" if not a.folded else "only the outside of this fairing is published" if not known and a.exact else "only its true outline can decide"
    return [said("size", "open", f"The smallest cylinder around {who.rstrip(',')} sticks out by {m(out)} at {m(how['at_m'])} height; {why}.")], how


def carried(space: dict[str, Any], a: Load, high: float | None = None) -> list[dict[str, Any]]:
    """The adapter: how much it carries, and how high the centre of mass may lie."""
    adapters = space.get("adapters") or []
    if not adapters:
        return [said("adapter", "none", "What the adapters of this rocket carry could not be read, so it is not judged.")]
    strong = [x for x in adapters if x["kg"] is None or a.kg <= x["kg"]]
    if not strong:
        top = max(adapters, key=lambda x: x["kg"])
        if a.kg <= (space.get("carries_kg") or 0):
            return [said("adapter", "open", f"{a.kg:,.0f} kg are more than the strongest published adapter carries ({top['name']}, {top['kg']:,.0f} kg). The makers state {space['carries_kg']:,.0f} kg to a low orbit, so they must have another way to carry it.")]
        return [said("adapter", "no", f"{a.kg:,.0f} kg are {a.kg - top['kg']:,.0f} kg more than the strongest published adapter carries ({top['name']}, {top['kg']:,.0f} kg).")]
    pick = max(strong, key=lambda x: limit(x["limit"], a.kg))
    most = limit(pick["limit"], a.kg)
    out = [said("adapter", "fits", f"Adapter {pick['name']}" + (f" carries up to {pick['kg']:,.0f} kg." if pick["kg"] else "."), adapter=pick["name"])]
    cg = a.cg_m if a.cg_m is not None else None if high is None else 0.5 * high
    if cg is None:
        return [*out, said("balance", "none", "The height of the centre of mass is not known.")]
    basis = "" if a.cg_m is not None else ", taken at half the height"
    if cg <= most + 1e-9:
        return [*out, said("balance", "fits", f"The centre of mass lies {m(cg)} above the adapter{basis}; for this mass {m(most)} are allowed.")]
    text = f"The centre of mass lies {m(cg)} above the adapter{basis}, {m(cg - most)} higher than allowed for this mass ({m(most)})."
    return [*out, said("balance", "no" if a.cg_m is not None else "open", text)]


def stiff(space: dict[str, Any], a: Load) -> list[dict[str, Any]]:
    want = space.get("hz")
    if not want or a.lateral_hz is None and a.axial_hz is None:
        return []
    out = []
    for given, need, way in ((a.lateral_hz, want["lateral"], "sideways"), (a.axial_hz, want["axial"], "lengthwise")):
        if given is not None:
            out.append(said("stiffness", "fits" if given >= need else "no", f"It swings {way} at {given:g} Hz; the rocket asks for {need:g} Hz or more" + (", or the two shake each other up." if given < need else ".")))
    return out


def shaken(space: dict[str, Any], kg: float) -> str:
    for row in space.get("loads") or []:
        if row["to_kg"] is None or kg <= row["to_kg"]:
            return f"The guide of the rocket asks a payload of this mass to bear up to {row['axial'][1]:g} g lengthwise, {abs(row['axial'][0]):g} g the other way and {row['lateral']:g} g sideways."
    return ""


def judge(space: dict[str, Any], a: Load) -> dict[str, Any]:
    """One fairing."""
    rows, how = size(space, a)
    rows += carried(space, a, how.get("high_m") or a.high_m) + stiff(space, a)
    states = {r["state"] for r in rows}
    return {"fairing": space["id"], "name": space["name"], "state": "none" if rows[0]["state"] == "none" else "no" if "no" in states else "open" if "open" in states else "fits", "reasons": rows, "how": how, "loads": shaken(space, a.kg),
            "profile": space["tight"], "outer_m": space.get("outer_m"), "basis": space["basis"], "note": space.get("note", ""), "source": space.get("source")}


def choose(spaces: list[dict[str, Any]], a: Load) -> dict[str, Any] | None:
    """The fairing in which it goes best: the shortest in which it fits. If it fits in none: the longest."""
    if not spaces:
        return None
    rank = {"fits": 0, "none": 0, "open": 1, "no": 2}
    got = [judge(s, a) for s in spaces]
    return min(got, key=lambda g: (rank[g["state"]], (-1 if g["state"] == "no" else 1) * ((g["outer_m"] or [0, 0])[1] or 0)))


def spaces(entry: dict[str, Any], fairings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The usable spaces of a rocket of the register: read from its guide, or worked out from the outside."""
    carries = (entry.get("figures", {}).get("payload_leo_kg") or {}).get("value")
    out = [{**read(f), "carries_kg": carries} for f in fairings if entry["id"] in f["rockets"]]
    if out:
        return out
    f = entry.get("figures", {})
    wide, long = (f.get("fairing_diameter_m") or {}), (f.get("fairing_length_m") or {})
    if not wide.get("value"):
        return []
    return [bare(entry["id"], f"{entry['name']}, fairing", float(wide["value"]), long.get("value"), wide.get("source"))]


def read(f: dict[str, Any]) -> dict[str, Any]:
    if f.get("profile_mm"):
        return {**f, "tight": f["profile_mm"], "generous": f["profile_mm"], "known": True}
    return bare(f["id"], f["name"], *f["outer_m"], f["source"])


def bare(id: str, name: str, wide: float, long: float | None, source: str | None) -> dict[str, Any]:
    return {"id": id, "name": name, "tight": outside_only(name, wide, long, True), "generous": outside_only(name, wide, long, False), "known": False, "outer_m": [wide, long], "basis": "estimate", "source": source, "adapters": [],
            "note": f"Only the outside is known ({wide:g} m wide{f', {long:g} m long' if long else '; its length is not published'}). The usable width is taken as {WIDTH[0]:.0%} of it, the lowest share among the fairings whose guides could be read; up to {WIDTH[1]:.0%} the answer stays open."}


def own(facts: dict[str, Any]) -> list[dict[str, Any]]:
    """The space under the nose of a rocket of the owner's own, from the measures of the nose."""
    wide, long = facts.get("nose_wide_m"), facts.get("nose_long_m")
    if not wide or not long:
        return []
    return [bare("own", "Your nose", float(wide), float(long), None)]

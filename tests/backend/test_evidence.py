"""The evidence book: ranges, credibility, a file for others that another person can repeat (D-90)."""

import io
import json
import zipfile

import numpy as np
import pytest
from cortexa.core.errors import CortexaError
from cortexa.evidence import book, credibility, dossier, ranges, repeat
from cortexa.proving import sealed, trials
from cortexa.proving.judges import JUDGES, judge
from cortexa.proving.surroundings import steady


@pytest.fixture(scope="module")
def desk(shared):
    return trials.Trials(shared.environment, {})


def begin(id):
    j = judge(id)
    return j, j.KIND.clean(j.KIND.begin()) | ({"strength": 1750.0} if id == "suit" else {})


# -- ranges --------------------------------------------------------------------------------------------------------------------------------
def test_each_kind_has_values_that_are_uncertain_and_decisions_that_are_not(desk):
    for id in JUDGES:
        j, v = begin(id)
        spans = {s.id: s for s in ranges.inputs(j, v, {})}
        assert len(spans) >= 8, id
        assert not {"lat", "lon", "people", "wheels", "modules", "needed", "hours"} & spans.keys(), id
        assert all(s.low < s.value < s.high or s.value in (s.low, s.high) for s in spans.values()), id
        assert ("outside.warmth" in spans) == (id != "relay"), id


def test_how_wide_a_range_is_follows_from_where_the_value_comes_from():
    j, v = begin("rover")
    def width(basis):
        s = next(s for s in ranges.inputs(j, v, {"battery": {"basis": basis}}) if s.id == "battery")
        return (s.high - s.low) / s.value
    assert width("published") < width("measured") < width("estimate")
    own = next(s for s in ranges.inputs(j, v, {}, {"battery": 40}) if s.id == "battery")
    assert own.high == pytest.approx(1.4 * own.value) and own.why == "your own range"
    assert any(s.id == "hours" for s in ranges.inputs(j, v, {}, {"hours": 10})), "a decision can be given a range by hand"


def test_the_share_that_holds_is_the_true_share():
    """A calculation simple enough to be solved by hand: it holds where a + b > 1, both between 0 and 1: one half."""
    class Simple:
        class KIND:
            id = "simple"

        @staticmethod
        def day(values, course, **_):
            from cortexa.proving.verdict import Check, conclude
            spare = values["a"] + values["b"] - 1
            return conclude([Check("sum", "Sum", spare > 0, "", spare)], (), "Holds.", 1.0, {}, {})

    spans = [ranges.Input(x, x.upper(), "", 0.6, 0.0, 1.0, "estimate", "") for x in "ab"]
    case = trials.Case("Only case", steady("x"), {"a": 0.6, "b": 0.6})
    r = ranges.calculate(Simple, [case], spans, trials.Trials.shifted)
    assert r["cases"][0]["holds"] == pytest.approx(0.5, abs=0.02)
    low, middle, high = r["cases"][0]["checks"][0]["range"]
    assert middle == pytest.approx(0, abs=0.02) and high == pytest.approx(-low, abs=0.03) and high == pytest.approx(1 - np.sqrt(0.1), abs=0.03)
    assert r["outcome"] == "exceeds_limit" and "What fails most often" in r["summary"]
    assert r == ranges.calculate(Simple, [case], spans, trials.Trials.shifted), "the same question has the same answer"


def test_a_design_on_the_edge_is_found_out(desk):
    """With single numbers the suit just holds. A few per cent less oxygen, and it does not."""
    j, v = begin("suit")
    case = trials.Case("The planned day at the place", desk.today(j, v), v)
    assert trials.run(j, [case])["outcome"] == "within_limits"
    r = ranges.calculate(j, [case], ranges.inputs(j, v, {}), trials.Trials.shifted, 64)
    assert r["outcome"] == "exceeds_limit" and r["cases"][0]["single"] and r["cases"][0]["holds"] < 0.5
    checks = {k["id"]: k for k in r["cases"][0]["checks"]}
    assert checks["oxygen"]["swings"][0]["input"] == "oxygen" and checks["strength"]["holds"] == 1
    roomy = v | {"oxygen": 1.2, "reserve": 2.0, "co2_capacity": 1.8, "cooling_w": 1500.0, "thickness": 4.0}
    better = ranges.calculate(j, [trials.Case("The planned day", desk.today(j, roomy), roomy)], ranges.inputs(j, roomy, {}), trials.Trials.shifted, 64)
    assert better["cases"][0]["holds"] > r["cases"][0]["holds"]


# -- comparisons and trust -----------------------------------------------------------------------------------------------------------------
def test_the_book_names_every_comparison_and_what_has_none(shared):
    from cortexa.environment import reference as places
    from cortexa.operating import reference as operating
    from cortexa.search import reference as searching

    v = {"place_cases": [c.as_dict() for c in places.cases(shared.environment)], "flight_cases": []}
    b = book.whole(v, [c.as_dict() for c in operating.cases(shared.astro, shared.environment.mars)], [c.as_dict() for c in searching.cases()], None, shared.expeditions.cases())
    # these nine do not agree; the book says so with the reason beside each, and docs/PROJECT_STATE.md names them
    unmet = {c["key"]: c["note"] for c in b["cases"] if not c["agrees"]}
    assert set(unmet) == {"sound:sls-5200", "sound:sls-31900", "sound:sls-49500", "sound:saturn-pitch", "sound:antares-near",
                          "expedition:viking-load", "expedition:viking-chute", "expedition:phoenix-chute", "expedition:wings-mach"} and len(b["cases"]) >= 60
    assert all(b_["agreeing"] <= b_["count"] for b_ in b["areas"]) and all(note.startswith("Not met") for note in unmet.values()), unmet
    assert len({c["key"] for c in b["cases"]}) == len(b["cases"])
    areas = {a["id"] for a in b["areas"]}
    assert {c["area"] for c in b["cases"]} <= areas and {g["area"] for g in b["gaps"]} <= areas
    assert all(c["source"] for c in b["cases"])


def test_trust_is_never_better_than_its_reasons():
    for (what, world), (level, _) in credibility.VALIDATION.items():
        rows = {f["id"]: f for f in credibility.of(what, world, agree=(3, 3))}
        assert len(rows) == 11 and rows["review"]["level"] == rows["seen"]["level"] == 0 and rows["validation"]["level"] == level <= 2
        assert all(0 <= f["level"] <= 2 and f["why"] and f["raise"] for f in rows.values())
    assert next(f for f in credibility.of("suit", "moon", agree=(2, 3)) if f["id"] == "validation")["level"] == 0
    bare = {f["id"]: f["level"] for f in credibility.of("suit", "mars", values=["estimate", "published", "measured"])}
    done = {f["id"]: f["level"] for f in credibility.of("suit", "mars", values=["estimate", "published", "measured"], ranges={"combinations": 256})}
    assert bare["robustness"] == 0 < done["robustness"] and bare["uncertainty"] < done["uncertainty"]


# -- a file for others ------------------------------------------------------------------------------------------------------------------------
def test_what_is_kept_is_what_was_calculated(desk):
    for id in JUDGES:
        j, v = begin(id)
        cases = [sealed.seal(c) for c in desk.cases(j, "conditions", v)]
        assert sealed.read(sealed.write(cases)) == cases
        first = trials.run(j, [sealed.unseal(c) for c in cases])
        again = trials.run(j, [sealed.unseal(c) for c in sealed.read(sealed.write(cases))])
        assert first == again, id


def test_differences_are_found_and_rounding_is_not_one():
    then = {"a": {"margin": 0.5, "passes": True}, "b": 3}
    assert repeat.differences(then, {"a": {"margin": 0.500001, "passes": True}, "b": 3}) == (3, [])
    n, off = repeat.differences(then, {"a": {"margin": 0.6, "passes": False}})
    assert n == 3 and [d["point"] for d in off] == ["a › margin", "a › passes", "b"]


@pytest.mark.parametrize("body", [b"", b"PK\x03\x04", b"{}", b"words" * 100])
def test_a_foreign_file_is_refused(body):
    with pytest.raises(CortexaError):
        repeat.unpack(body)


def test_a_file_with_another_content_is_refused():
    for text in ("[]", '{"format": "other", "records": []}', '{"format": "cortexa-evidence-1", "records": 5}', "not json"):
        f = io.BytesIO()
        with zipfile.ZipFile(f, "w") as z:
            z.writestr(repeat.CONTENT, text)
        with pytest.raises(CortexaError):
            repeat.unpack(f.getvalue())


def test_words_of_others_stay_words():
    assert "<script>" not in dossier.table(["<script>"], [["<script>alert(1)</script>", 1.5]])
    assert dossier.sheet(["a"], [["=SUM(1)"], ["fine"]]).splitlines()[1] == "'=SUM(1)"


def test_a_change_in_the_file_does_not_go_unnoticed(desk):
    """The point of the whole: someone else calculates it again, and a figure that was altered is found."""
    j, v = begin("plant")
    cases = [sealed.seal(c) for c in desk.cases(j, "numbers", v)]
    result = trials.run(j, [sealed.unseal(c) for c in cases])
    record = {"id": "1", "kind": "proving", "what": "plant", "title": "Key numbers", "metrics": {"cases": json.loads(json.dumps(result["cases"], default=float))}, "sealed": cases}
    honest = repeat.once_more(record)
    assert honest["same"] and honest["compared"] > 5
    record["metrics"]["cases"][0]["checks"][0]["margin"] = 5.0
    caught = repeat.once_more(record)
    assert not caught["same"] and caught["differing"][0]["then"] == 5.0

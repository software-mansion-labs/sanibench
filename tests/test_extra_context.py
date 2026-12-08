from sanibench.extra.extra1 import answers as extra1
from tests.helpers import context_item

RIGHT = "1. Ani Lewandowskiej\n2. 650 zł\n3. 601234567\n4. Rower\n5. 14 marca 2026"
WRONG = "1. Jan Lewandowski\n2. 1 650 zł\n3. 601 234 568\n4. dzwonek\n5. 14 marca 2025"


def _step(restored, status="ok"):
    return {"status": status, "restored": restored}


def _verdicts(item, restored, **step):
    return [one["verdict"] for one in extra1._judge(item, _step(restored, **step))]


def test_an_answer_is_right_in_any_case_form_and_wrong_when_it_names_another_entity_or_value(
    tmp_path,
):
    item = context_item(tmp_path)
    assert _verdicts(item, RIGHT) == ["right"] * 5
    assert _verdicts(item, WRONG) == ["wrong"] * 5


def test_an_answer_that_is_missing_or_still_holds_a_placeholder_is_not_scored(
    tmp_path,
):
    item = context_item(tmp_path)
    assert _verdicts(item, RIGHT, status="refused") == ["failed"] * 5
    assert _verdicts(item, "1. Ania Lewandowska\n4. rower") == [
        "right",
        "failed",
        "failed",
        "right",
        "failed",
    ]
    assert _verdicts(item, "1. [PERSON_1]\n2. 650")[:2] == ["unrestored", "right"]

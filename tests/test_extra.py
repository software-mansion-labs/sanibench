"""How the Extra measurements read an entity: right, split, merged or left out."""

from sanibench.extra.common.placeholders import (
    NOT_MASKED,
    ONE_MENTION,
    UNREAD,
    EntityReading,
    Place,
    shares,
)


def _at(own, masked=True, text="", broken=False):
    return Place(masked, own, text or own or "", broken)


def test_shares_counts_an_entity_wrong_whatever_its_unread_places_hold_and_leaves_out_the_rest():
    mentions = [
        ("p1", _at("[P_1]")),
        ("p2", _at("[P_2]")),
        ("p1", _at("[P_1]")),
        ("p2", _at("[P_3]")),
        ("p3", _at("[P_1]")),
        ("p3", _at("[P_1]")),
        ("p4", _at(None, False, "Jan")),
        ("p4", _at("[P_4]")),
        ("p5", _at("[P_5]")),
        ("p6", _at("[P_6]")),
        ("p6", _at("[P_6]")),
        ("p7", _at("[P_7]")),
        ("p7", _at(None, text="[P_7] [P_8]")),
        ("p8", _at("[P_9]")),
        ("p8", _at(None, text="[P_10] [P_11]", broken=True)),
        ("p9", _at("[P_12]", False, "Jan [P_12]")),
        ("p9", _at("[P_12]", False, "Jan [P_12]")),
        ("p10", _at("[P_12]")),
        ("p10", _at("[P_12]")),
        ("p11", _at("[P_13]")),
        ("p11", _at(None)),
        ("p12", _at("[P_13]")),
        ("p12", _at("[P_13]")),
        ("p13", _at(None)),
        ("p13", _at(None)),
    ]
    fine = {"split": False, "merged": False, "broken": False}
    assert shares(mentions) == {
        "p1": EntityReading(None, **fine | {"merged": True}),
        "p2": EntityReading(None, **fine | {"split": True}),
        "p3": EntityReading(None, **fine | {"merged": True}),
        "p4": EntityReading(NOT_MASKED, **fine),
        "p5": EntityReading(ONE_MENTION, **fine),
        "p6": EntityReading(None, **fine),
        "p7": EntityReading(UNREAD, **fine),
        "p8": EntityReading(None, **fine | {"broken": True}),
        "p9": EntityReading(NOT_MASKED, **fine),
        "p10": EntityReading(None, **fine | {"merged": True}),
        "p11": EntityReading(None, **fine | {"merged": True}),
        "p12": EntityReading(None, **fine | {"merged": True}),
        "p13": EntityReading(UNREAD, **fine),
    }
    assert EntityReading(None, False, False, True).wrong

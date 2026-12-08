"""A section is scored only under the rules it is set up for."""

from dataclasses import replace

from sanibench.dataset.profiles import default_profile, presets
from sanibench.tools.setup import belongs, resolve
from sanibench.tools.tool_maps import classes_on, tool_map


def test_a_task_section_belongs_to_a_profile_that_leaves_its_classes_as_they_were_not_otherwise():
    tool, base = tool_map("gliner"), default_profile()
    off = next(
        name
        for name, one in tool.classes.items()
        if one.covers and name not in classes_on(tool, "task", base)
    )
    other = replace(base, policies={**base.policies, tool.classes[off].covers[0]: "must"})
    for config in ({"tier": "task"}, {"tier": "default", "map": "gliner"}, {}):
        assert belongs(resolve("gliner", config), base)
    assert not belongs(resolve("gliner", {"tier": "task"}), other)
    assert belongs(resolve("gliner-default", {"tier": "default", "map": "gliner"}), other)
    assert belongs(resolve("passthrough", {}), other)
    assert belongs(resolve("presidio", {"tier": "task"}), base.on("poland"))
    uk, rules = presets()["uk-gdpr"], {"map": "gliner", "tier": "task", "rules": "uk-gdpr"}
    assert belongs(resolve("gliner-uk-gdpr", rules), uk)
    assert not belongs(resolve("gliner-uk-gdpr", rules), replace(uk, policies=base.policies))

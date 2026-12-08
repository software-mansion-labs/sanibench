"""Presidio from its vendor's default files in the package, set up by the rule of tool_maps.py."""

import copy
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

from sanibench.tools.base import BaseTool, Sanitized, ToolUnavailable, masked
from sanibench.tools.tool_maps import ToolMap, settings

_VENDOR = ("default", "default_recognizers")


@dataclass(frozen=True)
class PresidioSetup:
    languages: list[str]
    nlp: dict
    recognizers: dict
    phone_regions: list[str]
    phones: list[str]
    entities: list[str]
    threshold: float


def configured(
    tool: ToolMap, tier: str, on: frozenset[str], vendor: dict[str, dict]
) -> PresidioSetup:
    """Presidio's configuration in a tier: the vendor's files, with the map's entities on.
    `phones` are the phone regions in force, `phone_regions` those the tier sets beyond the
    vendor's."""
    given = settings(tool, tier)
    languages = sorted(given["models"])
    ner = copy.deepcopy(vendor["default"]["ner_model_configuration"])
    ner["model_to_presidio_entity_mapping"].update(given["polish_labels"])
    ner["labels_to_ignore"] = [label for label in ner["labels_to_ignore"] if label not in on]
    nlp = {
        "nlp_engine_name": vendor["default"]["nlp_engine_name"],
        "models": [{"lang_code": k, "model_name": v} for k, v in sorted(given["models"].items())],
        "ner_model_configuration": ner,
    }
    finds: dict[str, set[str]] = {}
    for name, one in tool.classes.items():
        for recognizer in one.recognizers:
            finds.setdefault(recognizer, set()).add(name)
    recognizers = copy.deepcopy(vendor["default_recognizers"])
    recognizers["supported_languages"] = languages
    for entry in recognizers["recognizers"]:
        if entry["name"] in finds:
            entry["enabled"] = bool(finds[entry["name"]] & on)
    phones = given["phone_regions"] if "PHONE_NUMBER" in on else []
    return PresidioSetup(
        languages=languages,
        nlp=nlp,
        recognizers=recognizers,
        phone_regions=phones if phones != tool.settings["phone_regions"].value else [],
        phones=phones,
        entities=sorted(on),
        threshold=float(given["threshold"]),
    )


class PresidioTool(BaseTool):
    needs_map = True

    def __init__(self, name, config):
        """Presidio's files are read and its engine imported first, so that a missing install is
        told as one. Presidio is asked only for what a language has a recognizer of: it warns of
        the rest."""
        super().__init__(name, config)
        try:
            vendor = _vendor_files()
            from presidio_analyzer import AnalyzerEngine
            from presidio_analyzer.nlp_engine import NlpEngineProvider
        except ImportError as exc:
            raise ToolUnavailable("install it with: pip install -e '.[presidio]'") from exc
        self._setup = configured(self.map, self.tier, self.classes, vendor)
        nlp = NlpEngineProvider(nlp_configuration=self._setup.nlp).create_engine()
        self._engine = AnalyzerEngine(
            registry=_registry(self._setup, nlp),
            nlp_engine=nlp,
            supported_languages=self._setup.languages,
            default_score_threshold=self._setup.threshold,
        )
        self._entities = {
            lang: sorted(set(self._setup.entities) & set(self._engine.get_supported_entities(lang)))
            for lang in self._setup.languages
        }

    def sanitize(self, text: str, lang: str) -> Sanitized:
        """analyze() asked for no entity looks for every one."""
        if not self._entities[lang]:
            return Sanitized(text, spans=[])
        found = self._engine.analyze(text=text, language=lang, entities=self._entities[lang])
        spans = [[r.start, r.end, r.entity_type, float(r.score)] for r in found]
        return masked(text, spans, self.classes, self.known)

    def info(self) -> dict:
        """What ran; `phone_regions` are those in force."""
        return {
            "presidio": version("presidio-analyzer"),
            "models": {
                model["lang_code"]: f"{model['model_name']} {version(model['model_name'])}"
                for model in self._setup.nlp["models"]
            },
            "entities": self._setup.entities,
            "phone_regions": self._setup.phones,
            "threshold": self._setup.threshold,
        }


def _vendor_files() -> dict[str, dict]:
    """The vendor's default files, read from the installed package."""
    import presidio_analyzer
    import yaml

    conf = Path(presidio_analyzer.__file__).parent / "conf"
    return {file: yaml.safe_load((conf / f"{file}.yaml").read_text("utf-8")) for file in _VENDOR}


def _registry(found: PresidioSetup, nlp):
    """The tier's registry as AnalyzerEngine builds it."""
    from presidio_analyzer.predefined_recognizers import PhoneRecognizer
    from presidio_analyzer.recognizer_registry import RecognizerRegistryProvider

    provider = RecognizerRegistryProvider(registry_configuration=found.recognizers)
    built = provider.create_recognizer_registry()
    built.add_nlp_recognizer(nlp_engine=nlp)
    if found.phone_regions:
        for lang in found.languages:
            built.remove_recognizer("PhoneRecognizer", language=lang)
            built.add_recognizer(
                PhoneRecognizer(
                    supported_language=lang, supported_regions=tuple(found.phone_regions)
                )
            )
    return built

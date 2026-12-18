"""Versioned opt-in generation prompt qualified on text replay."""

import yaml

from maintidoc.ingestion.model import IngestionError, digest

SYSTEM_SHA256 = "ecccadd2faa48da4e04923b672bff14d38a294286623e95f53513fd69928cac6"


def load_candidate_prompt(root):
    try:
        raw = (root / "prompts/answer_v2.yaml").read_bytes()
        asset = yaml.safe_load(raw)

        if (
            asset["id"] != "answer_v2"
            or type(asset["version"]) is not int
            or asset["version"] != 2
            or not isinstance(asset["system"], str)
            or digest(asset["system"].encode("utf-8")) != SYSTEM_SHA256
        ):
            raise ValueError()

        return asset["system"], digest(raw)

    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError):
        raise IngestionError("MODEL_UNAVAILABLE") from None


def validate_prompt_policy(policy, evidence, attachments, has_photo):

    if policy not in ("answer_v1", "answer_v2"):
        raise IngestionError("INVALID_REQUEST")

    if policy == "answer_v2" and (
        has_photo or attachments or any(
            e["kind"] != "text" or not e.get("section_anchor")
            for e in evidence
        )
    ):
        raise IngestionError("INVALID_REQUEST")


REVIEW_SYSTEM_SHA256 = "f95fe87519045787d164aa20d7500d8fb1fb0bc3a5916d267f9bfe1c94171573"


def load_candidate_reviewer(root):
    try:
        raw = (root / "prompts/evidence_check_v2.yaml").read_bytes()
        asset = yaml.safe_load(raw)

        if (
            asset["id"] != "evidence_check_v2"
            or type(asset["version"]) is not int
            or asset["version"] != 2
            or not isinstance(asset["system"], str)
            or digest(asset["system"].encode("utf-8"))
                != REVIEW_SYSTEM_SHA256
        ):
            raise ValueError()

        return asset["system"], digest(raw)

    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError):
        raise IngestionError("MODEL_UNAVAILABLE") from None


def validate_review_policy(policy, evidence, attachments, has_photo):

    if policy not in ("evidence_check_v1", "evidence_check_v2"):
        raise IngestionError("INVALID_REQUEST")

    if policy == "evidence_check_v2":
        validate_prompt_policy(
            "answer_v2", evidence, attachments, has_photo
        )

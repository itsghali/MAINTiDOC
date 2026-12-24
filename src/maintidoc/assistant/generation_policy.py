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


_R2_EVIDENCE_DECISIONS = (
    "\n"
    "Si une citation continue indique explicitement que l'attribut demandé n'est pas spécifié ou prescrit dans le document pour le même objet et le même contexte, ce constat est un fait documentaire. "
    "Réponds decision=answer avec la citation littérale et dis seulement que le document ne spécifie pas cette valeur. "
    "Cela ne signifie pas que la valeur est nulle ou que le mécanisme n'existe pas. "
    "Si les preuves gardent le silence sur l'attribut, ne transforme pas ce silence en constat : clarifie ou abstiens-toi selon les règles habituelles. "
    "En cas de sources incompatibles, conserve la clarification. "
    "Si l'utilisateur demande une cause ou un état exact alors que les sources donnent seulement plusieurs possibilités, clarifie au lieu de choisir. "
    "Si l'utilisateur demande une liste, conserve une assertion distincte par fait nécessaire. "
    "Pour chaque fait, préfère une seule assertion appuyée par un extrait exact qui contient toute la preuve, y compris négation, condition ou unité. "
    "Ne répète pas le même constat avec une autre citation, et ne cite pas un fragment qui coupe le qualificatif essentiel. "
    "Les règles de citation et de sécurité restent applicables."
)


def r2_evidence_decision_prompt(system, *, enabled, evidence, attachments, has_photo,
                                generic_documentary, prompt_policy, review_policy):
    """Opt-in text only. Never relax citation or review validation."""
    if (enabled and prompt_policy == 'answer_v1' and review_policy == 'evidence_check_v1'
            and evidence and not attachments and not has_photo and not generic_documentary
            and all(item.get('kind') == 'text' for item in evidence)):
        return system + _R2_EVIDENCE_DECISIONS
    return system

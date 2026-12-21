"""Versioned contextual indexing; legacy index code stays unchanged."""

import logging
import uuid
from dataclasses import dataclass
from pathlib import Path

from maintidoc.ingestion.model import IngestionError, canonical, digest
from maintidoc.indexing.model import IndexConfig, modality, vector_hash
from maintidoc.indexing.service import IndexService
from maintidoc.indexing.encoder import encode
from maintidoc.indexing.vectors import COLLECTIONS, point_id
from maintidoc.chunk_representation import embedding_text, CANDIDATE_POLICY, STRUCTURE_POLICY
from maintidoc.ingestion.structure import SCHEMA as STRUCTURE_EXTRACTION

log = logging.getLogger("maintidoc.indexing")

CONTEXT_SCHEMA = "s2-context-v1"
STRUCTURE_SCHEMA = "r5-index-v1"
POLICIES = {CONTEXT_SCHEMA: CANDIDATE_POLICY, STRUCTURE_SCHEMA: STRUCTURE_POLICY}


@dataclass(frozen=True)
class ContextIndexConfig(IndexConfig):
    schema_revision: str = CONTEXT_SCHEMA
    representation_policy: str = CANDIDATE_POLICY

    def manifest(self):
        if (
            POLICIES.get(self.schema_revision) != self.representation_policy
            or self.max_text_tokens != 1024
        ):
            raise IngestionError("INVALID_CONFIG")

        manifest = super().manifest()

        root = Path(__file__).resolve().parent

        dependencies = {
            "legacy_indexing": manifest["implementation_sha256"]
        }

        for relative in (
            "context_index.py",
            "chunk_representation.py",
            "ingestion/text_normalization.py"
        ):
            dependencies[relative] = digest(
                (root / relative).read_bytes()
            )

        manifest["implementation_sha256"] = digest(
            canonical(dependencies).encode("utf-8")
        )

        return manifest


def config_from_record(config):
    values = dict(config)

    if isinstance(values.get("runtime_versions"), dict):
        values["runtime_versions"] = tuple(
            values["runtime_versions"].items()
        )

    if "representation_policy" not in values:
        if values.get("schema_revision") in POLICIES:
            raise IngestionError("INVALID_CONFIG")

        return IndexConfig(**values)

    if (
        POLICIES.get(values.get("schema_revision")) != values["representation_policy"]
    ):
        raise IngestionError("INVALID_CONFIG")

    return ContextIndexConfig(**values)


def service_from_config(ingestion, vectors, config):
    if isinstance(config, ContextIndexConfig):
        return ContextIndexService(
            ingestion, vectors, config
        )

    if type(config) is IndexConfig:
        return IndexService(
            ingestion, vectors, config
        )

    raise IngestionError("INVALID_CONFIG")


class ContextIndexService(IndexService):

    def __init__(self, ingestion, vectors=None, config=None):
        config = config or ContextIndexConfig()

        if not isinstance(config, ContextIndexConfig):
            raise IngestionError("INVALID_CONFIG")

        super().__init__(ingestion, vectors, config)

    # Versioned build copied from the legacy implementation.
    # Only the text representation passed to encode differs.

    def _build(self,subject,extraction_generation):
        index_id=None
        try:
            row,report=self._source(subject,extraction_generation,write=True)
            if self.config.representation_policy == STRUCTURE_POLICY and (
                report["manifest"]["schema_revision"] != STRUCTURE_EXTRACTION
            ):
                raise IngestionError("INVALID_CONFIG")
            models=self.config.manifest()
            index_id=str(uuid.uuid5(uuid.NAMESPACE_URL,canonical([extraction_generation,models])))
            grouped={kind:[e for e in report['elements'] if modality(e)==kind] for kind in COLLECTIONS}
            manifest=dict(index_id=index_id,extraction_generation=extraction_generation,
                          document_id=row['document_id'],version=row['version'],source_sha256=row['source_sha256'],
                          authorized_groups=row['authorized_groups'],models=models,
                          counts={k:len(v) for k,v in grouped.items()},vectors={})
            previous=self.database.reserve(index_id,extraction_generation,row['document_id'],row['version'],manifest)
            if previous['status']=='ACTIVE':
                manifest=previous['manifest']
                self._verify(subject,index_id,manifest,report,verify_objects=True)
                self._active(subject,index_id)
                return manifest
            # Verify exact original and every distinct visual asset BEFORE GPU encoding.
            self.ingestion.source(subject,extraction_generation)
            images=[self.ingestion.objects.get(e['object_key'],e['asset_sha256']) for e in grouped['visual']]
            with self.ingestion.database.lock('gpu'):
                result=encode(models['config'],self.ingestion,[embedding_text(e, self.config.representation_policy) for e in grouped['text']],images)
            for kind in COLLECTIONS:
                manifest['vectors'][kind]={point_id(kind,index_id,e['element_id']):vector_hash(v,COLLECTIONS[kind][1])
                                          for e,v in zip(grouped[kind],result[kind])}
                if len(result[kind])!=len(grouped[kind]):raise IngestionError('CONSISTENCY_FAILED')
                self.vectors.write(kind,index_id,grouped[kind],result[kind])
            manifest['execution']=result['execution']
            self._verify(subject,index_id,manifest,report,verify_objects=True)
            # No serving pointer changes until both stores and source authority verified.
            current,_=self._source(subject,extraction_generation,write=True)
            if set(current['authorized_groups'])!=set(manifest['authorized_groups']):raise IngestionError('ACCESS_DENIED')
            self.database.activate(index_id,manifest,current['authorized_groups'])
            self._active(subject,index_id)
            log.info('index_activated index=%s text=%s visual=%s',index_id,manifest['counts']['text'],manifest['counts']['visual'])
            return manifest
        except Exception as e:
            if index_id:
                try:self.database.fail(index_id)
                except Exception:pass
            code=e.code if isinstance(e,IngestionError) else 'STORAGE_UNAVAILABLE'
            log.warning('index_failed index=%s code=%s',index_id,code)
            raise IngestionError(code) from None

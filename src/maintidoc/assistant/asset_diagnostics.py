"""Opt-in timings for the local CPU asset probe."""

from importlib import import_module
import sys
from time import perf_counter

from maintidoc.assistant import worker


CONFIG_FUNCTIONS = {'from_pretrained', 'get_config_dict', '_get_config_dict', 'cached_file', 'cached_files'}
WEIGHT_FUNCTIONS = {'load_state_dict', '_load_pretrained_model', 'load_file', '_load_state_dict_into_model',
                    'convert_and_load_state_dict_in_model', 'load_and_offload_state_dict',
                    '_load_state_dict_from_keys', 'load_shard_file'}
TOKENIZER_FUNCTIONS = {'_from_pretrained', 'convert_slow_tokenizer'}
LOADER_FUNCTIONS = CONFIG_FUNCTIONS | WEIGHT_FUNCTIONS | TOKENIZER_FUNCTIONS


def loader_step(frame):
    name = frame.f_code.co_name
    module = frame.f_globals.get('__name__', '')
    if module == 'transformers.configuration_utils' and name in CONFIG_FUNCTIONS:
        return 'model_configuration'
    if (module.startswith(('transformers.', 'sentence_transformers.', 'safetensors.', 'torch.'))
            and name in WEIGHT_FUNCTIONS):
        return 'weight_deserialization'
    if module.startswith('transformers.') and name in TOKENIZER_FUNCTIONS:
        return 'tokenizer_initialization'
    if module.startswith(('transformers.utils.hub', 'huggingface_hub.')) and name in CONFIG_FUNCTIONS:
        return 'local_asset_resolution'
    if module == 'transformers.modeling_utils' and name == 'from_pretrained':
        return 'model_initialization'
    return None


def probe(payload, guarded):
    elapsed = {}
    measurements = {}
    load_asset = worker.load_asset
    active_frames = {}

    def profile(frame, event, arg):
        if event == 'call':
            if stage := loader_step(frame):
                # Count an inclusive interval once per stage, even if calls nest.
                if stage not in active_frames:
                    active_frames[stage] = (frame, perf_counter())
        elif event == 'return' and active_frames:
            for stage, (active, started) in tuple(active_frames.items()):
                if frame is active:
                    field = stage + '_seconds'
                    elapsed[field] = elapsed.get(field, 0.0) + perf_counter() - started
                    del active_frames[stage]

    def measured_load(kind, paths):
        started = perf_counter()
        try:
            with worker.operation('library_import', 'MODEL_UNAVAILABLE'):
                package = import_module('sentence_transformers')
                model_class = 'CrossEncoder' if kind == 'reranker' else 'SentenceTransformer'
                getattr(package, model_class)
        finally:
            elapsed['sentence_transformers_import_seconds'] = perf_counter() - started

        previous = sys.getprofile()
        started = perf_counter()
        try:
            sys.setprofile(profile)
            return load_asset(kind, paths)
        finally:
            sys.setprofile(previous)
            elapsed['model_constructor_seconds'] = perf_counter() - started

    worker.load_asset = measured_load
    try:
        result = guarded(payload, load_only=payload.get('load_only') is True,
                         measurements=measurements)
    finally:
        worker.load_asset = load_asset
    execution = result.setdefault('execution', {})
    execution.update(elapsed)
    if 'error' in result and 'model_loading_seconds' in measurements:
        execution['model_loading_seconds'] = measurements['model_loading_seconds']
    # Asserted by the production inference code. No vectors or scores enter the report.
    if 'text' in result:
        execution['verified_vector_dimensions'] = len(result.pop('text'))
    if 'scores' in result:
        execution['verified_score_count'] = len(result.pop('scores'))
    return result

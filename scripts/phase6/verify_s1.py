"""Verify the Phase 6 pilot and screen candidate manuals locally, without models."""

from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, islice
import json
from pathlib import Path
import re
import unicodedata

import pymupdf

from maintidoc.retrieval_evaluation import ranking_metrics


ROOT = Path(__file__).resolve().parents[2]
PILOT = Path(__file__).with_name('S1_PILOT.json')
MAINTENANCE = ROOT / 'data/benchmarks/maintenance'
FIXTURES = ROOT / 'data/benchmarks/embeddings/multidoc_confirmation/raw'
PILOT_PATHS = {
    'searchline_fr': MAINTENANCE / '11065_Searchline Excel_Tech Handbook_MAN0530_Issue12_1012_FR.pdf',
    'honeywell_rev_a': MAINTENANCE / 'hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf',
    'san_manual': FIXTURES / 'Manuel_Maintenance_SAN_Projet_Integrateur.pdf',
    'pump_manual': FIXTURES / 'pompe_a_manuel.pdf',
    'pump_table': FIXTURES / 'pompe_a_tableau.pdf',
    'pump_scan': FIXTURES / 'pompe_a_scan.pdf',
    'compressor_manual': FIXTURES / 'compresseur_b_manuel.pdf',
    'compressor_diagram': FIXTURES / 'compresseur_b_schema.pdf',
}
SERIES_3000 = MAINTENANCE / '12642_Series 3000 MKII_MAN0878_V8_1115_EMEA.pdf'
SERIES_3000_HASH = 'c370dbd7c16a6471a3c5f9f561645d6882f19e467ddf25a32f86fc95b2cfac30'
PARTITIONS = {'train', 'validation', 'test'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_pilot(pilot):
    require(pilot['usage'] == 'DEVELOPMENT_ONLY', 'Pilot must be reserved for development')
    require(pilot['sources'].keys() == PILOT_PATHS.keys(), 'Pilot paths do not match the manifest')
    for name, source in pilot['sources'].items():
        path = PILOT_PATHS[name]
        require(file_hash(path) == source['sha256'], f'{name}: unexpected SHA-256')
        with pymupdf.open(path) as document:
            require(len(document) == source['pages'], f'{name}: unexpected page count')

    require(len({source['sha256'] for source in pilot['sources'].values()}) == len(PILOT_PATHS),
            'Repeated PDF in the pilot inventory')
    passages = 0
    for triplet in pilot['triplets']:
        for role in ('positive', 'hard_negative'):
            ref = triplet[role]
            with pymupdf.open(PILOT_PATHS[ref['source']]) as document:
                require(1 <= ref['page'] <= len(document), f"{triplet['id']}: invalid page")
                page_text = ' '.join(document[ref['page'] - 1].get_text().split())
            start = page_text.find(ref['start_marker'])
            require(start >= 0 and page_text.find(ref['end_marker'], start) >= 0,
                    f"{triplet['id']}: missing {role} passage")
            passages += 1
    return {'verified_pdfs': len(PILOT_PATHS), 'triplets': len(pilot['triplets']),
            'located_passages': passages, 'annotation_review_status': pilot['review_status']}


def valid_partitions(assignments, groups, triplets=()):
    if set(assignments.values()) != PARTITIONS:
        return False
    by_group = {}
    for source, partition in assignments.items():
        group = groups[source]
        if by_group.setdefault(group, partition) != partition:
            return False
    for positive, negative, partition in triplets:
        if assignments.get(positive) != partition or assignments.get(negative) != partition:
            return False
    return True


def verify_partitions(pilot):
    groups = {name: source['group'] for name, source in pilot['sources'].items()}
    groups['series_3000'] = 'series_3000'
    example = {'searchline_fr': 'train', 'honeywell_rev_a': 'validation', 'series_3000': 'test'}
    checks = {
        'three_groups_structural_example': valid_partitions(example, groups),
        'two_partitions_rejected': not valid_partitions(dict(example, series_3000='train'), groups),
        'pump_scan_leakage_rejected': not valid_partitions(
            dict(example, pump_manual='train', pump_scan='test'), groups),
        'compressor_diagram_leakage_rejected': not valid_partitions(
            dict(example, compressor_manual='train', compressor_diagram='test'), groups),
        'same_partition_triplet_accepted': valid_partitions(
            example, groups, [('searchline_fr', 'searchline_fr', 'train')]),
        'cross_split_triplet_rejected': not valid_partitions(
            example, groups, [('searchline_fr', 'series_3000', 'train')]),
    }
    require(all(checks.values()), 'Partition control failed')
    return checks


def inspect_text(path):
    with pymupdf.open(path) as document:
        pages = len(document)
        page_entries = [page.get_text('blocks', sort=True) for page in document]
    block_pages = {}
    for page, entries in enumerate(page_entries, 1):
        for entry in entries:
            if entry[6] != 0:
                continue
            normalized = unicodedata.normalize('NFKC', entry[4]).casefold()
            words = tuple(re.findall(r'[^\W_]+', normalized))
            if len(words) >= 16:
                block_pages.setdefault(words, set()).add(page)
    return pages, block_pages


def token_windows(words, width):
    return {words[index:index + width] for index in range(len(words) - width + 1)}


def find_near_duplicates(left_blocks, right_blocks):
    """Locate blocks with at least 80% Jaccard similarity on five-token windows."""
    right_entries = [(token_windows(words, 5), pages) for words, pages in right_blocks.items()]
    window_index = defaultdict(list)
    for index, (windows, _) in enumerate(right_entries):
        for window in windows:
            window_index[window].append(index)

    matches = []
    for words, pages in left_blocks.items():
        windows = token_windows(words, 5)
        hits = Counter(index for window in windows for index in window_index[window])
        for index, intersection in hits.items():
            right_windows, right_pages = right_entries[index]
            union = len(windows) + len(right_windows) - intersection
            if 5 * intersection >= 4 * union:
                matches.append((tuple(sorted(pages)), tuple(sorted(right_pages))))
    return sorted(matches)


def verify_similarity_screen():
    words = tuple(f'word{i}' for i in range(24))
    left = {words: {1}}
    similar = {words[:-1] + ('replacement',): {2}}
    distinct = {words[:12] + ('replacement',) * 12: {2}}
    checks = {
        'near_duplicate_detected': find_near_duplicates(left, similar) == [((1,), (2,))],
        'distinct_blocks_ignored': not find_near_duplicates(left, distinct),
    }
    require(all(checks.values()), 'Similarity screening control failed')
    return checks


def screen_manuals():
    require(file_hash(SERIES_3000) == SERIES_3000_HASH, 'Series 3000: unexpected SHA-256')
    paths = {name: PILOT_PATHS[name] for name in ('searchline_fr', 'honeywell_rev_a')}
    paths['series_3000'] = SERIES_3000
    manuals, span_pages, manual_blocks = {}, {}, {}
    for name, path in paths.items():
        pages, blocks = inspect_text(path)
        manuals[name] = {'sha256': file_hash(path), 'pages': pages,
                         'unique_text_blocks_at_least_16_tokens': len(blocks)}
        spans = defaultdict(set)
        for words, block_pages in blocks.items():
            for window in token_windows(words, 16):
                spans[window].update(block_pages)
        span_pages[name] = spans
        manual_blocks[name] = blocks

    overlaps = []
    for left, right in combinations(paths, 2):
        shared = span_pages[left].keys() & span_pages[right].keys()
        near = find_near_duplicates(manual_blocks[left], manual_blocks[right])
        overlaps.append({
            'manuals': [left, right],
            'shared_16_token_windows': len(shared),
            'literal_overlap_pages': {
                name: sorted({page for span in shared for page in span_pages[name][span]})
                for name in (left, right)
            },
            'near_duplicate_block_pairs': len(near),
            'near_duplicate_pages': [{left: left_pages, right: right_pages}
                                     for left_pages, right_pages in near],
        })
    return {'manuals': manuals, 'pairwise_overlaps': overlaps}


def verify_mrr_cutoff():
    results = {}
    for rank, expected in ((10, 0.1), (11, 0.0)):
        ranking = ['duplicate', 'duplicate'] + [f'other-{i}' for i in range(rank - 2)] + ['relevant']
        top_ten = list(islice(dict.fromkeys(ranking), 10))
        actual = ranking_metrics(top_ten, {'relevant': 2})['mrr']
        require(actual == expected, f'Unexpected MRR@10 at deduplicated rank {rank}')
        results[f'relevant_at_rank_{rank}'] = actual
    return results


def main():
    pilot = json.loads(PILOT.read_text(encoding='utf-8'))
    evidence = {
        'pilot_manifest_sha256': file_hash(PILOT),
        'pilot': verify_pilot(pilot),
        'partition_checks': verify_partitions(pilot),
        'mrr_at_10': verify_mrr_cutoff(),
        'similarity_checks': verify_similarity_screen(),
        'candidate_text_screening': screen_manuals(),
    }
    print(json.dumps(evidence, indent=2))


if __name__ == '__main__':
    main()

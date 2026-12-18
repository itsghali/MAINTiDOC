"""Read-only preparation for the pending Series 3000 owner decision."""

import json
from hashlib import sha256


SERIES_SHA256 = 'c370dbd7c16a6471a3c5f9f561645d6882f19e467ddf25a32f86fc95b2cfac30'
APPROVAL_FILENAME = 'series-3000-source-approval.json'


def review_series(root, evidence):
    from manual_import import MAINTENANCE, inspect_pdf, read_registered_source
    from manual_processing import FAMILY, GROUP, PROJECT, SUBJECT, documents, state
    from s3_data import frozen_inputs, source_path

    manifest, _ = frozen_inputs()
    source = source_path(manifest, 'test')
    metadata = inspect_pdf(source.read_bytes(), source.name)
    if metadata['sha256'] != SERIES_SHA256 or metadata['pages'] != 43:
        raise ValueError('Series source identity mismatch')

    catalogue = documents(root)
    matches = [entry for entry in catalogue if entry['sha256'] == SERIES_SHA256]
    job = state({'sha256': SERIES_SHA256}, root) or {}
    approved_groups = [GROUP]
    approval_path = evidence / APPROVAL_FILENAME
    review = {
        'source': dict(metadata, path=source.relative_to(root).as_posix(),
                       label='Series 3000 MkII Gas Detector Technical Manual',
                       edition='MAN0878 Issue 8, 08/2015', language='en'),
        'local_catalogue_entries': len(matches),
        'local_job_status': job.get('status'),
        'proposed_policy': dict(scope='local_project_demo_only', groups=approved_groups,
                                namespace=PROJECT, writer=SUBJECT, equipment_type=FAMILY),
        'approval_record': str(approval_path.relative_to(root)),
        'state': 'SOURCE_AUTHORIZATION_PENDING',
    }
    if len(matches) > 1:
        review['state'] = 'DUPLICATE_SOURCE_REGISTRATION'
        return review

    if not approval_path.is_file():
        return review
    approval_raw = approval_path.read_bytes()
    try:
        approval = json.loads(approval_raw)
    except (UnicodeError, json.JSONDecodeError):
        review['state'] = 'SOURCE_AUTHORIZATION_INVALID'
        return review
    if (not isinstance(approval, dict) or approval.get('owner_approved') is not True
            or approval.get('sprint') != 'P6-S4' or approval.get('source_sha256') != SERIES_SHA256
            or approval.get('scope') != 'local_project_demo_only' or approval.get('authorized_groups') != approved_groups
            or not isinstance(approval.get('owner_instruction'), str) or not approval['owner_instruction'].strip()):
        review['state'] = 'SOURCE_AUTHORIZATION_INVALID'
        return review
    review['approval_sha256'] = sha256(approval_raw).hexdigest()

    if not matches or job.get('status') != 'INDEXED':
        review['state'] = 'SOURCE_REGISTRATION_OR_INDEX_PENDING'
        return review
    entry = matches[0]
    if (entry.get('authorized_groups') != approved_groups or job.get('authorized_groups') != approved_groups
            or job.get('namespace') != PROJECT or job.get('subject') != SUBJECT
            or entry.get('equipment_type') != FAMILY or job.get('equipment_type') != FAMILY
            or entry.get('pages') != metadata['pages']
            or not job.get('index_id') or not job.get('generation_id')):
        review['state'] = 'SOURCE_POLICY_OR_INDEX_MISMATCH'
        return review

    read_registered_source(entry, root)
    review.update(state='LOCAL_SOURCE_READY_LIVE_ACL_PENDING', index_id=job['index_id'],
                  generation_id=job['generation_id'])
    return review

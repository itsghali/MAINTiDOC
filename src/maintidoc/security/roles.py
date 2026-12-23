"""Owner-approved role matrix (P7-S4, CHG-0521): one capability per authenticated route, denied by default.

The roles come from ``Identity`` only: Keycloak realm roles intersected with the
server authority file. Groups, equipment permissions and draft ownership are
further, separate checks. The browser never supplies a role.
"""
from .identity import SecurityError

TECHNICIAN, MANAGER = 'technicien', 'responsable_maintenance'
BOTH = frozenset({TECHNICIAN, MANAGER})

MATRIX = {
    'profile': BOTH,            # Own identity, session and service state.
    'documents': BOTH,          # Documents of the caller's groups.
    'questions': BOTH,          # Own questions, conversations, jobs and photos.
    'maintenance_read': BOTH,   # History and open tickets, subject to the MCP permissions.
    'ticket_draft': BOTH,       # Own drafts only.
    'ticket_approve': BOTH,     # Approval of one's own draft only.
    'privacy_admin': frozenset({MANAGER}),  # And the subject must be in the named administrator list.
}

ROUTES = {
    ('GET', '/api/v1/me'): 'profile',
    ('GET', '/api/v1/health'): 'profile',
    ('GET', '/api/v1/runtime/status'): 'profile',
    ('GET', '/auth/session'): 'profile',
    ('GET', '/api/v1/documents'): 'documents',
    ('GET', '/api/v1/documents/{sha}/pdf'): 'documents',
    ('GET', '/api/v1/documents/{sha}/pages/{page}'): 'documents',
    ('POST', '/api/v1/questions'): 'questions',
    ('GET', '/api/v1/sessions'): 'questions',
    ('GET', '/api/v1/sessions/{sid}'): 'questions',
    ('POST', '/api/v1/jobs'): 'questions',
    ('GET', '/api/v1/jobs'): 'questions',
    ('GET', '/api/v1/jobs/{jid}'): 'questions',
    ('POST', '/api/v1/jobs/{jid}/cancel'): 'questions',
    ('POST', '/api/v1/photos'): 'questions',
    ('POST', '/api/v1/conversations'): 'questions',
    ('GET', '/api/v1/conversations'): 'questions',
    ('GET', '/api/v1/conversations/{conversation_id}'): 'questions',
    ('GET', '/api/v1/conversations/{conversation_id}/turns/{turn_id}'): 'questions',
    ('POST', '/api/v1/conversations/{conversation_id}/turns'): 'questions',
    ('POST', '/api/v1/conversations/{conversation_id}/turns/{turn_id}/cancel'): 'questions',
    ('GET', '/api/v1/equipment/{equipment_id}/history'): 'maintenance_read',
    ('GET', '/api/v1/equipment/{equipment_id}/tickets'): 'maintenance_read',
    ('GET', '/api/v1/tickets'): 'maintenance_read',
    ('GET', '/api/v1/ticket-equipment'): 'ticket_draft',
    ('POST', '/api/v1/ticket-drafts'): 'ticket_draft',
    ('GET', '/api/v1/ticket-drafts/{draft_id}'): 'ticket_draft',
    ('PUT', '/api/v1/ticket-drafts/{draft_id}'): 'ticket_draft',
    ('DELETE', '/api/v1/ticket-drafts/{draft_id}'): 'ticket_draft',
    ('POST', '/api/v1/ticket-drafts/{draft_id}/approve'): 'ticket_approve',
    ('POST', '/api/v1/admin/privacy/purge'): 'privacy_admin',
    ('GET', '/api/v1/admin/privacy/export/{subject_id}'): 'privacy_admin',
    ('POST', '/api/v1/admin/privacy/erase/{subject_id}'): 'privacy_admin',
}

# These start model work; every other authenticated route is navigation.
INFERENCE = frozenset({
    ('POST', '/api/v1/questions'),
    ('POST', '/api/v1/jobs'),
    ('POST', '/api/v1/conversations/{conversation_id}/turns'),
})


def route_key(request):
    return request.method, getattr(request.scope.get('route'), 'path', '')


def require(roles, capability):
    """Refuse an unknown capability as well as a missing role."""
    if not roles & MATRIX.get(capability, frozenset()):
        raise SecurityError('ACCESS_DENIED', 403)

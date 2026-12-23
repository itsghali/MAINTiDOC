export const FR_FR = {
  // Brand & disclaimer
  'app.brand': 'MAINTiDOC',
  'app.subtitle': 'Assistance documentaire maintenance',
  'app.disclaimer':
    'Outil d’aide documentaire — ne se substitue pas aux consignes de sécurité ni aux habilitations',
  'app.skip_to_main': 'Aller au contenu principal',
  'app.checking_session': 'Vérification de la session…',
  'app.logout': 'Se déconnecter',
  'app.logout_done': 'Déconnexion effectuée.',
  'app.menu_open': 'Ouvrir le menu de navigation',
  'app.menu_close': 'Fermer le menu de navigation',

  // Platform labels
  'platform.web': 'Web',
  'platform.desktop_tauri': 'Desktop Windows (Tauri 2)',

  // Navigation
  'nav.primary_label': 'Navigation principale',
  'nav.mobile_label': 'Navigation mobile',
  'nav.assistant': 'Assistant',
  'nav.documents': 'Documents',
  'nav.equipment': 'Équipement',
  'nav.history': 'Historique',
  'nav.tickets': 'Tickets',
  'nav.settings': 'Paramètres',

  // Login
  'login.eyebrow': 'ESPACE DOCUMENTAIRE',
  'login.heading': 'Vos manuels. Des réponses sourcées.',
  'login.description':
    'Consultez les documents autorisés pour votre compte, vérifiez les citations page par page et suivez vos demandes de maintenance.',
  'login.submit': 'Se connecter',
  'login.reconnecting': 'Connexion interrompue. Tentative de reconnexion en cours…',

  // Health badges
  'health.starting': 'Démarrage…',
  'health.warming': 'Chargement des modèles… (les questions attendent la fin)',
  'health.ready': 'Modèles prêts',
  'health.degraded.memory': 'Mode dégradé (mémoire insuffisante pour la configuration normale)',
  'health.degraded.model': 'Mode dégradé (modèles ou runtime ML indisponibles)',
  'health.degraded.storage': 'Mode dégradé (stockage ou index indisponible)',
  'health.degraded.config': 'Mode dégradé (configuration runtime invalide)',
  'health.degraded.residency': 'Mode dégradé (modèles déchargés — rechargement à la demande)',
  'health.degraded.resource': 'Mode dégradé (limite de ressources atteinte)',
  'health.degraded.prewarm': 'Mode dégradé (échec du préchargement des modèles)',
  'health.degraded.reason': 'Mode dégradé ({reason})',
  'health.degraded.default': 'Mode dégradé',
  'health.unavailable.memory': 'Service temporairement indisponible (mémoire insuffisante)',
  'health.unavailable.closed': 'Service arrêté',
  'health.unavailable.reason': 'Service temporairement indisponible ({reason})',
  'health.unavailable.default': 'Service temporairement indisponible',

  // Turn states & progress stages
  'turn.state.queued': 'En file',
  'turn.state.running': 'En cours',
  'turn.state.cancelling': 'Annulation…',
  'turn.state.complete': 'Terminé',
  'turn.state.failed': 'Interrompu',
  'turn.state.cancelled': 'Annulé',
  'progress.stage.queued': 'En file d’attente…',
  'progress.stage.running': 'Traitement en cours dans les manuels autorisés…',
  'progress.stage.retrieving': 'Recherche dans les manuels autorisés…',
  'progress.stage.reranking': 'Classement des passages pertinents…',
  'progress.stage.analyzing_image': 'Analyse visuelle de la photographie…',
  'progress.stage.generating': 'Rédaction de la réponse sourcée…',
  'progress.stage.verifying': 'Vérification des citations et références…',
  'progress.stage.cancelling': 'Annulation en cours…',
  'progress.stage.complete': 'Réponse vérifiée disponible.',
  'progress.stage.failed': 'Traitement interrompu.',
  'progress.stage.cancelled': 'Demande annulée.',

  // Assistant workspace
  'assistant.conversations_heading': 'Conversations',
  'assistant.new_conversation': 'Nouvelle conversation',
  'assistant.creating_conversation': 'Création…',
  'assistant.no_conversations': 'Aucune conversation active.',
  'assistant.conversation_default_title': 'Conversation {shortId}',
  'assistant.turn_count_one': '{count} tour',
  'assistant.turn_count_many': '{count} tours',
  'assistant.conversation_meta': 'ID {shortId} · révision {revision}',
  'assistant.refresh': 'Actualiser',
  'assistant.empty_prompt':
    'Posez une question documentaire ou joignez une photographie pour démarrer la conversation.',
  'assistant.turn_heading': 'Tour #{sequence}',
  'assistant.photo_attached': 'Photographie jointe ({count})',
  'assistant.cancel_turn': 'Annuler le tour',
  'assistant.cancelling_turn': 'Annulation demandée…',
  'assistant.load_answer': 'Afficher la réponse',
  'assistant.ranking_insufficient':
    'Classement des passages indisponible (mémoire) : aucune conclusion documentaire n’a été tirée. Réessayez la question.',
  'assistant.ranking_degraded':
    'Classement des passages indisponible (mémoire) : réponse issue de la recherche hybride non reclassée.',
  'assistant.documented_absence':
    'Absence documentée : le manuel indique explicitement que cette valeur n’est pas spécifiée.',
  'assistant.partial_answer':
    'Les sources permettent de répondre à une partie de la question.',
  'assistant.section_established': 'Établi par les sources',
  'assistant.section_observations': 'Observations visuelles (photographie)',
  'assistant.section_hypotheses': 'Hypothèses non confirmées — à vérifier sur site',
  'assistant.section_clarification': 'Clarification documentaire requise',
  'assistant.section_abstention': 'Preuves insuffisantes — abstention documentaire',
  'assistant.abstention_hint':
    'Les manuels autorisés disponibles ne contiennent pas de preuve vérifiée suffisante pour répondre à cette demande.',
  'assistant.clarification_reply_hint':
    'Précisez l’équipement ou fournissez une photographie nette dans la zone de saisie ci-dessous.',
  'assistant.question_label': 'Votre question',
  'assistant.question_placeholder':
    'Quelle est la plage d’alimentation électrique du Searchline Excel ?',
  'assistant.photo_label': 'Photographie (facultatif)',
  'assistant.photo_remove': 'Retirer la photographie',
  'assistant.photo_selected': 'Fichier sélectionné : {name}',
  'assistant.submit': 'Envoyer',
  'assistant.submitting': 'Envoi…',
  'assistant.status.submitting': 'Enregistrement de votre demande…',
  'assistant.status.processing': 'Demande en cours de traitement.',
  'assistant.status.verified': 'Réponse vérifiée disponible.',
  'assistant.status.cancelled': 'Demande annulée ({code}).',
  'assistant.status.recheck_timeout':
    'Vérification expirée ({code}). Cliquez sur Actualiser pour réessayer.',
  'assistant.status.unavailable': 'Réponse indisponible ({code}).',
  'assistant.status.rechecking': 'Vérification de la réponse…',
  'assistant.status.long_wait':
    'Traitement long en cours. Vous pouvez actualiser ou annuler le tour.',
  'assistant.status.cancel_requested':
    'Annulation demandée. L’étape en cours peut se terminer.',
  'assistant.answers_region_label': 'Fil des échanges et réponses vérifiées',
  'assistant.sidebar_label': 'Conversations, documents et contexte équipement',

  // Citations & evidence
  'citations.cited_heading': 'Preuves citées',
  'citations.others_summary': 'Autres passages consultés ({count})',
  'citations.badge_label': '{evidenceId} · page {page}',
  'citations.badge_visual_suffix': ' · preuve visuelle',
  'citations.panel_title': 'Inspection de la citation',
  'citations.panel_header': '{documentId} · {evidenceId} · page {page}',
  'citations.close_preview': 'Fermer l’aperçu',
  'citations.excerpt_heading': 'Extrait sourcé',
  'citations.no_excerpt': 'Aperçu visuel de la page source ci-dessous.',
  'citations.thumbnail_alt': 'Page {page} de {documentId}',
  'citations.open_in_manual': 'Ouvrir dans le manuel',
  'citations.kind_text': 'Passage textuel',
  'citations.kind_visual': 'Figure / preuve visuelle',

  // Documents catalog & viewer
  'documents.sidebar_heading': 'Vos documents',
  'documents.catalog_heading': 'Catalogue documentaire autorisé',
  'documents.catalog_subtitle':
    'Manuels techniques accessibles sous vos droits courants. L’accès est vérifié côté serveur à chaque ouverture.',
  'documents.search_label': 'Filtrer les manuels',
  'documents.search_placeholder': 'Nom du manuel ou identifiant…',
  'documents.empty': 'Aucun document autorisé.',
  'documents.empty_filter': 'Aucun manuel ne correspond à ce filtre.',
  'documents.open_viewer': 'Consulter',
  'documents.open_pdf': 'Ouvrir le PDF',
  'documents.viewer_heading': 'Visualiseur de manuel',
  'documents.viewer_back': 'Retour',
  'documents.viewer_page_label': 'Page {page}',
  'documents.viewer_page_of': 'Page {page} / {total}',
  'documents.viewer_prev_page': 'Page précédente',
  'documents.viewer_next_page': 'Page suivante',
  'documents.viewer_zoom_out': 'Dézoomer',
  'documents.viewer_zoom_in': 'Zoomer',
  'documents.viewer_zoom_reset': 'Réinitialiser le zoom',
  'documents.viewer_element_badge': 'Élément ciblé : {element}',
  'documents.viewer_bbox_note': 'Zone mise en surbrillance sur la page',
  'documents.viewer_page_error':
    'Impossible d’afficher cette page (accès refusé ou page hors plage).',
  'documents.viewer_missing_doc': 'Document introuvable ou non autorisé sous vos droits courants.',

  // Equipment & History
  'equipment.panel_heading': 'Équipement et maintenance',
  'equipment.page_heading': 'Contexte équipement',
  'equipment.id_label': 'Identifiant d’équipement',
  'equipment.id_placeholder': 'Identifiant autorisé',
  'equipment.confirm_btn': 'Confirmer et consulter',
  'equipment.loading': 'Lecture de l’historique et des tickets ouverts…',
  'equipment.confirmed_label': 'Équipement confirmé :',
  'equipment.duplicate_one':
    'Un ticket est déjà ouvert sur cet équipement. Vérifiez qu’il ne s’agit pas du même problème avant d’en créer un autre.',
  'equipment.duplicate_many':
    '{count} tickets sont déjà ouverts sur cet équipement. Vérifiez qu’il ne s’agit pas du même problème avant d’en créer un autre.',
  'equipment.open_tickets_heading': 'Tickets ouverts',
  'equipment.no_open_tickets': 'Aucun ticket ouvert.',
  'equipment.history_heading': 'Historique de maintenance',
  'equipment.no_history': 'Aucune intervention enregistrée.',
  'equipment.demo_note_creatable':
    'Service de démonstration, données fictives. Aucun pilotage ni diagnostic garanti. Un ticket est créé uniquement après votre approbation explicite, depuis une réponse vérifiée.',
  'equipment.demo_note_unavailable':
    'Service de démonstration, données fictives. Aucun pilotage ni diagnostic garanti. Création de ticket indisponible dans cet espace.',
  'equipment.ask_about': 'Poser une question sur cet équipement',
  'equipment.open_full_hub': 'Ouvrir la fiche équipement',
  'equipment.select_prompt':
    'Saisissez ou sélectionnez un identifiant d’équipement autorisé pour consulter son historique et ses tickets ouverts.',

  // History page
  'history.page_heading': 'Historique de maintenance',
  'history.page_subtitle':
    'Journal chronologique des interventions enregistrées dans le service de maintenance de démonstration.',
  'history.no_equipment_selected':
    'Sélectionnez et confirmez un équipement pour consulter son historique d’interventions.',

  // Tickets
  'tickets.page_heading': 'Tickets de maintenance',
  'tickets.page_subtitle':
    'Tickets fictifs du service de démonstration. La création d’un nouveau ticket s’effectue exclusivement depuis une réponse vérifiée dans l’Assistant avec approbation humaine explicite.',
  'tickets.detail_heading': 'Détail du ticket {ticketId}',
  'tickets.detail_back': 'Retour aux tickets',
  'tickets.detail_not_found':
    'Ticket introuvable pour l’équipement courant. Sélectionnez l’équipement concerné pour actualiser la liste.',
  'tickets.status_open': 'Ouvert',
  'tickets.status_in_progress': 'En cours',
  'tickets.view_detail': 'Voir le détail',
  'tickets.proposal_equipment_label': 'Équipement concerné par le ticket',
  'tickets.proposal_choose_equipment': 'Choisir l’équipement…',
  'tickets.propose_btn': 'Proposer un ticket',
  'tickets.draft_heading': 'Proposition de ticket de maintenance',
  'tickets.draft_legend_prefix': 'Brouillon',
  'tickets.draft_revision': 'révision {revision}',
  'tickets.draft_state_uncertain': 'résultat à confirmer',
  'tickets.draft_state_not_created': 'rien n’est encore créé',
  'tickets.field_equipment': 'Équipement',
  'tickets.field_title': 'Titre',
  'tickets.field_description': 'Description',
  'tickets.field_revision': 'Révision',
  'tickets.revalidation_required': 'Contenu modifié — nouvelle validation requise',
  'tickets.review_and_approve': 'Vérifier et approuver…',
  'tickets.refresh_preview': 'Actualiser l’aperçu',
  'tickets.discard_draft': 'Annuler le brouillon',
  'tickets.busy.preparing': 'Préparation du brouillon…',
  'tickets.busy.changing_equipment': 'Changement d’équipement…',
  'tickets.busy.refreshing': 'Actualisation de l’aperçu…',
  'tickets.busy.approving': 'Enregistrement du ticket dans la GMAO…',
  'tickets.busy.discarding': 'Suppression du brouillon…',
  'tickets.receipt_heading': 'Ticket créé',
  'tickets.receipt_replayed':
    'Ce ticket existait déjà pour cette approbation : aucun doublon n’a été créé.',
  'tickets.receipt_created': 'Ticket fictif enregistré dans le service de démonstration.',
  'tickets.dialog_title': 'Confirmer la création du ticket',
  'tickets.dialog_intro': 'Le ticket sera créé avec ce contenu exact.',
  'tickets.dialog_exact_label': 'Contenu exact du ticket',
  'tickets.dialog_checking_open': 'Vérification des tickets déjà ouverts…',
  'tickets.dialog_check_failed': 'Les tickets déjà ouverts n’ont pas pu être vérifiés.',
  'tickets.dialog_duplicate_title': 'Risque de doublon : déjà ouvert sur cet équipement',
  'tickets.dialog_back_to_draft': 'Revenir au brouillon',
  'tickets.dialog_confirm_create': 'Approuver et créer le ticket',
  'tickets.error.uncertain':
    'Le résultat est incertain : le ticket a peut-être été créé. Approuvez de nouveau ce même brouillon, sans le modifier : aucun doublon ne sera créé.',
  'tickets.error.source_refused':
    'La réponse source a expiré ou vos droits ont changé. Posez de nouveau la question pour proposer un ticket.',
  'tickets.error.check_tickets':
    'Le ticket a peut-être déjà été créé : vérifiez les tickets ouverts de l’équipement avant d’en proposer un autre.',
  'tickets.error.approved_elsewhere':
    'Ce brouillon est déjà approuvé ou fermé. Le ticket a peut-être déjà été créé : vérifiez les tickets ouverts de l’équipement avant d’en proposer un autre.',

  // Settings
  'settings.page_heading': 'Paramètres et profil',
  'settings.profile_heading': 'Session authentifiée',
  'settings.subject_label': 'Compte connecté',
  'settings.platform_label': 'Plateforme',
  'settings.language_label': 'Langue de l’interface',
  'settings.language_value': 'Français (fr-FR — référence projet)',
  'settings.display_heading': 'Préférences d’affichage',
  'settings.high_contrast_label': 'Mode contraste renforcé (session en cours uniquement)',
  'settings.high_contrast_help':
    'Améliore la lisibilité en atelier. Aucune donnée n’est enregistrée dans le stockage local du navigateur.',
  'settings.boundary_note':
    'La configuration des services backend, des modèles et des habilitations est gérée exclusivement côté serveur.',

  // Access denied & generic notices
  'notice.denied_title': 'Accès refusé',
  'notice.denied_body':
    'Vos droits actuels ne permettent pas cette opération. Contactez votre responsable maintenance.',
  'notice.unavailable_title': 'Service de maintenance indisponible',
  'notice.unavailable_body':
    'Les réponses documentaires restent consultables. Réessayez dans un instant.',
  'notice.generic_error': 'Traitement indisponible. Réessayez.',

  // API error codes
  'error.NETWORK_ERROR': 'Connexion indisponible. Réessayez.',
  'error.SESSION_CHANGED': 'Session modifiée. Reconnectez-vous.',
  'error.AUTHENTICATION_REQUIRED': 'Connexion nécessaire.',
  'error.ACCESS_DENIED': 'Accès refusé sous vos droits actuels.',
  'error.USER_REQUEST_ACTIVE': 'Une demande est déjà en cours pour votre compte.',
  'error.USER_QUOTA_EXCEEDED': 'Quota utilisateur atteint. Réessayez plus tard.',
  'error.JOB_CAPACITY_EXCEEDED': 'File de traitement pleine. Réessayez dans un instant.',
  'error.CONVERSATION_CONFLICT': 'Conflit de requête détecté pour cet identifiant de tour.',
  'error.INVALID_IMAGE': 'Photographie invalide (JPEG, PNG ou WEBP attendu).',
  'error.RESOURCE_LIMIT': 'Limite de taille ou de ressource dépassée (8 Mo maximum).',
  'error.PHOTO_TOO_LARGE': 'Photographie trop volumineuse (8 Mo maximum).',
  'error.UNTRUSTED_DATA': 'Contenu rejeté par la garde de sécurité.',
  'error.SENSITIVE_DATA': 'Donnée sensible bloquée par la garde de sécurité.',
  'error.EXECUTION_CANCELLED': 'Demande annulée.',
  'error.ENCODING_FAILED': 'Erreur d’encodage ou de mémoire du worker local.',
  'error.MODEL_UNAVAILABLE': 'Modèle local indisponible ou en cours de chargement.',
  'error.STORAGE_UNAVAILABLE': 'Stockage documentaire temporairement indisponible.',
  'error.EXECUTION_FAILED': 'Échec du traitement de la demande.',
  'error.EXECUTION_INTERRUPTED': 'Traitement interrompu avant complétion.',
  'error.CONSISTENCY_FAILED': 'Contrôle d’intégrité refusé.',
  'error.DOCUMENT_NOT_INDEXED': 'Aucun document indexé autorisé.',
  'error.SERVICE_UNAVAILABLE': 'Service temporairement indisponible. Réessayez.',
  'error.DRAFT_NOT_FOUND': 'Ce brouillon a expiré ou a été supprimé. Proposez un nouveau ticket.',
  'error.EQUIPMENT_NOT_FOUND': 'Équipement inconnu du service de maintenance.',
  'error.DRAFT_CONFLICT':
    'Le brouillon a changé. Relisez l’aperçu actualisé avant de l’approuver.',
  'error.DRAFT_BUSY': 'Une autre opération est en cours sur ce brouillon. Réessayez.',
  'error.APPROVAL_INVALID':
    'Cette approbation n’est plus valable. Relisez l’aperçu avant de l’approuver.',
  'error.APPROVAL_EXPIRED': 'L’approbation a expiré. Relisez l’aperçu avant de l’approuver.',
  'error.APPROVAL_REQUIRED': 'Une approbation explicite est nécessaire.',
  'error.SOURCE_TURN_NOT_VERIFIED': 'Cette réponse ne permet pas de préparer un ticket.',
  'error.TICKET_LIMIT_REACHED':
    'Cet équipement a trop de tickets ouverts. Aucun ticket n’a été créé.',
  'error.BODY_TOO_LARGE': 'Le texte du ticket est trop long. Raccourcissez la description.',
  'error.INVALID_ARGUMENTS':
    'Contenu du ticket invalide. Vérifiez l’équipement, le titre et la description.',
  'error.STORAGE_INVALID': 'Service de maintenance indisponible.',
  'error.MAINTENANCE_UNAVAILABLE': 'Service de maintenance indisponible.',
} as const;

export type MessageKey = keyof typeof FR_FR;

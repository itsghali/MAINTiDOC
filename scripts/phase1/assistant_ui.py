"""Streamlit controls for the real local documentary assistant."""
import os
import time
from contextlib import nullcontext
import streamlit as st
from maintidoc.assistant.documentary_profile import PROFILE, resolve_documentary_profile, require_documentary_profile

# Unprofiled legacy demo launchers retain their existing behavior.
if PROFILE in os.environ:
    _profile = resolve_documentary_profile()
    _profile.apply()
    import assistant_service as _documentary_adapter
    require_documentary_profile(_documentary_adapter, _profile)
from assistant_service import authorize_result
from image_import import registered_images
from manual_import import ManualImportError
from maintidoc.assistant.request_router import documentary_settings as automatic_settings
from maintidoc.ingestion.model import IngestionError
from presentation_data import render_page


def ask(document,question,visual,photo,pages,images,context,progress):
    from maintidoc.assistant.live_workflow import ask_workflow
    options = {}
    if PROFILE in os.environ or os.environ.get('MAINTIDOC_GENERIC_PREVIEW') == '1':
        import assistant_service
        options['app'] = assistant_service
    return ask_workflow(document,question,visual,photo,pages,images,context,progress,
                        equipment_id=None,
                        documentary_only=True,corpus_mode=True,**options)


@st.cache_resource(show_spinner='Préchargement des modèles locaux…')
def _startup(verify_corpus=False):
    from assistant_service import prewarm_local
    if verify_corpus:
        full_cpu = os.environ.get('MAINTIDOC_GENERIC_PREVIEW') == '1'
        return prewarm_local(verify_corpus=True,full_cpu=full_cpu)
    return prewarm_local()


def panel(document):
    from maintidoc.assistant.live_workflow import saved_sessions,load_session
    reactive = os.environ.get('MAINTIDOC_REACTIVE_UI') == '1'
    generic_preview = os.environ.get('MAINTIDOC_GENERIC_PREVIEW') == '1'
    submitted_at = None
    backend_seconds = None
    request_trace = None
    display_trace = None
    if generic_preview:
        st.caption('Aperçu expérimental : routage texte en priorité, contrôles documentaires conservés.')
    ready = not reactive
    if reactive or os.environ.get('MAINTIDOC_PREWARM') == '1':
        try:
            elapsed = _startup(True) if reactive else _startup()
        except Exception as error:
            # I10-S5 sanitized startup diagnostics (R-10: omit traceback frames)
            import json as _startup_json
            import sys as _startup_sys

            print(
                "MAINTIDOC_STARTUP_FAILURE " +
                _startup_json.dumps({
                    "exception": type(error).__name__,
                    "code": getattr(error, "code", "STARTUP_FAILED"),
                }, ensure_ascii=True),
                file=_startup_sys.stderr,
                flush=True,
            )
            if reactive:
                code = error.code if isinstance(error, IngestionError) else 'STARTUP_FAILED'
                st.warning('Assistant non prêt · '+code)
                if st.button('Réessayer le préchargement', key='assistant_prewarm_retry'):
                    st.rerun()
            else:
                st.warning('Préchargement indisponible. Les modèles seront vérifiés à la prochaine demande.')
        else:
            ready = True
            if reactive:
                st.success('Initialisation terminée — prêt à recevoir une question.')
            from assistant_service import CPU_IDLE_SECONDS
            st.caption(f'Préchargement initial effectué en {elapsed:.1f} s. Inactivité : CPU {CPU_IDLE_SECONDS // 60} min, Qwen/CUDA 5 min.')
    with st.expander('Questions enregistrées'):
        try:
            sessions=saved_sessions(document,corpus_mode=True)
            if sessions:
                selected=st.selectbox('Session enregistrée',[None]+[s['id'] for s in sessions],
                    format_func=lambda value:'Choisir une session' if value is None else
                        value[:8]+' · '+next(s['status'] for s in sessions if s['id']==value),key='assistant_saved_session')
                if st.button('Reprendre la session',disabled=selected is None):
                    st.session_state.pop('assistant_result',None)
                    try:st.session_state['assistant_result']=load_session(document,selected)
                    except IngestionError as error:
                        st.error('Session non récupérable sous les droits et versions actuels. Une nouvelle demande est nécessaire. ('+error.code+')')
        except IngestionError:
            st.warning('Les sessions enregistrées sont indisponibles.')
    try:
        photos=registered_images()
    except ManualImportError:
        photos=[]
        st.warning("Le registre des photos ne peut pas être vérifié.")
    st.caption('Recherche dans tous les documents autorisés et prêts.')
    from maintenance_ui import request_options
    maintenance=request_options()
    with st.form('assistant_question'):
        question=st.text_area("Votre question",placeholder="Pose une question sur les documents autorisés.",key='assistant_question_text')
        photo_sha=None
        if photos:
            photo_sha=st.selectbox("Photo à joindre à la question (facultatif)",[None]+[p['sha256'] for p in photos],
                                  format_func=lambda value:'Aucune photo' if value is None else next(p['original_filename'] for p in photos if p['sha256']==value),key='assistant_photo')
        submitted=st.form_submit_button("Poser la question",type='primary',disabled=not ready) if reactive else st.form_submit_button("Poser la question",type='primary')
    if submitted and ready:
        submitted_at = time.perf_counter()
        st.session_state.pop('assistant_result',None)
        if not question.strip():
            st.warning("Saisis une question avant de lancer la recherche.")
        else:
            worker_diagnostics = []
            settings = None
            try:
                if reactive:
                    with st.chat_message('user'):
                        st.text(question)
                settings=automatic_settings(question,photo_sha,generic_documentary=generic_preview and maintenance is None)
                if generic_preview:
                    from assistant_service import capture_worker_diagnostic
                    from maintidoc.observability import capture_request_diagnostics
                    capture = capture_worker_diagnostic()
                    timing_capture = capture_request_diagnostics()
                else:
                    capture = nullcontext([])
                    timing_capture = nullcontext(None)
                with capture as worker_diagnostics, timing_capture as request_trace, st.status("Préparation du manuel et de l’assistant…",expanded=True) as status:
                    if maintenance is not None:
                        from maintenance_ui import ask_maintenance
                        result=ask_maintenance(document,question,settings,photo_sha,
                            lambda message:status.update(label=message),maintenance)
                    else:
                        result=ask(document,question,settings['visual'],photo_sha,settings['pages'],settings['images'],settings['context'],
                                   progress=lambda message:status.update(label=message))
                    status.update(label="Recherche et contrôles terminés",state='complete',expanded=False)
                backend_seconds = time.perf_counter() - submitted_at
                st.session_state['assistant_result']=result
            except (IngestionError,ManualImportError) as error:
                code=error.code if isinstance(error,IngestionError) else str(error)
                messages={'MODEL_UNAVAILABLE':'Modèle local ou GPU indisponible. Vérifie Ollama et les modèles existants.',
                          'CPU_FALLBACK_REFUSED':'La mémoire graphique disponible ne suffit pas. Ferme les autres applications utilisant le GPU puis réessaie.',
                          'RESOURCE_LIMIT':'Le traitement a dépassé sa limite de ressources ou le GPU est occupé.',
                          'ACCESS_DENIED':'Les droits ou la génération du document ont changé. Relance sous les droits actuels.',
                          'STORAGE_UNAVAILABLE':'Les magasins sont indisponibles. Vérifie Docker Desktop.'}
                messages['HISTORY_UNAVAILABLE']='Historique de maintenance indisponible. La réponse et le brouillon restent bloqués jusqu’à sa consultation.'
                messages['DOCUMENT_NOT_INDEXED']='La préparation du manuel n’est pas terminée. Vérifie son état ou réessaie sa préparation.'
                messages['EQUIPMENT_CONFIRMATION_REQUIRED']='Saisis et confirme l’identifiant d’équipement avant de consulter la maintenance.'
                messages['MAINTENANCE_UNAVAILABLE']='Le service de maintenance de démonstration est indisponible.'
                messages['MAINTENANCE_ACCESS_DENIED']='Accès maintenance refusé : choisis un équipement autorisé dans le catalogue maintenance, puis confirme son identifiant.'
                st.error(messages.get(code,'Le traitement n’a pas abouti : '+code))
                if generic_preview:
                    from maintidoc.assistant.request_router import query_placement
                    from maintidoc.ingestion.model import IngestionError as RoutingError
                    placement = None
                    if settings is not None:
                        try:
                            placement = query_placement(question, settings['visual'], photo_sha).value
                        except RoutingError:
                            pass
                    with st.expander('Diagnostic de l’échec (sans contenu documentaire)', expanded=True):
                        st.json(dict(code=code, placement=placement,
                                     photo_attached=bool(photo_sha),
                                     visual_requested=bool(settings and settings['visual']),
                                     elapsed_seconds=round(time.perf_counter()-submitted_at,3),
                                     worker_diagnostic=worker_diagnostics[0] if worker_diagnostics else None))
    result=st.session_state.get('assistant_result')
    if not result or ('corpus_sources' not in result and (document is None or result['source_sha256']!=document['sha256'])):
        return
    if not result.get('orchestration'):
        st.error('Relance la question pour vérifier la réponse avec les sources actuelles.')
        return
    try:
        session_id=result.get('orchestration',{}).get('session_id')
        if (reactive and session_id and result.get('orchestration', {}).get('mode') == 'documentary'
                and not result.get('photo_sha256')):
            from maintidoc.assistant.live_workflow import load_session_with_sources
            if generic_preview:
                import assistant_service
                from maintidoc.observability import capture_request_diagnostics
                with capture_request_diagnostics() as display_trace:
                    result,source=load_session_with_sources(document,session_id,app=assistant_service)
            else:
                result,source=load_session_with_sources(document,session_id)
            st.session_state['assistant_result']=result
        else:
            if session_id:
                # Cached browser state cannot bypass current ownership, runtime,
                # source authority or a newer committed draft revision.
                result=load_session(document,session_id)
                st.session_state['assistant_result']=result
            source=authorize_result(document,result)
    except (IngestionError,ManualImportError):
        st.error("La réponse précédente doit être régénérée : les preuves, les droits ou leur vérification ne sont plus valides.")
        return
    if result.get('corpus_status',{}).get('pending'):
        st.info('Certains documents attendent leur préparation et n’ont pas été recherchés.')
    answer=result['answer']
    notice=st.session_state.pop('assistant_session_notice',None)
    if notice:st.info(notice)
    st.markdown("**Réponse documentaire**")
    st.badge({'answer':'Réponse sourcée','clarify':'Clarification nécessaire','abstain':'Sources insuffisantes'}[answer['decision']])
    listing=result.get('listing',{})
    if listing.get('items'):
        st.markdown('**Problèmes documentés — '+listing['title']+'**')
        st.dataframe([{'Problème':i['label'],'Page':i['page'],'Source':i['source_id']} for i in listing['items']],
                     hide_index=True,width='stretch')
        st.caption('Lignes repérées dans la colonne Erreur/problème des tableaux, pages '+
                   ', '.join(map(str,listing['pages']))+'. Les causes ne sont pas présentées comme des problèmes distincts.')
        st.info('Couverture limitée aux lignes structurées identifiées dans ces tableaux ; aucune exhaustivité sur tous les documents n’est garantie.')
        if listing['truncated']:st.warning('Liste limitée à 64 entrées. Précise une page pour poursuivre.')
    else:
        for claim in answer['claims']:
            st.text(claim['statement']+' ['+claim['source_id']+']')
        if 'calculation' in answer:
            from maintidoc.assistant.calculations import presentation
            from maintidoc.assistant.grounding import normalized
            calculation = presentation(answer,normalize=normalized)
            st.text(calculation['statement']+' ['+', '.join(calculation['source_ids'])+']')
    if listing.get('reason') and listing.get('options'):
        st.info('Documents possibles : '+' ; '.join(listing['options']))
    if (answer['decision']=='answer' and ((result.get('execution') or {}).get('review') or {})
            .get('critique',{}).get('answer_coverage')=='partial'):
        st.info('Les sources permettent de répondre à une partie de la question.')
    if answer['clarification']:st.info(answer['clarification'])
    if ((result.get('execution') or {}).get('retrieval') or {}).get('candidate_generic_route') == 'degraded':
        st.warning('Reclassement indisponible. La recherche hybride a été utilisée.')
    if answer['observations']:
        st.markdown('**Observations sur la photo**')
        for value in answer['observations']:st.text(value)
    if answer['hypotheses']:
        st.markdown('**Hypothèses non confirmées**')
        for value in answer['hypotheses']:st.text(value)
    if generic_preview and submitted_at is not None and backend_seconds is not None:
        # Server-side through the final source/session guard and answer UI
        # enqueue, not browser paint time or a media/voice latency measurement.
        elapsed = time.perf_counter() - submitted_at
        execution = result.get('execution') or {}
        retrieval = execution.get('retrieval') or {}
        generation = execution.get('generation') or {}
        review = execution.get('review') or {}
        depth = retrieval.get('candidate_rerank_depth')
        st.caption(f'Réponse vérifiée (serveur → affichage demandé) : {elapsed:.2f} s · moteur : {backend_seconds:.2f} s')
        with st.expander('Diagnostic de réactivité (expérimental)'):
            def timings(trace, root):
                if trace is None: return None
                from s4_recovery_evidence import exclusive_timing
                result = exclusive_timing(trace.snapshot(), root_operation=root)
                return None if result is None else {k:round(v/1000,3) for k,v in result['exclusive_ms'].items()}
            st.json(dict(
                query_placement=retrieval.get('placement'),
                visual_requested=bool(result.get('request', {}).get('visual_query')),
                photo_attached=bool(result.get('photo_sha256')),
                route=retrieval.get('candidate_generic_route',retrieval.get('candidate_scoped_route')),
                route_reason=retrieval.get('candidate_generic_reason',retrieval.get('candidate_scoped_reason')),
                rerank_placement=retrieval.get('rerank_placement'),
                rerank_depth=depth,
                rerank_seconds=(retrieval.get('rerank') or {}).get('seconds'),
                generation_seconds=generation.get('generation_seconds'),
                review_seconds=review.get('review_seconds'),
                linked_quotes_used=generation.get('linked_quotes_used'),
                backend_seconds=round(backend_seconds,3), server_display_enqueue_seconds=round(elapsed,3),
                worker_reused=(retrieval.get('query') or {}).get('worker_reused'),
                retrieval_timings=retrieval.get('timings'),
                request_exclusive_seconds=timings(request_trace,'request.documentary'),
                display_exclusive_seconds=timings(display_trace,'session.load')))
    workflow=result.get('orchestration',{})
    if workflow.get('history_mode')=='TEST_ONLY':
        st.warning('Démonstration : historique fictif, équipement de test. Aucun ticket créé.')
    draft=workflow.get('ticket_draft')
    if workflow.get('history_mode')=='REAL_MCP_DEMO':
        from maintenance_ui import show_history,ticket_panel
        show_history(workflow)
        if draft:ticket_panel(workflow['session_id'])
    elif draft:
        st.markdown('**Brouillon de ticket — à valider**')
        st.text('Équipement : '+draft['equipment_id'])
        st.text(draft['title'])
        st.text(draft['description'])
        session_id=workflow.get('session_id')
        if session_id:
            from maintidoc.assistant.live_workflow import edit_session,approve_session
            from maintidoc.assistant.sessions import draft_digest
            from assistant_service import SUBJECT
            revision=workflow['draft_revision']
            if workflow.get('approval_status')=='approved':
                st.success('Ce contenu exact est approuvé localement. Aucun ticket créé ; connexion MCP à livrer.')
            else:st.info('Création suspendue. Relis le contenu exact avant de l’approuver.')
            with st.form('ticket_'+session_id+'_'+str(revision)):
                title=st.text_input('Titre du brouillon',value=draft['title'],max_chars=250)
                description=st.text_area('Description du brouillon',value=draft['description'],max_chars=4000)
                save=st.form_submit_button('Enregistrer les modifications')
                approve=st.form_submit_button('Approuver ce contenu exact')
            if save or approve:
                try:
                    edited=dict(equipment_id=draft['equipment_id'],title=title,description=description)
                    if edited!=draft:
                        result=edit_session(document,session_id,revision,edited)
                        st.session_state['assistant_result']=result
                        st.session_state['assistant_session_notice']='Brouillon modifié : approbation annulée. Relis la nouvelle révision avant de l’approuver.'
                        st.rerun()
                    elif approve:
                        result=approve_session(document,session_id,revision,draft_digest(SUBJECT,result))
                        st.session_state['assistant_result']=result
                        st.session_state['assistant_session_notice']='Contenu exact approuvé localement. Aucun ticket créé.'
                        st.rerun()
                    else:st.info('Le brouillon est inchangé.')
                except IngestionError:
                    st.session_state.pop('assistant_result',None)
                    st.error('Opération refusée : session modifiée, droits ou versions périmés. Recharge la session ou régénère la réponse.')
        else:st.info('Session historique : régénère la réponse pour modifier ou approuver le brouillon. Aucun ticket créé.')
    visible_evidence=result['evidence']
    if listing.get('items'):
        selected_source=st.selectbox('Consulter une source de la liste',
            [e['evidence_id'] for e in listing['evidence']],key='listing_source_'+result['orchestration']['session_id'])
        visible_evidence=[e for e in listing['evidence'] if e['evidence_id']==selected_source]
    for item in visible_evidence:
        claims=[c for c in answer['claims'] if c['source_id']==item['evidence_id']]
        with st.expander(f'Source {item["evidence_id"]} · page {item["page"]}'):
            if claims:
                for claim in claims:
                    if item['kind']=='visual':st.caption('Preuve visuelle documentaire · '+item['element_id'])
                    else:st.text(claim['quote'])
            elif item['text']:st.text(item['text'])
            raw=source[item['source_sha256']] if 'corpus_sources' in result else source
            # Expanded UI containers execute their contents even while closed.
            # In reactive mode, render verified page images only on demand.
            preview = not reactive or st.checkbox(
                'Afficher la page originale', key='assistant_preview_'+str(session_id)+'_'+item['evidence_id'])
            if preview:
                st.image(render_page(raw,item['page']),width=480,alt=f'Page source {item["page"]} de la réponse')
            names={s['source_sha256']:s['profile']['title'] for s in result.get('corpus_sources',[])}
            st.caption('Document : '+names.get(item.get('source_sha256'),item['document_id'])+' · version : '+item['version'])
    st.caption('Vérifie les sources avant toute intervention.')
    with st.expander('Détails de cette exécution'):
        st.json({key:result[key] for key in ['index_id','trace','request','execution'] if key in result})

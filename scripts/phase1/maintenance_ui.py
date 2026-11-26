"""User-initiated fictional maintenance; no token in Streamlit state or output."""
import streamlit as st
from maintidoc.ingestion.model import IngestionError


def request_options():
    with st.expander('Maintenance de démonstration'):
        enabled=st.checkbox('Consulter la maintenance',value=False,key='mcp_maintenance_enabled')
        if not enabled:return None
        st.caption('Fiches et tickets fictifs. La référence du manuel décrit un modèle, pas un exemplaire physique identifié.')
        from maintidoc.maintenance.catalogue import list_catalogue
        from maintidoc.maintenance.workflow import configured_bridge,safe_call
        import assistant_service as app
        try:
            bridge=configured_bridge(app)
            options=safe_call(lambda:list_catalogue(bridge.database,bridge.user_id))
        except IngestionError:
            options=[]
            st.warning('Catalogue maintenance indisponible sous les droits actuels.')
        by_id={entry['equipment_id']:entry for entry in options}
        # A previous browser choice is never an authorization or implicit selection.
        if st.session_state.get('mcp_catalogue_choice') not in by_id:
            st.session_state['mcp_catalogue_choice']=None
        def choose():
            st.session_state['mcp_equipment']=st.session_state.get('mcp_catalogue_choice') or ''
            st.session_state['mcp_equipment_confirmed']=False
        st.selectbox('Équipement du catalogue maintenance',[None]+list(by_id),index=0,
            format_func=lambda value:'Choisir un équipement' if value is None else by_id[value]['label']+' · '+value,
            key='mcp_catalogue_choice',on_change=choose)
        with st.expander('Saisir un identifiant directement'):
            equipment=st.text_input('Identifiant de l’équipement',max_chars=100,key='mcp_equipment')
        if equipment:st.caption('Identifiant retenu : '+equipment)
        confirmed=st.checkbox('Je confirme cet identifiant d’équipement',value=False,key='mcp_equipment_confirmed')
        ticket=st.checkbox('Préparer un brouillon de ticket',value=False,key='mcp_ticket_requested')
        return dict(equipment_id=equipment,confirmed=confirmed,ticket_requested=ticket)


def ask_maintenance(document,question,settings,photo,progress,options):
    import assistant_service as app
    from maintidoc.maintenance.workflow import configured_bridge
    from maintidoc.maintenance.contracts import ReadArguments
    from pydantic import ValidationError
    from maintidoc.assistant.live_workflow import ask_workflow
    if options.get('confirmed') is not True:raise IngestionError('EQUIPMENT_CONFIRMATION_REQUIRED')
    try:ReadArguments(equipment_id=options['equipment_id'])
    except (KeyError,ValidationError):raise IngestionError('EQUIPMENT_CONFIRMATION_REQUIRED') from None
    bridge=configured_bridge(app)
    try:
        bridge.check_access(options['equipment_id'])
    except IngestionError as error:
        if error.code in {'ACCESS_DENIED','EQUIPMENT_NOT_FOUND'}:
            raise IngestionError('MAINTENANCE_ACCESS_DENIED') from None
        raise
    return ask_workflow(document,question,settings['visual'],photo,settings['pages'],settings['images'],settings['context'],progress,
        equipment_id=options['equipment_id'],maintenance_bridge=bridge,
        ticket_requested=options['ticket_requested'],documentary_only=False,corpus_mode=True)


def show_history(workflow):
    if workflow.get('maintenance_epoch') is None:
        st.caption('Maintenance non consultée : la demande a été arrêtée avant les lectures.')
        return
    st.info('Maintenance de démonstration : données fictives consultées lors de cette réponse, distinctes des sources documentaires.')
    with st.expander('Historique et tickets consultés'):
        history=workflow.get('history',{}).get('records',[])
        st.markdown('**Historique**')
        if not history:st.text('Aucune intervention enregistrée.')
        for item in history:st.text(item)
        st.markdown('**Tickets ouverts consultés**')
        tickets=workflow.get('open_tickets',[])
        if not tickets:st.text('Aucun ticket ouvert lors de la consultation.')
        for ticket in tickets:
            st.text(ticket['ticket_id']+' · '+ticket['title'])
            st.text(ticket['description'])


def ticket_panel(session_id):
    from maintidoc.maintenance.workflow import application
    try:
        service=application();view=service.view(session_id)
        if view['receipt']:
            result=view['receipt']
            st.success('Ticket fictif créé : '+result['ticket']['ticket_id'])
            st.text('Équipement : '+result['equipment_id'])
            st.text(result['ticket']['title']);st.text(result['ticket']['description'])
            return
        if view['uncertain']:
            st.warning('Une création a été tentée sans confirmation disponible. Aucun nouvel envoi automatique. Recharge pour vérifier son état ; sinon formule une nouvelle demande.')
            return
        displayed=view['preview'];ticket=displayed['ticket']
        st.markdown('**Ticket fictif — contenu exact à approuver**')
        st.text('Équipement : '+ticket['equipment_id'])
        st.text(ticket['title']);st.text(ticket['description'])
        with st.form('mcp_ticket_'+session_id+'_'+str(displayed['revision'])):
            title=st.text_input('Titre du ticket',value=ticket['title'],max_chars=250,key='mcp_ticket_title_'+session_id+'_'+str(displayed['revision']))
            description=st.text_area('Description du ticket',value=ticket['description'],max_chars=4000,key='mcp_ticket_description_'+session_id+'_'+str(displayed['revision']))
            save=st.form_submit_button('Enregistrer ce brouillon')
            approve=st.form_submit_button('Approuver et créer ce ticket fictif')
        if save or approve:
            edited=dict(equipment_id=ticket['equipment_id'],title=title,description=description)
            if edited!=ticket:
                service.edit(session_id,displayed,edited)
                st.session_state['assistant_session_notice']='Brouillon modifié : relis le nouveau contenu avant de l’approuver.'
                st.rerun()
            elif approve:
                service.approve_and_create(session_id,displayed,confirmed=True)
                st.session_state['assistant_session_notice']='Création du ticket fictif confirmée.'
                st.rerun()
            else:st.info('Brouillon inchangé.')
    except IngestionError as error:
        st.error('Ticket indisponible : recharge la session ou régénère la réponse sous les droits actuels. ('+error.code+')')

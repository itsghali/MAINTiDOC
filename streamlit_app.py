"""Single-page local demonstration of manual ingestion and indexing."""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts/phase1"))
from presentation_data import COLLECTIONS, SOURCE_SHA, PresentationError, extracted_figure, load_bundle, render_page
from manual_import import ManualImportError, read_registered_source, register_pdf
from image_import import registered_images, register_image, read_registered_image
from assistant_ui import panel as assistant_panel
from manual_processing import documents, state as processing_state, process, load_live, GROUP, FAMILY
from maintidoc.corpus_manifest import FINAL_FAMILIES
from maintidoc.ingestion.model import IngestionError

st.set_page_config(page_title="MaintiDoc | Manuels", page_icon="📚", layout="wide", initial_sidebar_state="expanded")
LABELS = {"paragraph": "Paragraphe", "table": "Tableau", "page": "Page rendue",
          "figure": "Image extraite", "ocr_text": "Texte OCR"}


@st.cache_data(max_entries=20, show_spinner=False)
def preview(source, page, bbox=None):
    return render_page(source, page, bbox)


@st.cache_data(max_entries=20, show_spinner=False)
def figure(source, page, expected_sha):
    return extracted_figure(source, page, expected_sha)


def prepare_manual(document):
    """Prepare this imported source once; process verifies any existing index."""
    try:
        with st.spinner("Préparation automatique : ingestion et indexation du manuel…"):
            result = process(document, with_index=True)
        if result["status"] != "INDEXED":
            raise IngestionError("PROCESSING_FAILED")
        st.success("Ingestion et indexation terminées pour ce manuel.")
        if document["sha256"] == SOURCE_SHA:
            st.session_state["reference_view"] = "Traitement local actuel"
    except (IngestionError, ManualImportError) as error:
        code = error.code if isinstance(error, IngestionError) else str(error)
        st.error("La préparation du manuel a échoué : " + code + ". Aucun index incomplet activé. Utilise « Réessayer la préparation du manuel » après correction.")


def importer():
    import hashlib
    with st.popover("Ajouter un fichier"):
        uploaded = st.file_uploader("PDF, JPG ou PNG", type=["pdf", "jpg", "jpeg", "png"],
                                    max_upload_size=50, key="new_file")
        selected_family = st.selectbox(
            "Famille d’équipement (obligatoire pour un PDF)",
            options=["", *FINAL_FAMILIES],
            format_func=lambda v: "— Choisir la famille —" if not v else v,
            key="import_equipment_family",
        )
        authorized = st.checkbox("Je suis autorisé à utiliser ce fichier dans le projet.", key="file_usage_authorized")
        if uploaded is None or not authorized:
            st.session_state.pop("last_file_attempt", None)
            return
        raw = uploaded.getvalue()
        signature = (hashlib.sha256(raw).hexdigest(), uploaded.name, selected_family)
        if st.session_state.get("last_file_attempt") != signature:
            st.session_state["last_file_attempt"] = signature
            try:
                if raw.startswith(b"%PDF-"):
                    result = register_pdf(raw, uploaded.name, True, family=selected_family or None)
                    st.session_state["last_manual_import"] = result
                    prepare_manual(result["document"])
                    st.success("PDF ajouté." if result["created"] else "Ce PDF est déjà présent.")
                elif raw.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
                    result = register_image(raw, uploaded.name, True)
                    st.session_state["selected_photo"] = result["image"]["sha256"]
                    st.session_state["assistant_photo"] = result["image"]["sha256"]
                    st.session_state["last_image_import"] = result
                    st.success("Image enregistrée localement." if result["created"] else "Cette image est déjà enregistrée.")
                else:
                    raise ManualImportError("INVALID_FILE")
            except ManualImportError as error:
                messages = {
                    "FAMILY_REQUIRED": "Import PDF refusé : choisis explicitement une famille d’équipement (SAN_2000 ou SEARCHLINE_EXCEL).",
                    "INVALID_FAMILY": "Import PDF refusé : famille d’équipement invalide (seules SAN_2000 et SEARCHLINE_EXCEL sont autorisées).",
                    "TOO_LARGE": "Le PDF dépasse la limite de 50 Mo.",
                    "IMAGE_TOO_LARGE": "La photo dépasse la limite de 20 Mo.",
                    "TOO_MANY_PAGES": "Le PDF dépasse la limite de 500 pages.",
                    "BUSY": "Un import est déjà en cours. Réessaie dans un instant.",
                }
                st.error(messages.get(str(error), "Fichier refusé : utilise un PDF lisible ou une photo JPG/PNG valide."))
        photo = st.session_state.get("last_image_import")
        if photo and photo["image"]["sha256"] == signature[0]:
            try:
                st.image(read_registered_image(photo["image"]), width=240, alt="Aperçu de l’image importée")
            except ManualImportError:
                st.error("La photo ne peut plus être vérifiée.")


def sidebar(bundle, page_control=True):
    """Controls belonging only to the optional document explorer."""
    page = None
    if page_control:
        page = st.number_input("Page du manuel", min_value=1, max_value=bundle["counts"]["pages"], value=1, step=1, key="page_number")
    return page, 520


def inventory(bundle):
    c = bundle["counts"]
    with st.expander(f"Inventaire du document · {c['elements']} éléments extraits"):
        st.write(f"{c['paragraphs']} paragraphes · {c['tables']} tableaux détectés · {c['figures']} images embarquées · {c['pages']} pages rendues")
        query = st.text_input("Filtrer par mot ou identifiant", key="inventory_filter",
                              help="Filtre lexical sur l’inventaire enregistré, sans recherche vectorielle.")
        term = query.strip().casefold()
        elements = [e for e in bundle["elements"] if not term or term in (e["element_id"] + " " + e.get("text", "")).casefold()]
        st.caption(f"{len(elements)} élément(s) affiché(s) · filtre lexical")
        if elements:
            st.dataframe([{"Page": e["page"], "Élément": e["element_id"], "Type": LABELS[e["element_type"]],
                           "Canal d’indexation": "Texte" if e["kind"] == "text" else "Visuel",
                           "Aperçu": e.get("text", "")[:140]} for e in elements],
                         hide_index=True, height=240, alt="Inventaire des éléments extraits du manuel Honeywell")
        else:
            st.info("Aucun élément ne correspond à ce filtre.")


def document_details(document):
    chosen = document["sha256"]
    try:
        historical = False
        if chosen == SOURCE_SHA:
            historical = st.radio("Résultats à consulter", ["Preuves S4 enregistrées", "Traitement local actuel"],
                                  horizontal=True, key="reference_view") == "Preuves S4 enregistrées"
        with st.spinner("Vérification des résultats du manuel sélectionné…"):
            live = None if historical else load_live(document)
        if live:
            bundle, source = live
        elif historical:
            bundle, source = load_bundle()
            bundle.update(live=False, indexed=True)
        else:
            source = read_registered_source(document)
            page, height = sidebar({"counts": {"pages": document["pages"]}})
            st.info("Ce manuel est sélectionné. Importe-le pour lancer sa préparation automatique, ou utilise « Réessayer la préparation du manuel ».")
            job = processing_state(document)
            if job and job.get("status") == "FAILED":
                st.warning("Dernier traitement en échec : " + job.get("error", "PROCESSING_FAILED"))
            st.markdown(f"**Source sélectionnée · page {page} / {document['pages']}**")
            with st.container(height=height, border=True):
                st.image(preview(source, page), width="stretch", alt="Page du manuel actif avant ingestion")
            st.caption("Aucune extraction ni aucun vecteur affiché pour ce document avant le traitement.")
            return
    except (PresentationError, ManualImportError, IngestionError) as error:
        if str(error) == "MISSING_EXPORT":
            st.warning("Les données de présentation ne sont pas encore préparées sur cette station.")
            st.code(".venv/Scripts/python.exe scripts/phase1/prepare_presentation.py", language="powershell")
        else:
            st.error("Le manuel actif ne peut pas être vérifié ou ses magasins sont indisponibles. Affichage interrompu ; les résultats d’un autre manuel ne sont pas utilisés.")
        st.stop()

    _, pane_height = sidebar(bundle, page_control=False)
    c = bundle["counts"]
    is_live, indexed = bundle.get("live", False), bundle.get("indexed", True)
    st.subheader("Résultats du manuel actif" if is_live else "Démonstration enregistrée · manuel Honeywell de référence")
    with st.container(horizontal=True):
        st.badge("Source vérifiée", icon=":material/verified:", color="green")
        st.badge("Lecture des magasins actuels" if is_live else "Résultats du 03/11/2026", icon=":material/history:", color="blue")
        st.badge("Consultation des preuves", icon=":material/visibility:", color="gray")
    with st.container(border=True):
        st.markdown("**Manuel chargé**")
        st.caption(bundle["source_name"])
        st.write("PDF → extraction native / OCR si nécessaire → métadonnées et sources → embeddings → deux collections Qdrant")
        st.caption("PostgreSQL : métadonnées et droits · MinIO : fichiers · Qdrant : vecteurs")
    with st.container(horizontal=True):
        st.metric("Pages du manuel", str(c["pages"]), border=True)
        st.metric("Éléments extraits", f'{c["elements"]:,}'.replace(",", " "), border=True)
        st.metric("Points texte", f'{c["text"]:,}'.replace(",", " ") if indexed else "Non calculés", border=True)
        st.metric("Points visuels", str(c["visual"]) if indexed else "Non calculés", border=True)
    inventory(bundle)

    st.subheader("1 · Examiner l’ingestion", anchor="ingestion")
    if is_live:
        ocr_pages = len({e["page"] for e in bundle["elements"] if e["element_type"] == "ocr_text"})
        st.caption(f'Extraction du manuel actif : {ocr_pages} page(s) avec sortie OCR. Provenance relue depuis les services sous droits actuels.')
    else:
        st.caption("Le manuel original possède une couche textuelle exploitable. L’OCR docTR a été testé séparément sur des vues scannées et mixtes traçables.")
    st.caption("Exploration de tout le manuel : choisis un type, puis une des pages qui en contient.")
    totals = {kind: sum(e["element_type"] == kind for e in bundle["elements"]) for kind in LABELS}
    available = [kind for kind in ("paragraph", "table", "figure", "page", "ocr_text") if totals[kind]]
    controls = st.columns([1, 1, 2])
    with controls[0]:
        element_type = st.selectbox("Type d’élément", available,
                                    format_func=lambda value: f"{LABELS[value]} ({totals[value]})", key="element_type")
    matching = [e for e in bundle["elements"] if e["element_type"] == element_type]
    pages = sorted({e["page"] for e in matching})
    scope = (bundle["source_sha256"], element_type)
    if st.session_state.get("explorer_scope") != scope or st.session_state.get("page_number") not in pages:
        st.session_state["page_number"] = pages[0]
        st.session_state["explorer_scope"] = scope
    with controls[1]:
        page_number = st.selectbox("Page contenant ce type", pages, key="page_number",
                                   format_func=lambda page: f"Page {page}")
    candidates = [e for e in matching if e["page"] == page_number]
    element_scope = (*scope, page_number)
    if st.session_state.get("element_scope") != element_scope:
        st.session_state["element_position"] = max(range(len(candidates)), key=lambda value: len(candidates[value].get("text", "")))
        st.session_state["element_scope"] = element_scope
    with controls[2]:
        position = st.selectbox("Élément à examiner", range(len(candidates)),
                                format_func=lambda value: candidates[value]["element_id"], key="element_position")
    st.caption(f"{len(matching)} élément(s) de ce type dans le manuel · {len(pages)} page(s) correspondante(s).")
    selected = candidates[position]
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(f"**Page originale · {page_number} / {c['pages']}**")
        with st.container(border=True, height=pane_height):
            st.image(preview(source, page_number), width="stretch", alt=f"Page {page_number} du manuel Honeywell original")
    with right:
        st.markdown(f"**{LABELS[element_type]} extrait · page {page_number}**")
        with st.container(border=True, height=pane_height):
            if selected.get("cells"):
                cells = selected["cells"]
                width = max(map(len, cells))
                st.dataframe({f"Colonne {i+1}": [row[i] if i < len(row) else "" for row in cells] for i in range(width)},
                             hide_index=True, height=320, alt="Cellules réellement extraites du tableau")
            elif selected.get("text"):
                st.text(selected["text"])
            elif element_type == "figure":
                try:
                    raw = figure(source, page_number, selected["asset_sha256"])
                except PresentationError:
                    st.error("Cette image ne correspond pas à l’empreinte enregistrée. Affichage interrompu.")
                    st.stop()
                st.image(raw, width="stretch", alt=f"Image originale extraite {selected['element_id']}")
                st.caption("Octets de l’image embarquée vérifiés par leur empreinte.")
            else:
                st.image(preview(source, page_number), width="stretch", alt=f"Rendu de la page {page_number} conservée comme élément visuel")
            st.caption(f"Identifiant : {selected['element_id']} · Méthode : {selected['extraction_method']}")
    with st.expander("Provenance et droits enregistrés de cet élément"):
        st.dataframe([{"Champ": key, "Valeur": str(selected.get(key, ""))}
                      for key in ("document_id", "version", "page", "element_id", "equipment_type", "authorized_groups", "bbox")],
                     hide_index=True, alt="Métadonnées de l’élément documentaire sélectionné")
        st.caption("Les droits ont été revérifiés par les services pendant cette lecture." if is_live else "Les groupes sont ceux de la campagne enregistrée. L’export local ne constitue pas une autorité de droits actuelle.")

    st.subheader("2 · Retrouver l’élément dans l’index", anchor="indexation")
    if not indexed:
        st.info("Ingestion terminée. Les points ne sont pas encore calculés : utilise « Réessayer la préparation du manuel » pour terminer.")
        return
    text_col, image_col = st.columns(2)
    with text_col:
        with st.container(border=True):
            st.markdown("**Index texte · BGE-M3**")
            st.metric("Points enregistrés", f'{c["text"]:,}'.replace(",", " "))
            st.write(f'{c["paragraphs"]} paragraphes + {c["tables"]} tableaux' + (f' + {sum(e["element_type"] == "ocr_text" for e in bundle["elements"])} lignes OCR' if is_live else "") + ' → vecteurs de 1024 dimensions.')
            st.caption(COLLECTIONS["text"][0])
    with image_col:
        with st.container(border=True):
            st.markdown("**Index visuel · CLIP ViT-B/32**")
            st.metric("Points enregistrés", str(c["visual"]))
            st.write(f'{c["pages"]} pages + {c["figures"]} images → vecteurs de 512 dimensions.')
            st.caption(COLLECTIONS["visual"][0])
    st.markdown("**Correspondance avec l’élément sélectionné**")
    name, dimensions = COLLECTIONS[selected["kind"]]
    st.dataframe([{"Élément": selected["element_id"], "Page": selected["page"], "Collection": name,
                   "Dimension": dimensions, "Identifiant du point": selected["point_id"]}],
                 hide_index=True, alt="Correspondance entre l’élément extrait et son point Qdrant enregistré")
    with st.expander("Empreintes et génération de l’index"):
        st.caption("Empreintes des vecteurs réellement calculés lors de la campagne ; leurs valeurs numériques ne sont pas exportées ici.")
        st.json({"index_id": bundle["index_id"], "extraction_generation": selected["generation_id"],
                 "source_sha256": bundle["source_sha256"], "vector_sha256": selected["vector_sha256"]})
    if is_live:
        st.success("Ce document possède un index actif vérifié : sources, éléments et points correspondent au manuel sélectionné.")
        st.caption("Ce nouveau traitement est distinct de la campagne historique de 77 scénarios ; aucune nouvelle validation de phase n’est déduite.")
        return
    with st.expander("Validation · 77 scénarios effectifs"):
        st.write("22 S4 + 18 contrats + 20 S2 + 16 S3 + 1 contrôle OCR. Deux auxiliaires et démonstration PASS, comptés séparément.")
        st.caption("S2 : 19 PASS initiaux et le seul scénario de disponibilité corrigé/rejoué PASS. Échecs historiques conservés.")
        st.write("Restauration et reconstruction : mêmes 1457 points texte et 184 visuels, identifiants et empreintes attendus.")
        st.caption("Phase1 livrée et validée par le propriétaire (CHG-0090). Phase2 ouverte ; sa livraison reste distincte.")
    st.caption("Démonstration sur un manuel Honeywell et ses vues de contrôle. Source et export vérifiés à chaque interaction. Les magasins et modèles ne sont pas démarrés par cette page.")


def main():
    st.markdown("""<style>
    .block-container {max-width: 1100px; padding-top: 2rem; padding-bottom: 3rem;}
    [data-testid="stSidebar"] .block-container {padding-top: 2rem;}
    </style>""", unsafe_allow_html=True)
    st.title("MaintiDoc")
    st.caption("Vos manuels, vos questions, des réponses sourcées.")
    importer()
    try:
        entries = documents()
        options = [d["sha256"] for d in entries]
        if st.session_state.get('explorer_selection_version') != 2:
            st.session_state['active_manual']=None
            st.session_state['explorer_selection_version']=2
        if st.session_state.get('active_manual') not in options:
            st.session_state['active_manual']=None
        st.caption('Recherche dans tous les index autorisés et prêts, sans document présélectionné.')
        assistant_panel(None)
        with st.expander('Documents disponibles et descriptions'):
            if st.button('Afficher les descriptions'):
                import assistant_service as app
                from maintidoc.assistant.corpus import open_sources
                sources,status=open_sources(app)
                for source in sources:
                    p=source['profile']
                    st.write(p['title'])
                    st.text(p['description'] or 'Description non disponible dans les premières pages.')
                    st.caption('Extrait documentaire, pages '+', '.join(map(str,p['description_pages']))+
                               ' ; aide à la recherche, pas une preuve de réponse.')
                if status['pending']:st.info('Certains documents ne sont pas encore indexés.')
        with st.expander("Consulter le document"):
            chosen = st.selectbox("Manuel à explorer", options,
                format_func=lambda sha: next(d.get("original_filename", d.get("label", Path(d["path"]).name)) for d in entries if d["sha256"] == sha),
                index=None,placeholder='Choisir un document uniquement pour le consulter',key="active_manual")
            if chosen is not None:
                document = next(d for d in entries if d['sha256']==chosen)
                job=processing_state(document)
                if not job or job.get('status')!='INDEXED':
                    st.info('Ce document ne possède pas encore un index prêt pour la recherche.')
                    if st.button('Réessayer la préparation du manuel'):prepare_manual(document)
                if st.checkbox("Afficher l’exploration détaillée", key="show_document_details"):
                    document_details(document)
    except (PresentationError, ManualImportError, IngestionError):
        st.error("Le corpus ou le document consulté ne peut pas être vérifié. Vérifie sa disponibilité puis réessaie.")


if __name__ == "__main__":
    main()

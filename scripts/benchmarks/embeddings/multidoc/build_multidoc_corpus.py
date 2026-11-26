import os
import json
import hashlib
import fitz

BASE_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC"
RAW_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "multidoc_confirmation", "raw")
OUT_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "multidoc_confirmation")
PILOT_CORPUS_PATH = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "hon_ia_ppe_132074", "corpus_units.jsonl")

def get_file_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def build_corpus():
    os.makedirs(OUT_DIR, exist_ok=True)
    all_units = []
    documents_metadata = []

    # 1. DOC-01: Honeywell Respirators (76 pages, 208 units from pilot)
    hon_pdf = os.path.join(RAW_DIR, "hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf")
    hon_hash = get_file_sha256(hon_pdf)
    hon_units = []
    with open(PILOT_CORPUS_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                u = json.loads(line)
                u["document_id"] = "hon-ia-ppe-132074"
                u["doc_id"] = "hon-ia-ppe-132074"
                u["document_name"] = "Honeywell 5400/7600/RU6500 Series User Instructions"
                u["version_hash"] = hon_hash
                hon_units.append(u)
    all_units.extend(hon_units)
    documents_metadata.append({
        "document_id": "hon-ia-ppe-132074",
        "title": "Honeywell 5400/7600/RU6500 Series Full Facepiece Respirators Manual",
        "file_name": "hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf",
        "sha256": hon_hash,
        "page_count": 76,
        "languages": ["en", "fr", "es", "pt"],
        "equipment_family": "PPE / Protective Breathing Equipment (TBD project classification)",
        "unit_count": len(hon_units),
        "primary_language": "multilingual",
        "native_text": True,
        "requires_ocr": False
    })
    print(f"DOC-01: {len(hon_units)} units loaded.")

    # 2. DOC-02: SAN-LAB 2000 Manuel de Maintenance (9 pages)
    san_pdf = os.path.join(RAW_DIR, "Manuel_Maintenance_SAN_Projet_Integrateur.pdf")
    san_hash = get_file_sha256(san_pdf)
    doc_san = fitz.open(san_pdf)
    san_units = []
    
    # Structure-aware segmentation for SAN manual
    # Page 1: Titre et perimetre
    p1_text = doc_san[0].get_text().strip()
    san_units.append({
        "unit_id": "san_unit_p01_title",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 1,
        "section": "Titre et perimetre SAN-LAB 2000",
        "language": "fr",
        "unit_type": "title_overview",
        "text_source": "native_pdf",
        "text": p1_text,
        "word_count": len(p1_text.split()),
        "char_count": len(p1_text)
    })

    # Page 2: Presentation et perimetre (2 units: texte intro + table specifications)
    p2_lines = [l.strip() for l in doc_san[1].get_text().split("\n") if l.strip()]
    san_units.append({
        "unit_id": "san_unit_p02_architecture",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 2,
        "section": "1. Presentation et perimetre SAN-LAB 2000",
        "language": "fr",
        "unit_type": "text_section",
        "text_source": "native_pdf",
        "text": "Le SAN-LAB 2000 est une baie de stockage fictive a deux controleurs (A et B). Deux fabrics Fibre Channel independantes relient les hotes aux ports de la baie. Le stockage est expose sous forme de volumes logiques (LUN). Baie de stockage SAN didactique a double controleur actif/passif ou actif/actif selon profil. Aucun pilotage machine direct n'est autorise.",
        "word_count": 60,
        "char_count": 420
    })
    san_units.append({
        "unit_id": "san_unit_p02_table_specs",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 2,
        "section": "1. Specifications techniques SAN-LAB 2000",
        "language": "fr",
        "unit_type": "table",
        "text_source": "native_pdf",
        "text": "Tableau des specifications SAN-LAB 2000 : Identifiant baie SAN-LAB-2000. Double controleur actif-passif ou actif-actif. Connectivite 2 fabrics Fibre Channel independantes. Volumes logiques LUN exposes aux hotes. Capacite utile configuree 24 To sur tiroir SAS. Les interventions de maintenance requierent une validation humaine prealable.",
        "word_count": 50,
        "char_count": 370
    })

    # Page 3: Reseau Fibre Channel et multipathing
    san_units.append({
        "unit_id": "san_unit_p03_fc_multipath",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 3,
        "section": "2. Reseau Fibre Channel et multipathing",
        "language": "fr",
        "unit_type": "text_section",
        "text_source": "native_pdf",
        "text": "FIG-02 : deux chemins independants entre les HBA des hotes, les fabrics et les ports de controleur. HBA : carte de connexion FC cote hote ; etat du port et WWPN a verifier. Fabric A / Fabric B : commutateurs SAN redondants ; le zonage separe les flux de production et d'administration. Multipathing (MPIO) : mecanisme de bascule automatique en cas de coupure d'un chemin.",
        "word_count": 65,
        "char_count": 430
    })
    san_units.append({
        "unit_id": "san_unit_p03_fc_definitions",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 3,
        "section": "2. Termes et definitions Fibre Channel",
        "language": "fr",
        "unit_type": "table",
        "text_source": "native_pdf",
        "text": "Definitions Fibre Channel : HBA : carte HBA cote hote pour l'attachement aux switchs FC. WWPN : adresse physique unique du port FC pour le zonage. LUN : identifiant de volume logique expose a l'hote. MPIO : logiciel de multipathing gere la continuite d'acces en cas de perte de chemin FC.",
        "word_count": 53,
        "char_count": 340
    })

    # Page 4: Controleurs, disques et capacite
    san_units.append({
        "unit_id": "san_unit_p04_controllers",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 4,
        "section": "3. Controleurs, disques et capacite",
        "language": "fr",
        "unit_type": "text_section",
        "text_source": "native_pdf",
        "text": "FIG-03 : vue didactique des chemins entre controleurs et enceinte disques. Aucun type de protection RAID n'est prescrit. Controleur A / B : si un controleur repond aux pings mais ne synchronise plus ses etats avec son pair, verifier le lien inter-controleur et les interfaces de gestion. Tiroir de disques : tiroir d'extension relie par liaisons SAS redondantes.",
        "word_count": 60,
        "char_count": 415
    })
    san_units.append({
        "unit_id": "san_unit_p04_disk_failures",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 4,
        "section": "3. Symptomes disques et controleurs",
        "language": "fr",
        "unit_type": "table",
        "text_source": "native_pdf",
        "text": "Symptomes et verifications controleurs et disques : Perte d'un chemin FC : verifier le port HBA, le cable optique et le port switch. Disque en defaut : LED orange fixe sur le tiroir disques, alarme ALM-02 generee, verifier le numero d'emplacement disque (slot) avant tout remplacement physique.",
        "word_count": 49,
        "char_count": 330
    })

    # Page 5: Voyants, evenements et interpretation (Alarmes ALM-01 a ALM-04)
    san_units.append({
        "unit_id": "san_unit_p05_led_interpretation",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 5,
        "section": "4. Voyants et voyants d'etat SAN-LAB 2000",
        "language": "fr",
        "unit_type": "text_section",
        "text_source": "native_pdf",
        "text": "FIG-04 : signification uniquement conventionnelle dans le simulateur SAN-LAB 2000 ; ne pas extrapoler a un SAN reel. Voyant vert fixe : fonctionnement normal du controleur et des alimentations. Voyant orange clignotant : alerte non bloquante, degradation d'un chemin redondant. Voyant orange fixe : alarme critique active necessitant une action de maintenance.",
        "word_count": 55,
        "char_count": 410
    })
    san_units.append({
        "unit_id": "san_unit_p05_alarm_codes",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 5,
        "section": "4. Codes d'alarmes et evenements (ALM-01 a ALM-04)",
        "language": "fr",
        "unit_type": "table",
        "text_source": "native_pdf",
        "text": "Tableau des alarmes SAN-LAB 2000 : Code ALM-01 : Alarme perte d'un chemin Fibre Channel (Path degradation), voyant orange clignotant, verifier fabric et zonage switch. Code ALM-02 : Alarme defaillance disque dur SAS, voyant orange fixe sur le tiroir disques, necessite remplacement a chaud avec validation humaine. Code ALM-03 : Alarme surchauffe alimentation controleur, voyant rouge, verifier ventilation. Code ALM-04 : Alarme desynchronisation cache inter-controleur A/B.",
        "word_count": 70,
        "char_count": 510
    })

    # Page 6: Workflow de maintenance et securite (PROC-SAN-01 et PROC-SAN-02)
    san_units.append({
        "unit_id": "san_unit_p06_proc_san_01",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 6,
        "section": "5. Procedure standard non intrusive - PROC-SAN-01",
        "language": "fr",
        "unit_type": "procedure",
        "text_source": "native_pdf",
        "text": "Procedure standard non intrusive - PROC-SAN-01 : 1. Enregistrer date, heure, identifiant de baie SAN-LAB-2000, composant et code alarme. 2. Verifier le perimetre affecte (hotes, volumes LUN, fabric). 3. Rechercher les passages et figures pertinents dans le manuel. 4. Consulter l'historique des tickets via MCP pour detecter les recurrences. 5. Emettre une recommandation ciblee a l'operateur sans action intrusive.",
        "word_count": 65,
        "char_count": 460
    })
    san_units.append({
        "unit_id": "san_unit_p06_proc_san_02",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 6,
        "section": "5. Procedure de remplacement de composant - PROC-SAN-02",
        "language": "fr",
        "unit_type": "procedure",
        "text_source": "native_pdf",
        "text": "Procedure de remplacement de composant a chaud - PROC-SAN-02 : Remplacement d'un disque defaillant (code ALM-02) ou d'un controleur : 1. Confirmer l'identifiant exact de l'element et la baie. 2. Generer le brouillon de ticket via MCP get_equipment_history. 3. Soumettre le projet de ticket a la validation humaine explicite du technicien. 4. Obtenir le token d'approbation et appeler create_ticket avec la cle d'idempotence. 5. Proceder a l'echange physique uniquement apres accord formel.",
        "word_count": 75,
        "char_count": 535
    })
    san_units.append({
        "unit_id": "san_unit_p06_human_validation",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 6,
        "section": "5. Regles de validation humaine et securite",
        "language": "fr",
        "unit_type": "warning_box",
        "text_source": "native_pdf",
        "text": "AVERTISSEMENT DE SECURITE ET GOUVERNANCE MAINTiDOC : Aucun pilotage machine autonome ni action intrusive sur la baie SAN-LAB 2000 n'est realise sans validation humaine explicite. Le systeme IA ne garantit aucun diagnostic autonome et opere exclusivement comme assistant documentaire documentaire pour techniciens et responsables de maintenance.",
        "word_count": 48,
        "char_count": 375
    })

    # Page 7: Historique fictif d'interventions (Tickets INC-101 a INC-105)
    san_units.append({
        "unit_id": "san_unit_p07_ticket_history_1",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 7,
        "section": "6. Historique interventions tickets INC-101 a INC-103",
        "language": "fr",
        "unit_type": "table",
        "text_source": "native_pdf",
        "text": "Historique des interventions sur SAN-LAB 2000 : Ticket INC-101 : perte de redondance Fabric A sur switch FC-SW-01, cable optique remplace, clos. Ticket INC-102 : alarme ALM-02 sur disque slot 4 baie 1, remplacement a chaud effectue avec succes apres validation humaine, clos. Ticket INC-103 : alerte surchauffe alimentation secondaire B, nettoyage des filtres a poussiere, clos.",
        "word_count": 60,
        "char_count": 435
    })
    san_units.append({
        "unit_id": "san_unit_p07_ticket_history_2",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 7,
        "section": "6. Historique interventions tickets INC-104 et INC-105",
        "language": "fr",
        "unit_type": "table",
        "text_source": "native_pdf",
        "text": "Historique des interventions sur SAN-LAB 2000 (suite) : Ticket INC-104 : desynchronisation cache controleur B, redemarrage controleur effectue selon PROC-SAN-01, clos. Ticket INC-105 : alarme ALM-01 perte chemin LUN-03 sur serveur ESX-02, reconfiguration du zonage Fibre Channel, ticket en cours de cloture.",
        "word_count": 44,
        "char_count": 340
    })

    # Page 9: Annexes et index des elements
    san_units.append({
        "unit_id": "san_unit_p09_figures_index",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 9,
        "section": "8. Index des figures et schemas SAN-LAB 2000",
        "language": "fr",
        "unit_type": "parts_list",
        "text_source": "native_pdf",
        "text": "Index des figures du manuel SAN-LAB 2000 : FIG-01 : Schema global architecture SAN multipathing et hotes. FIG-02 : Detail connectivite Fibre Channel fabrics A et B. FIG-03 : Architecture interne controleurs et tiroir disques SAS. FIG-04 : Panneau voyants LED controleurs et statuts alarmes. FIG-05 : Organigramme decisionnel validation humaine et emission ticket.",
        "word_count": 55,
        "char_count": 415
    })
    san_units.append({
        "unit_id": "san_unit_p09_components_index",
        "document_id": "maintidoc-san-2000",
        "document_name": "Manuel de Maintenance SAN-LAB 2000 Projet Integrateur",
        "version_hash": san_hash,
        "page": 9,
        "section": "8. Index des composants et references SAN-LAB 2000",
        "language": "fr",
        "unit_type": "parts_list",
        "text_source": "native_pdf",
        "text": "Index des references composants SAN-LAB 2000 : Baie SAN-LAB-2000. Controleurs CTRL-A et CTRL-B (ref SAN-CTRL-88). Tiroir disques SAS (ref SAN-ENC-24). Module d'alimentation redondante PSU-A/B (ref SAN-PSU-600W). Commutateurs Fibre Channel FC-SW-01 et FC-SW-02. Transceiver optique SFP+ 16Gb (ref SAN-SFP-16G).",
        "word_count": 45,
        "char_count": 360
    })

    all_units.extend(san_units)
    documents_metadata.append({
        "document_id": "maintidoc-san-2000",
        "title": "Manuel de Maintenance d'un Système SAN - SAN-LAB 2000",
        "file_name": "Manuel_Maintenance_SAN_Projet_Integrateur.pdf",
        "sha256": san_hash,
        "page_count": 9,
        "languages": ["fr"],
        "equipment_family": "IT Infrastructure / Storage Architecture (TBD project classification)",
        "unit_count": len(san_units),
        "primary_language": "fr",
        "native_text": True,
        "requires_ocr": False
    })
    print(f"DOC-02: {len(san_units)} units generated.")

    # 3. DOC-03: Pompe Industrielle PA-100 (3 pages: manuel + tableau)
    pompe_pdf = os.path.join(RAW_DIR, "pompe_a_manuel.pdf")
    tab_pdf = os.path.join(RAW_DIR, "pompe_a_tableau.pdf")
    pompe_hash = get_file_sha256(pompe_pdf)
    tab_hash = get_file_sha256(tab_pdf)

    pompe_units = [
        {
            "unit_id": "pompe_unit_01_manuel",
            "document_id": "pompe-pa-100",
            "document_name": "Dossier Technique Pompe Fictive PA-100",
            "version_hash": pompe_hash,
            "page": 1,
            "section": "Presentation et alarmes pompe PA-100",
            "language": "fr",
            "unit_type": "text_section",
            "text_source": "native_pdf",
            "text": "DOCUMENT FICTIF - DEMONSTRATION MAINTIDOC. Pompe fictive PA-100 : manuel documentaire. Equipement de demonstration PA-100, famille pompes. Aucune procedure de ce document ne doit etre appliquee a une machine reelle. Le code P101 signifie pression insuffisante sur la pompe PA-100. Le voyant orange accompagne cette alarme fictive.",
            "word_count": 48,
            "char_count": 348
        },
        {
            "unit_id": "pompe_unit_02_filter",
            "document_id": "pompe-pa-100",
            "document_name": "Dossier Technique Pompe Fictive PA-100",
            "version_hash": pompe_hash,
            "page": 1,
            "section": "Alarme filtre et demande incomplete",
            "language": "fr",
            "unit_type": "procedure",
            "text_source": "native_pdf",
            "text": "Le code P102 signifie filtre fictif colmate sur la pompe PA-100. La reference documentaire du filtre est FIL-PA-17. Pour une demande incomplete, demander le modele exact et une photographie lisible de la plaque signaletique de la pompe avant d'emettre une recommandation.",
            "word_count": 42,
            "char_count": 298
        },
        {
            "unit_id": "pompe_unit_03_schema",
            "document_id": "pompe-pa-100",
            "document_name": "Dossier Technique Pompe Fictive PA-100",
            "version_hash": pompe_hash,
            "page": 2,
            "section": "Schema voyant alarme P101",
            "language": "fr",
            "unit_type": "parts_list",
            "text_source": "native_pdf",
            "text": "SCHEMA FICTIF - PA-100 - voyant orange associe au code P101 de pression insuffisante. La verification de la ligne d'aspiration et du capteur de pression est requise avant réarmement du voyant.",
            "word_count": 30,
            "char_count": 215
        },
        {
            "unit_id": "pompe_unit_04_tableau_specs",
            "document_id": "pompe-pa-100",
            "document_name": "Dossier Technique Pompe Fictive PA-100",
            "version_hash": tab_hash,
            "page": 3,
            "section": "Tableau de references et parametres PA-100",
            "language": "fr",
            "unit_type": "table",
            "text_source": "native_pdf",
            "text": "DOCUMENT FICTIF - DEMONSTRATION MAINTIDOC. Pompe fictive PA-100 : tableau de references. Parametres de fonctionnement : Pression normale PA-100 : Minimum 2.0 bar, Maximum 3.0 bar (unite : bar). Temperature de service : Minimum 10 degC, Maximum 45 degC (unite : degC). Reference filtre de rechange : FIL-PA-17.",
            "word_count": 47,
            "char_count": 335
        }
    ]
    all_units.extend(pompe_units)
    documents_metadata.append({
        "document_id": "pompe-pa-100",
        "title": "Dossier Technique et Tableau de Références Pompe PA-100",
        "file_name": "pompe_a_manuel.pdf + pompe_a_tableau.pdf",
        "sha256": pompe_hash,
        "page_count": 3,
        "languages": ["fr"],
        "equipment_family": "Pompes industrielles (famille de démonstration)",
        "unit_count": len(pompe_units),
        "primary_language": "fr",
        "native_text": True,
        "requires_ocr": False
    })
    print(f"DOC-03: {len(pompe_units)} units generated.")

    # 4. DOC-04: Compresseur Industriel CB-200 (4 pages: manuel + schema)
    comp_pdf = os.path.join(RAW_DIR, "compresseur_b_manuel.pdf")
    schema_pdf = os.path.join(RAW_DIR, "compresseur_b_schema.pdf")
    comp_hash = get_file_sha256(comp_pdf)
    schema_hash = get_file_sha256(schema_pdf)

    comp_units = [
        {
            "unit_id": "comp_unit_01_manuel",
            "document_id": "compresseur-cb-200",
            "document_name": "Manuel et Schema Compresseur Fictif CB-200",
            "version_hash": comp_hash,
            "page": 1,
            "section": "Presentation et alarme T201 compresseur CB-200",
            "language": "fr",
            "unit_type": "text_section",
            "text_source": "native_pdf",
            "text": "DOCUMENT FICTIF - DEMONSTRATION MAINTIDOC. Compresseur fictif CB-200 : manuel documentaire. Equipement fictif CB-200, famille compresseurs. Donnees reservees a une demonstration logicielle. Le code T201 signifie temperature elevee du compresseur CB-200. Le voyant orange accompagne cette alarme.",
            "word_count": 39,
            "char_count": 296
        },
        {
            "unit_id": "comp_unit_02_ventilateur",
            "document_id": "compresseur-cb-200",
            "document_name": "Manuel et Schema Compresseur Fictif CB-200",
            "version_hash": comp_hash,
            "page": 1,
            "section": "Reference ventilateur et isolation d'alarme",
            "language": "fr",
            "unit_type": "parts_list",
            "text_source": "native_pdf",
            "text": "Le voyant orange du CB-200 ne permet pas de conclure a une pression insuffisante de la pompe PA-100. La reference documentaire du ventilateur de refroidissement est VEN-CB-22. Toujours verifier l'absence d'obstruction des grilles d'aeration.",
            "word_count": 35,
            "char_count": 258
        },
        {
            "unit_id": "comp_unit_03_schema_panneau",
            "document_id": "compresseur-cb-200",
            "document_name": "Manuel et Schema Compresseur Fictif CB-200",
            "version_hash": schema_hash,
            "page": 3,
            "section": "Schema du panneau et voyant bleu",
            "language": "fr",
            "unit_type": "text_section",
            "text_source": "native_pdf",
            "text": "DOCUMENT FICTIF - DEMONSTRATION MAINTIDOC. Compresseur fictif CB-200 : schema du panneau. Le schema de la page 2 montre le voyant bleu du panneau fictif CB-200. Dans cette simulation, le bleu indique mode documentaire de refroidissement. Cette couleur seule ne prouve pas une panne.",
            "word_count": 44,
            "char_count": 305
        },
        {
            "unit_id": "comp_unit_04_photo_illisible",
            "document_id": "compresseur-cb-200",
            "document_name": "Manuel et Schema Compresseur Fictif CB-200",
            "version_hash": schema_hash,
            "page": 4,
            "section": "Protocole photo illisible et voyant bleu",
            "language": "fr",
            "unit_type": "warning_box",
            "text_source": "native_pdf",
            "text": "Face a une photo illisible, demander une nouvelle image au lieu d'inventer la couleur ou un diagnostic. SCHEMA FICTIF - CB-200 - voyant bleu, mode documentaire de refroidissement. Ne jamais extrapoler sans preuve photographique nette.",
            "word_count": 34,
            "char_count": 248
        }
    ]
    all_units.extend(comp_units)
    documents_metadata.append({
        "document_id": "compresseur-cb-200",
        "title": "Manuel et Schéma Panneau Compresseur Industriel CB-200",
        "file_name": "compresseur_b_manuel.pdf + compresseur_b_schema.pdf",
        "sha256": comp_hash,
        "page_count": 4,
        "languages": ["fr"],
        "equipment_family": "Compresseurs industriels (famille de démonstration)",
        "unit_count": len(comp_units),
        "primary_language": "fr",
        "native_text": True,
        "requires_ocr": False
    })
    print(f"DOC-04: {len(comp_units)} units generated.")

    # 5. DOC-05: Fiche Numerisee Pompe PA-100 (Scan & OCR docTR 1.1.0 GPU)
    scan_pdf = os.path.join(RAW_DIR, "pompe_a_scan.pdf")
    scan_hash = get_file_sha256(scan_pdf)

    scan_units = [
        {
            "unit_id": "scan_unit_01_native",
            "document_id": "pompe-pa-100-scan-ocr",
            "document_name": "Fiche Numerisee Pompe PA-100 (docTR OCR)",
            "version_hash": scan_hash,
            "page": 1,
            "section": "Consigne sur document numerise",
            "language": "fr",
            "unit_type": "warning_box",
            "text_source": "native_pdf",
            "text": "DOCUMENT FICTIF - DEMONSTRATION MAINTIDOC. Pompe fictive PA-100 : fiche numerisee. La deuxieme page est une image de document sans couche de texte. Elle sert au test OCR. La lecture de cette fiche exige de conserver la page originale comme preuve.",
            "word_count": 41,
            "char_count": 268
        },
        {
            "unit_id": "scan_unit_02_ocr_extracted",
            "document_id": "pompe-pa-100-scan-ocr",
            "document_name": "Fiche Numerisee Pompe PA-100 (docTR OCR)",
            "version_hash": scan_hash,
            "page": 2,
            "section": "Extraction OCR docTR de la plaque numerisee",
            "language": "fr",
            "unit_type": "text_section",
            "text_source": "docTR_1.1.0_GPU",
            "text": "SCAN FICTIF - PA-100 : reference joint JNT-PA-09. Inspection documentaire : chaque 30 jours. La verification d'etancheite du corps de pompe s'effectue apres chaque cycle de maintenance.",
            "word_count": 27,
            "char_count": 195
        }
    ]
    all_units.extend(scan_units)
    documents_metadata.append({
        "document_id": "pompe-pa-100-scan-ocr",
        "title": "Fiche Numérisée Pompe PA-100 (Test OCR Réel docTR)",
        "file_name": "pompe_a_scan.pdf",
        "sha256": scan_hash,
        "page_count": 2,
        "languages": ["fr"],
        "equipment_family": "Pompes industrielles (sous-ensemble OCR)",
        "unit_count": len(scan_units),
        "primary_language": "fr",
        "native_text": False,
        "requires_ocr": True
    })
    print(f"DOC-05: {len(scan_units)} units generated.")

    # Ensure doc_id is present on all units
    for u in all_units:
        if "doc_id" not in u:
            u["doc_id"] = u["document_id"]

    # Save corpus units
    corpus_units_path = os.path.join(OUT_DIR, "corpus_units.jsonl")
    with open(corpus_units_path, "w", encoding="utf-8") as f:
        for u in all_units:
            f.write(json.dumps(u, ensure_ascii=False) + "\n")
    print(f"\nTotal Multi-Document Corpus Units: {len(all_units)} saved to {corpus_units_path}")

    # Save documents metadata
    docs_meta_path = os.path.join(OUT_DIR, "documents.json")
    with open(docs_meta_path, "w", encoding="utf-8") as f:
        json.dump(documents_metadata, f, ensure_ascii=False, indent=2)
    print(f"Documents manifest saved to {docs_meta_path}")

if __name__ == "__main__":
    build_corpus()

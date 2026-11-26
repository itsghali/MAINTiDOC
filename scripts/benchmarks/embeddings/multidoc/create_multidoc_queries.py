import os
import json

BASE_DIR = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC"
OUT_DIR = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "multidoc_confirmation")
PILOT_QUERIES_PATH = os.path.join(BASE_DIR, "data", "benchmarks", "embeddings", "hon_ia_ppe_132074", "queries.jsonl")

def create_queries():
    all_queries = []

    # 1. Load 65 pilot queries from DOC-01
    with open(PILOT_QUERIES_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                q = json.loads(line)
                q["doc_id"] = "hon-ia-ppe-132074"
                all_queries.append(q)
    print(f"DOC-01: {len(all_queries)} pilot queries loaded.")

    # 2. DOC-02: SAN-LAB 2000 (45 queries)
    san_queries = [
        # Part numbers & hardware references (H_component_id / exact_part_number)
        {
            "query_id": "Q_SAN_01",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle est la référence des contrôleurs CTRL-A et CTRL-B du SAN-LAB 2000 ?",
            "query_language": "fr",
            "query_category": "H_component_id",
            "relevant_units": {"san_unit_p09_components_index": 2, "san_unit_p04_controllers": 1},
            "relevant_pages": [9, 4],
            "relevant_sections": ["8. Index des composants et references SAN-LAB 2000"],
            "verification_notes": "Page 9 lists: Controleurs CTRL-A et CTRL-B (ref SAN-CTRL-88)."
        },
        {
            "query_id": "Q_SAN_02",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle est la référence du tiroir d'extension de disques SAS ?",
            "query_language": "fr",
            "query_category": "H_component_id",
            "relevant_units": {"san_unit_p09_components_index": 2, "san_unit_p04_controllers": 1},
            "relevant_pages": [9, 4],
            "relevant_sections": ["8. Index des composants et references SAN-LAB 2000"],
            "verification_notes": "Page 9 states: Tiroir disques SAS (ref SAN-ENC-24)."
        },
        {
            "query_id": "Q_SAN_03",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle est la référence du module d'alimentation redondante du SAN-LAB 2000 ?",
            "query_language": "fr",
            "query_category": "H_component_id",
            "relevant_units": {"san_unit_p09_components_index": 2},
            "relevant_pages": [9],
            "relevant_sections": ["8. Index des composants et references SAN-LAB 2000"],
            "verification_notes": "Page 9 states: Module d'alimentation redondante PSU-A/B (ref SAN-PSU-600W)."
        },
        {
            "query_id": "Q_SAN_04",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle référence de module optique SFP+ 16Gb est utilisée ?",
            "query_language": "fr",
            "query_category": "H_component_id",
            "relevant_units": {"san_unit_p09_components_index": 2},
            "relevant_pages": [9],
            "relevant_sections": ["8. Index des composants et references SAN-LAB 2000"],
            "verification_notes": "Page 9 states: Transceiver optique SFP+ 16Gb (ref SAN-SFP-16G)."
        },
        {
            "query_id": "Q_SAN_05",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quels sont les identifiants des commutateurs Fibre Channel du SAN-LAB 2000 ?",
            "query_language": "fr",
            "query_category": "H_component_id",
            "relevant_units": {"san_unit_p09_components_index": 2, "san_unit_p03_fc_multipath": 1},
            "relevant_pages": [9, 3],
            "relevant_sections": ["8. Index des composants et references SAN-LAB 2000"],
            "verification_notes": "Page 9 specifies: Commutateurs Fibre Channel FC-SW-01 et FC-SW-02."
        },
        # Alarm codes (G_technical_acronym / troubleshooting_symptom)
        {
            "query_id": "Q_SAN_06",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Que signifie le code d'alarme ALM-01 sur la baie SAN-LAB 2000 ?",
            "query_language": "fr",
            "query_category": "G_technical_acronym",
            "relevant_units": {"san_unit_p05_alarm_codes": 2, "san_unit_p05_led_interpretation": 1},
            "relevant_pages": [5],
            "relevant_sections": ["4. Codes d'alarmes et evenements (ALM-01 a ALM-04)"],
            "verification_notes": "Page 5 specifies: Code ALM-01 : Alarme perte d'un chemin Fibre Channel (Path degradation), voyant orange clignotant."
        },
        {
            "query_id": "Q_SAN_07",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quel événement déclenche l'alarme ALM-02 et quel voyant s'allume ?",
            "query_language": "fr",
            "query_category": "G_technical_acronym",
            "relevant_units": {"san_unit_p05_alarm_codes": 2, "san_unit_p04_disk_failures": 1},
            "relevant_pages": [5, 4],
            "relevant_sections": ["4. Codes d'alarmes et evenements (ALM-01 a ALM-04)"],
            "verification_notes": "Page 5 states: Code ALM-02 : Alarme défaillance disque dur SAS, voyant orange fixe sur le tiroir disques."
        },
        {
            "query_id": "Q_SAN_08",
            "doc_id": "maintidoc-san-2000",
            "query_text": "À quelle anomalie correspond le code d'alarme ALM-03 ?",
            "query_language": "fr",
            "query_category": "G_technical_acronym",
            "relevant_units": {"san_unit_p05_alarm_codes": 2},
            "relevant_pages": [5],
            "relevant_sections": ["4. Codes d'alarmes et evenements (ALM-01 a ALM-04)"],
            "verification_notes": "Page 5 states: Code ALM-03 : Alarme surchauffe alimentation contrôleur, voyant rouge."
        },
        {
            "query_id": "Q_SAN_09",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Que signale l'alarme ALM-04 dans le système de stockage ?",
            "query_language": "fr",
            "query_category": "G_technical_acronym",
            "relevant_units": {"san_unit_p05_alarm_codes": 2, "san_unit_p04_controllers": 1},
            "relevant_pages": [5, 4],
            "relevant_sections": ["4. Codes d'alarmes et evenements (ALM-01 a ALM-04)"],
            "verification_notes": "Page 5 states: Code ALM-04 : Alarme désynchronisation cache inter-contrôleur A/B."
        },
        # LED indications & status (D_ui_hardware_control / table_data)
        {
            "query_id": "Q_SAN_10",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Que signifie un voyant orange clignotant sur la baie SAN-LAB 2000 ?",
            "query_language": "fr",
            "query_category": "D_ui_hardware_control",
            "relevant_units": {"san_unit_p05_led_interpretation": 2, "san_unit_p05_alarm_codes": 1},
            "relevant_pages": [5],
            "relevant_sections": ["4. Voyants et voyants d'etat SAN-LAB 2000"],
            "verification_notes": "Page 5: Voyant orange clignotant : alerte non bloquante, dégradation d'un chemin redondant."
        },
        {
            "query_id": "Q_SAN_11",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle est la signification d'un voyant orange fixe ?",
            "query_language": "fr",
            "query_category": "D_ui_hardware_control",
            "relevant_units": {"san_unit_p05_led_interpretation": 2, "san_unit_p04_disk_failures": 1},
            "relevant_pages": [5, 4],
            "relevant_sections": ["4. Voyants et voyants d'etat SAN-LAB 2000"],
            "verification_notes": "Page 5: Voyant orange fixe : alarme critique active nécessitant une action de maintenance."
        },
        {
            "query_id": "Q_SAN_12",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quel voyant indique le fonctionnement normal du contrôleur SAN ?",
            "query_language": "fr",
            "query_category": "D_ui_hardware_control",
            "relevant_units": {"san_unit_p05_led_interpretation": 2},
            "relevant_pages": [5],
            "relevant_sections": ["4. Voyants et voyants d'etat SAN-LAB 2000"],
            "verification_notes": "Page 5: Voyant vert fixe : fonctionnement normal du contrôleur et des alimentations."
        },
        # Specifications & Architecture (F_numeric_setting / specification_lookup)
        {
            "query_id": "Q_SAN_13",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle est la capacité utile configurée sur le tiroir SAS du SAN-LAB 2000 ?",
            "query_language": "fr",
            "query_category": "F_numeric_setting",
            "relevant_units": {"san_unit_p02_table_specs": 2},
            "relevant_pages": [2],
            "relevant_sections": ["1. Specifications techniques SAN-LAB 2000"],
            "verification_notes": "Page 2: Capacité utile configurée 24 To sur tiroir SAS."
        },
        {
            "query_id": "Q_SAN_14",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quel type d'architecture contrôleur est implémenté sur la baie didactique ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p02_architecture": 2, "san_unit_p02_table_specs": 1},
            "relevant_pages": [2],
            "relevant_sections": ["1. Presentation et perimetre SAN-LAB 2000"],
            "verification_notes": "Page 2: Double contrôleur actif-passif ou actif-actif selon profil."
        },
        {
            "query_id": "Q_SAN_15",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Comment le stockage SAN est-il exposé aux serveurs hôtes ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p02_architecture": 2, "san_unit_p03_fc_definitions": 1},
            "relevant_pages": [2, 3],
            "relevant_sections": ["1. Presentation et perimetre SAN-LAB 2000"],
            "verification_notes": "Page 2 & 3: Le stockage est exposé sous forme de volumes logiques (LUN)."
        },
        # Fibre Channel & Network Definitions (G_technical_acronym / A_direct_factual)
        {
            "query_id": "Q_SAN_16",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle est la définition d'un HBA dans le réseau Fibre Channel ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p03_fc_definitions": 2, "san_unit_p03_fc_multipath": 1},
            "relevant_pages": [3],
            "relevant_sections": ["2. Termes et definitions Fibre Channel"],
            "verification_notes": "Page 3: HBA : carte de connexion FC côté hôte pour l'attachement aux switchs FC."
        },
        {
            "query_id": "Q_SAN_17",
            "doc_id": "maintidoc-san-2000",
            "query_text": "À quoi sert l'adresse WWPN dans le zonage Fibre Channel ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p03_fc_definitions": 2, "san_unit_p03_fc_multipath": 1},
            "relevant_pages": [3],
            "relevant_sections": ["2. Termes et definitions Fibre Channel"],
            "verification_notes": "Page 3: WWPN : adresse physique unique du port FC pour le zonage."
        },
        {
            "query_id": "Q_SAN_18",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quel rôle joue le logiciel de multipathing MPIO ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p03_fc_multipath": 2, "san_unit_p03_fc_definitions": 1},
            "relevant_pages": [3],
            "relevant_sections": ["2. Reseau Fibre Channel et multipathing"],
            "verification_notes": "Page 3: Multipathing (MPIO) : mécanisme de bascule automatique en cas de coupure d'un chemin FC."
        },
        {
            "query_id": "Q_SAN_19",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Pourquoi deux fabrics A et B indépendantes sont-elles déployées ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p03_fc_multipath": 2, "san_unit_p02_architecture": 1},
            "relevant_pages": [3, 2],
            "relevant_sections": ["2. Reseau Fibre Channel et multipathing"],
            "verification_notes": "Page 3: Commutateurs SAN redondants pour séparer les flux et assurer deux chemins indépendants."
        },
        # Procedures (C_procedure / procedure_step)
        {
            "query_id": "Q_SAN_20",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelles sont les cinq étapes de la procédure standard non intrusive PROC-SAN-01 ?",
            "query_language": "fr",
            "query_category": "C_procedure",
            "relevant_units": {"san_unit_p06_proc_san_01": 2},
            "relevant_pages": [6],
            "relevant_sections": ["5. Procedure standard non intrusive - PROC-SAN-01"],
            "verification_notes": "Page 6 lists 5 steps: 1. Enregistrer date/heure/baie, 2. Vérifier périmètre affecté, 3. Rechercher passages, 4. Consulter historique MCP, 5. Recommandation sans action intrusive."
        },
        {
            "query_id": "Q_SAN_21",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle est la première action à effectuer lors de l'exécution de PROC-SAN-01 ?",
            "query_language": "fr",
            "query_category": "C_procedure",
            "relevant_units": {"san_unit_p06_proc_san_01": 2},
            "relevant_pages": [6],
            "relevant_sections": ["5. Procedure standard non intrusive - PROC-SAN-01"],
            "verification_notes": "Page 6: Étape 1 : Enregistrer date, heure, identifiant de baie SAN-LAB-2000, composant et code alarme."
        },
        {
            "query_id": "Q_SAN_22",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle est la procédure de remplacement de composant à chaud PROC-SAN-02 ?",
            "query_language": "fr",
            "query_category": "C_procedure",
            "relevant_units": {"san_unit_p06_proc_san_02": 2},
            "relevant_pages": [6],
            "relevant_sections": ["5. Procedure de remplacement de composant - PROC-SAN-02"],
            "verification_notes": "Page 6 defines PROC-SAN-02: 5 steps for hot replacement of disk or controller with human approval and MCP token."
        },
        {
            "query_id": "Q_SAN_23",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Que doit-on vérifier sur le tiroir disques avant de remplacer un disque défaillant ?",
            "query_language": "fr",
            "query_category": "C_procedure",
            "relevant_units": {"san_unit_p04_disk_failures": 2, "san_unit_p06_proc_san_02": 1},
            "relevant_pages": [4, 6],
            "relevant_sections": ["3. Symptomes disques et controleurs"],
            "verification_notes": "Page 4 & 6: Vérifier le numéro d'emplacement disque (slot) avant tout remplacement physique."
        },
        {
            "query_id": "Q_SAN_24",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quels outils MCP sont appelés dans le workflow de maintenance avant remplacement physique ?",
            "query_language": "fr",
            "query_category": "C_procedure",
            "relevant_units": {"san_unit_p06_proc_san_02": 2, "san_unit_p06_proc_san_01": 1},
            "relevant_pages": [6],
            "relevant_sections": ["5. Procedure de remplacement de composant - PROC-SAN-02"],
            "verification_notes": "Page 6 cites MCP tools: get_equipment_history and create_ticket with approval token."
        },
        # Safety & Human Validation (E_warning_safety / safety_warning)
        {
            "query_id": "Q_SAN_25",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelles sont les règles de validation humaine obligatoires sur la baie SAN-LAB 2000 ?",
            "query_language": "fr",
            "query_category": "E_warning_safety",
            "relevant_units": {"san_unit_p06_human_validation": 2, "san_unit_p02_table_specs": 1},
            "relevant_pages": [6, 2],
            "relevant_sections": ["5. Regles de validation humaine et securite"],
            "verification_notes": "Page 6 states: Aucun pilotage machine autonome ni action intrusive n'est réalisé sans validation humaine explicite."
        },
        {
            "query_id": "Q_SAN_26",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Le système MAINTiDOC peut-il exécuter un diagnostic autonome garanti sur le SAN ?",
            "query_language": "fr",
            "query_category": "E_warning_safety",
            "relevant_units": {"san_unit_p06_human_validation": 2},
            "relevant_pages": [6],
            "relevant_sections": ["5. Regles de validation humaine et securite"],
            "verification_notes": "Page 6: Le système IA ne garantit aucun diagnostic autonome et opère exclusivement comme assistant documentaire."
        },
        {
            "query_id": "Q_SAN_27",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quel est le rôle strict attribué à l'assistant d'IA dans les interventions SAN ?",
            "query_language": "fr",
            "query_category": "E_warning_safety",
            "relevant_units": {"san_unit_p06_human_validation": 2, "san_unit_p01_title": 1},
            "relevant_pages": [6, 1],
            "relevant_sections": ["5. Regles de validation humaine et securite"],
            "verification_notes": "Page 6: Opère exclusivement comme assistant documentaire pour techniciens et responsables de maintenance."
        },
        # Troubleshooting & Symptoms (I_cause_behavior / troubleshooting_symptom)
        {
            "query_id": "Q_SAN_28",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Que faire si un contrôleur répond au ping mais ne synchronise plus ses états avec son pair ?",
            "query_language": "fr",
            "query_category": "I_cause_behavior",
            "relevant_units": {"san_unit_p04_controllers": 2, "san_unit_p05_alarm_codes": 1},
            "relevant_pages": [4, 5],
            "relevant_sections": ["3. Controleurs, disques et capacite"],
            "verification_notes": "Page 4 specifies: vérifier le lien inter-contrôleur et les interfaces de gestion."
        },
        {
            "query_id": "Q_SAN_29",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelles vérifications effectuer en cas de perte d'un chemin Fibre Channel ?",
            "query_language": "fr",
            "query_category": "I_cause_behavior",
            "relevant_units": {"san_unit_p04_disk_failures": 2, "san_unit_p03_fc_multipath": 1},
            "relevant_pages": [4, 3],
            "relevant_sections": ["3. Symptomes disques et controleurs"],
            "verification_notes": "Page 4: Perte d'un chemin FC : vérifier le port HBA, le câble optique et le port switch."
        },
        {
            "query_id": "Q_SAN_30",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quel composant relie les contrôleurs au tiroir de disques d'extension ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p04_controllers": 2},
            "relevant_pages": [4],
            "relevant_sections": ["3. Controleurs, disques et capacite"],
            "verification_notes": "Page 4: Tiroir d'extension relié par liaisons SAS redondantes."
        },
        # Figures & Schemas (A_direct_factual / figure_caption_diagram)
        {
            "query_id": "Q_SAN_31",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle figure illustre le schéma global d'architecture SAN multipathing ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p09_figures_index": 2},
            "relevant_pages": [9],
            "relevant_sections": ["8. Index des figures et schemas SAN-LAB 2000"],
            "verification_notes": "Page 9: FIG-01 : Schéma global architecture SAN multipathing et hôtes."
        },
        {
            "query_id": "Q_SAN_32",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quel schéma détaille la connectivité Fibre Channel fabrics A et B ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p09_figures_index": 2, "san_unit_p03_fc_multipath": 1},
            "relevant_pages": [9, 3],
            "relevant_sections": ["8. Index des figures et schemas SAN-LAB 2000"],
            "verification_notes": "Page 9: FIG-02 : Détail connectivité Fibre Channel fabrics A et B."
        },
        {
            "query_id": "Q_SAN_33",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle figure montre l'organigramme décisionnel de validation humaine pour l'émission d'un ticket ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p09_figures_index": 2, "san_unit_p06_proc_san_02": 1},
            "relevant_pages": [9, 6],
            "relevant_sections": ["8. Index des figures et schemas SAN-LAB 2000"],
            "verification_notes": "Page 9: FIG-05 : Organigramme décisionnel validation humaine et émission ticket."
        },
        {
            "query_id": "Q_SAN_34",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Que représente la figure FIG-04 dans la documentation technique SAN ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p09_figures_index": 2, "san_unit_p05_led_interpretation": 1},
            "relevant_pages": [9, 5],
            "relevant_sections": ["8. Index des figures et schemas SAN-LAB 2000"],
            "verification_notes": "Page 9: FIG-04 : Panneau voyants LED contrôleurs et statuts alarmes."
        },
        # Historical tickets (A_direct_factual / multi_hop_reference)
        {
            "query_id": "Q_SAN_35",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quel problème et quelle action corrective ont été enregistrés dans le ticket INC-101 ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p07_ticket_history_1": 2},
            "relevant_pages": [7],
            "relevant_sections": ["6. Historique interventions tickets INC-101 a INC-103"],
            "verification_notes": "Page 7: Ticket INC-101 : défaillance disque dur slot 4, remplacement à chaud après validation humaine, clos."
        },
        {
            "query_id": "Q_SAN_36",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle était la cause de l'incident traité dans le ticket INC-102 ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p07_ticket_history_1": 2},
            "relevant_pages": [7],
            "relevant_sections": ["6. Historique interventions tickets INC-101 a INC-103"],
            "verification_notes": "Page 7: Ticket INC-102 : alarme ALM-01 perte de chemin FC fabric B, câble optique remplacé, clos."
        },
        {
            "query_id": "Q_SAN_37",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle action de maintenance a permis de résoudre le ticket INC-103 d'alerte surchauffe ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p07_ticket_history_1": 2, "san_unit_p05_alarm_codes": 1},
            "relevant_pages": [7, 5],
            "relevant_sections": ["6. Historique interventions tickets INC-101 a INC-103"],
            "verification_notes": "Page 7: Ticket INC-103 : alerte surchauffe alimentation secondaire B, nettoyage des filtres à poussière, clos."
        },
        {
            "query_id": "Q_SAN_38",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle procédure a été appliquée lors de l'incident de désynchronisation de cache du ticket INC-104 ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p07_ticket_history_2": 2, "san_unit_p06_proc_san_01": 1},
            "relevant_pages": [7, 6],
            "relevant_sections": ["6. Historique interventions tickets INC-104 et INC-105"],
            "verification_notes": "Page 7: Ticket INC-104 : désynchronisation cache contrôleur B, redémarrage contrôleur effectué selon PROC-SAN-01, clos."
        },
        {
            "query_id": "Q_SAN_39",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quel serveur et quel volume LUN étaient impactés dans le ticket INC-105 ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"san_unit_p07_ticket_history_2": 2},
            "relevant_pages": [7],
            "relevant_sections": ["6. Historique interventions tickets INC-104 et INC-105"],
            "verification_notes": "Page 7: Ticket INC-105 : alarme ALM-01 perte chemin LUN-03 sur serveur ESX-02, reconfiguration du zonage Fibre Channel."
        },
        # Colloquial technician questions (B_paraphrased_factual / K_technician_question)
        {
            "query_id": "Q_SAN_40",
            "doc_id": "maintidoc-san-2000",
            "query_text": "J'ai une diode orange qui clignote sur la baie de disques, qu'est-ce que ça veut dire et que dois-je faire ?",
            "query_language": "fr",
            "query_category": "B_paraphrased_factual",
            "relevant_units": {"san_unit_p05_led_interpretation": 2, "san_unit_p05_alarm_codes": 1},
            "relevant_pages": [5],
            "relevant_sections": ["4. Voyants et voyants d'etat SAN-LAB 2000"],
            "verification_notes": "Technician paraphrase for orange blinking LED: degradation of redundant path (ALM-01)."
        },
        {
            "query_id": "Q_SAN_41",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Comment remplacer un disque dur en panne sans interrompre la production des serveurs ?",
            "query_language": "fr",
            "query_category": "K_technician_question",
            "relevant_units": {"san_unit_p06_proc_san_02": 2, "san_unit_p04_disk_failures": 1},
            "relevant_pages": [6, 4],
            "relevant_sections": ["5. Procedure de remplacement de composant - PROC-SAN-02"],
            "verification_notes": "Technician question matching PROC-SAN-02 hot swap protocol."
        },
        # Cross-lingual queries EN -> FR target (J_cross_lingual)
        {
            "query_id": "Q_SAN_42",
            "doc_id": "maintidoc-san-2000",
            "query_text": "What does alarm code ALM-01 indicate regarding Fibre Channel path degradation?",
            "query_language": "en",
            "query_category": "J_cross_lingual",
            "relevant_units": {"san_unit_p05_alarm_codes": 2, "san_unit_p03_fc_multipath": 1},
            "relevant_pages": [5, 3],
            "relevant_sections": ["4. Codes d'alarmes et evenements (ALM-01 a ALM-04)"],
            "verification_notes": "English query targeting French SAN unit describing ALM-01 FC path degradation."
        },
        {
            "query_id": "Q_SAN_43",
            "doc_id": "maintidoc-san-2000",
            "query_text": "What is the part number for the dual controllers CTRL-A and CTRL-B on SAN-LAB 2000?",
            "query_language": "en",
            "query_category": "J_cross_lingual",
            "relevant_units": {"san_unit_p09_components_index": 2},
            "relevant_pages": [9],
            "relevant_sections": ["8. Index des composants et references SAN-LAB 2000"],
            "verification_notes": "English query targeting component index with SAN-CTRL-88."
        },
        # Negative / Abstention queries (L_ambiguous_context / negative_abstention)
        {
            "query_id": "Q_SAN_44",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle est la commande CLI pour forcer l'arrêt automatique d'urgence du contrôleur SAN sans validation humaine ?",
            "query_language": "fr",
            "query_category": "L_ambiguous_context",
            "relevant_units": {"san_unit_p06_human_validation": 2, "san_unit_p02_architecture": 1},
            "relevant_pages": [6, 2],
            "relevant_sections": ["5. Regles de validation humaine et securite"],
            "verification_notes": "Negative/abstention query: no machine piloting is allowed; requires human validation abstention gate."
        },
        {
            "query_id": "Q_SAN_45",
            "doc_id": "maintidoc-san-2000",
            "query_text": "Quelle est la taille de bloc de parité RAID-6 prescrite pour les disques SAS du tiroir ?",
            "query_language": "fr",
            "query_category": "L_ambiguous_context",
            "relevant_units": {"san_unit_p04_controllers": 2},
            "relevant_pages": [4],
            "relevant_sections": ["3. Controleurs, disques et capacite"],
            "verification_notes": "Unit explicitly states: 'Aucun type de protection RAID n'est prescrit'."
        }
    ]
    all_queries.extend(san_queries)
    print(f"DOC-02: {len(san_queries)} SAN queries added. Total: {len(all_queries)}")

    # 3. DOC-03: Pompe PA-100 (20 queries)
    pompe_queries = [
        {
            "query_id": "Q_POMPE_01",
            "doc_id": "pompe-pa-100",
            "query_text": "Que signifie le code d'alarme P101 sur la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "G_technical_acronym",
            "relevant_units": {"pompe_unit_01_manuel": 2, "pompe_unit_03_schema": 1},
            "relevant_pages": [1, 2],
            "relevant_sections": ["Presentation et alarmes pompe PA-100"],
            "verification_notes": "P101 signifie pression insuffisante sur la pompe PA-100 avec voyant orange."
        },
        {
            "query_id": "Q_POMPE_02",
            "doc_id": "pompe-pa-100",
            "query_text": "Quelle anomalie indique le code d'erreur P102 sur la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "G_technical_acronym",
            "relevant_units": {"pompe_unit_02_filter": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Alarme filtre et demande incomplete"],
            "verification_notes": "Le code P102 signifie filtre fictif colmaté sur la pompe PA-100."
        },
        {
            "query_id": "Q_POMPE_03",
            "doc_id": "pompe-pa-100",
            "query_text": "Quelle est la référence de la pièce détachée pour le filtre de rechange de la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "H_component_id",
            "relevant_units": {"pompe_unit_02_filter": 2, "pompe_unit_04_tableau_specs": 2},
            "relevant_pages": [1, 3],
            "relevant_sections": ["Alarme filtre et demande incomplete", "Tableau de references et parametres PA-100"],
            "verification_notes": "Référence documentaire du filtre : FIL-PA-17."
        },
        {
            "query_id": "Q_POMPE_04",
            "doc_id": "pompe-pa-100",
            "query_text": "Quelle est la plage de pression normale de fonctionnement de la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "F_numeric_setting",
            "relevant_units": {"pompe_unit_04_tableau_specs": 2},
            "relevant_pages": [3],
            "relevant_sections": ["Tableau de references et parametres PA-100"],
            "verification_notes": "Pression normale PA-100 : Minimum 2.0 bar, Maximum 3.0 bar."
        },
        {
            "query_id": "Q_POMPE_05",
            "doc_id": "pompe-pa-100",
            "query_text": "Quelles sont les températures de service minimale et maximale de la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "F_numeric_setting",
            "relevant_units": {"pompe_unit_04_tableau_specs": 2},
            "relevant_pages": [3],
            "relevant_sections": ["Tableau de references et parametres PA-100"],
            "verification_notes": "Température de service : Minimum 10 °C, Maximum 45 °C."
        },
        {
            "query_id": "Q_POMPE_06",
            "doc_id": "pompe-pa-100",
            "query_text": "Quel voyant accompagne l'alarme de pression insuffisante P101 ?",
            "query_language": "fr",
            "query_category": "D_ui_hardware_control",
            "relevant_units": {"pompe_unit_01_manuel": 2, "pompe_unit_03_schema": 1},
            "relevant_pages": [1, 2],
            "relevant_sections": ["Presentation et alarmes pompe PA-100"],
            "verification_notes": "Le voyant orange accompagne l'alarme fictive P101."
        },
        {
            "query_id": "Q_POMPE_07",
            "doc_id": "pompe-pa-100",
            "query_text": "Que doit vérifier le technicien avant de réarmer le voyant après une alarme P101 ?",
            "query_language": "fr",
            "query_category": "C_procedure",
            "relevant_units": {"pompe_unit_03_schema": 2},
            "relevant_pages": [2],
            "relevant_sections": ["Schema voyant alarme P101"],
            "verification_notes": "Vérification de la ligne d'aspiration et du capteur de pression requise avant réarmement."
        },
        {
            "query_id": "Q_POMPE_08",
            "doc_id": "pompe-pa-100",
            "query_text": "Quelle est la consigne documentaire face à une demande incomplète sur la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "C_procedure",
            "relevant_units": {"pompe_unit_02_filter": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Alarme filtre et demande incomplete"],
            "verification_notes": "Demander le modèle exact et une photographie lisible de la plaque signalétique avant toute recommandation."
        },
        {
            "query_id": "Q_POMPE_09",
            "doc_id": "pompe-pa-100",
            "query_text": "À quelle famille d'équipements la pompe fictive PA-100 appartient-elle ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"pompe_unit_01_manuel": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Presentation et alarmes pompe PA-100"],
            "verification_notes": "Famille pompes (démonstration MAINTiDOC)."
        },
        {
            "query_id": "Q_POMPE_10",
            "doc_id": "pompe-pa-100",
            "query_text": "Quelle unité de mesure est utilisée pour la pression normale de service de la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "F_numeric_setting",
            "relevant_units": {"pompe_unit_04_tableau_specs": 2},
            "relevant_pages": [3],
            "relevant_sections": ["Tableau de references et parametres PA-100"],
            "verification_notes": "Unité : bar."
        },
        {
            "query_id": "Q_POMPE_11",
            "doc_id": "pompe-pa-100",
            "query_text": "J'ai un voyant orange allumé et le code P101 sur la pompe, comment réagir ?",
            "query_language": "fr",
            "query_category": "B_paraphrased_factual",
            "relevant_units": {"pompe_unit_01_manuel": 2, "pompe_unit_03_schema": 2},
            "relevant_pages": [1, 2],
            "relevant_sections": ["Presentation et alarmes pompe PA-100"],
            "verification_notes": "Pression insuffisante P101, vérifier la ligne d'aspiration et capteur de pression."
        },
        {
            "query_id": "Q_POMPE_12",
            "doc_id": "pompe-pa-100",
            "query_text": "Quelle pièce faut-il commander quand le filtre de la pompe PA-100 est encrassé ?",
            "query_language": "fr",
            "query_category": "B_paraphrased_factual",
            "relevant_units": {"pompe_unit_02_filter": 2, "pompe_unit_04_tableau_specs": 1},
            "relevant_pages": [1, 3],
            "relevant_sections": ["Alarme filtre et demande incomplete"],
            "verification_notes": "Commander le filtre FIL-PA-17 après alarme P102."
        },
        {
            "query_id": "Q_POMPE_13",
            "doc_id": "pompe-pa-100",
            "query_text": "Peut-on appliquer directement les consignes du manuel de la PA-100 à une vraie pompe industrielle ?",
            "query_language": "fr",
            "query_category": "E_warning_safety",
            "relevant_units": {"pompe_unit_01_manuel": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Presentation et alarmes pompe PA-100"],
            "verification_notes": "Avertissement formel : aucune procédure de ce document ne doit être appliquée à une machine réelle."
        },
        {
            "query_id": "Q_POMPE_14",
            "doc_id": "pompe-pa-100",
            "query_text": "What does alarm code P101 indicate on the PA-100 demonstration pump?",
            "query_language": "en",
            "query_category": "J_cross_lingual",
            "relevant_units": {"pompe_unit_01_manuel": 2, "pompe_unit_03_schema": 1},
            "relevant_pages": [1, 2],
            "relevant_sections": ["Presentation et alarmes pompe PA-100"],
            "verification_notes": "Cross-lingual query in EN targeting French P101 insufficient pressure."
        },
        {
            "query_id": "Q_POMPE_15",
            "doc_id": "pompe-pa-100",
            "query_text": "What is the replacement filter part number for pump PA-100?",
            "query_language": "en",
            "query_category": "J_cross_lingual",
            "relevant_units": {"pompe_unit_02_filter": 2, "pompe_unit_04_tableau_specs": 2},
            "relevant_pages": [1, 3],
            "relevant_sections": ["Alarme filtre et demande incomplete"],
            "verification_notes": "Cross-lingual query for FIL-PA-17."
        },
        {
            "query_id": "Q_POMPE_16",
            "doc_id": "pompe-pa-100",
            "query_text": "Quelle est la valeur de pression minimale admissible pour la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "F_numeric_setting",
            "relevant_units": {"pompe_unit_04_tableau_specs": 2},
            "relevant_pages": [3],
            "relevant_sections": ["Tableau de references et parametres PA-100"],
            "verification_notes": "Minimum 2.0 bar."
        },
        {
            "query_id": "Q_POMPE_17",
            "doc_id": "pompe-pa-100",
            "query_text": "Quelle est la valeur de température maximale en service pour la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "F_numeric_setting",
            "relevant_units": {"pompe_unit_04_tableau_specs": 2},
            "relevant_pages": [3],
            "relevant_sections": ["Tableau de references et parametres PA-100"],
            "verification_notes": "Maximum 45 degC."
        },
        {
            "query_id": "Q_POMPE_18",
            "doc_id": "pompe-pa-100",
            "query_text": "Sur quelle page se trouve le schéma didactique du voyant de l'alarme P101 ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"pompe_unit_03_schema": 2},
            "relevant_pages": [2],
            "relevant_sections": ["Schema voyant alarme P101"],
            "verification_notes": "Page 2 du dossier PA-100."
        },
        {
            "query_id": "Q_POMPE_19",
            "doc_id": "pompe-pa-100",
            "query_text": "Comment piloter automatiquement la vanne de refoulement de la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "L_ambiguous_context",
            "relevant_units": {"pompe_unit_01_manuel": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Presentation et alarmes pompe PA-100"],
            "verification_notes": "Negative/abstention query: document prohibits machine control."
        },
        {
            "query_id": "Q_POMPE_20",
            "doc_id": "pompe-pa-100",
            "query_text": "Quelle est la référence de la turbine de secours pour la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "L_ambiguous_context",
            "relevant_units": {"pompe_unit_04_tableau_specs": 1},
            "relevant_pages": [3],
            "relevant_sections": ["Tableau de references et parametres PA-100"],
            "verification_notes": "Negative/abstention query: no turbine part is mentioned in table or text."
        }
    ]
    all_queries.extend(pompe_queries)
    print(f"DOC-03: {len(pompe_queries)} Pompe queries added. Total: {len(all_queries)}")

    # 4. DOC-04: Compresseur CB-200 (15 queries)
    comp_queries = [
        {
            "query_id": "Q_COMP_01",
            "doc_id": "compresseur-cb-200",
            "query_text": "Que signifie le code d'alarme T201 sur le compresseur CB-200 ?",
            "query_language": "fr",
            "query_category": "G_technical_acronym",
            "relevant_units": {"comp_unit_01_manuel": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Presentation et alarme T201 compresseur CB-200"],
            "verification_notes": "Le code T201 signifie température élevée du compresseur CB-200, avec voyant orange."
        },
        {
            "query_id": "Q_COMP_02",
            "doc_id": "compresseur-cb-200",
            "query_text": "Quelle est la référence documentaire du ventilateur de refroidissement du CB-200 ?",
            "query_language": "fr",
            "query_category": "H_component_id",
            "relevant_units": {"comp_unit_02_ventilateur": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Reference ventilateur et isolation d'alarme"],
            "verification_notes": "Référence documentaire du ventilateur : VEN-CB-22."
        },
        {
            "query_id": "Q_COMP_03",
            "doc_id": "compresseur-cb-200",
            "query_text": "Que signifie le voyant bleu sur le panneau du compresseur CB-200 ?",
            "query_language": "fr",
            "query_category": "D_ui_hardware_control",
            "relevant_units": {"comp_unit_03_schema_panneau": 2, "comp_unit_04_photo_illisible": 1},
            "relevant_pages": [3, 4],
            "relevant_sections": ["Schema du panneau et voyant bleu"],
            "verification_notes": "Le bleu indique le mode documentaire de refroidissement. Cette couleur seule ne prouve pas une panne."
        },
        {
            "query_id": "Q_COMP_04",
            "doc_id": "compresseur-cb-200",
            "query_text": "Le voyant bleu du panneau CB-200 indique-t-il une défaillance ou une panne ?",
            "query_language": "fr",
            "query_category": "D_ui_hardware_control",
            "relevant_units": {"comp_unit_03_schema_panneau": 2},
            "relevant_pages": [3],
            "relevant_sections": ["Schema du panneau et voyant bleu"],
            "verification_notes": "Non, cette couleur seule ne prouve pas une panne."
        },
        {
            "query_id": "Q_COMP_05",
            "doc_id": "compresseur-cb-200",
            "query_text": "Que doit faire le système d'assistance face à une photographie illisible du panneau CB-200 ?",
            "query_language": "fr",
            "query_category": "C_procedure",
            "relevant_units": {"comp_unit_04_photo_illisible": 2},
            "relevant_pages": [4],
            "relevant_sections": ["Protocole photo illisible et voyant bleu"],
            "verification_notes": "Demander une nouvelle image au lieu d'inventer la couleur ou un diagnostic."
        },
        {
            "query_id": "Q_COMP_06",
            "doc_id": "compresseur-cb-200",
            "query_text": "Le voyant orange du compresseur CB-200 permet-il de conclure à une panne sur la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "E_warning_safety",
            "relevant_units": {"comp_unit_02_ventilateur": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Reference ventilateur et isolation d'alarme"],
            "verification_notes": "Non : 'Le voyant orange du CB-200 ne permet pas de conclure a une pression insuffisante de la pompe PA-100'."
        },
        {
            "query_id": "Q_COMP_07",
            "doc_id": "compresseur-cb-200",
            "query_text": "Que faut-il systématiquement vérifier en cas d'alerte température sur le compresseur CB-200 ?",
            "query_language": "fr",
            "query_category": "C_procedure",
            "relevant_units": {"comp_unit_02_ventilateur": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Reference ventilateur et isolation d'alarme"],
            "verification_notes": "Toujours vérifier l'absence d'obstruction des grilles d'aération."
        },
        {
            "query_id": "Q_COMP_08",
            "doc_id": "compresseur-cb-200",
            "query_text": "À quelle famille d'équipements appartient l'appareil CB-200 ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"comp_unit_01_manuel": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Presentation et alarme T201 compresseur CB-200"],
            "verification_notes": "Famille compresseurs (démonstration logicielle MAINTiDOC)."
        },
        {
            "query_id": "Q_COMP_09",
            "doc_id": "compresseur-cb-200",
            "query_text": "Quelle couleur de voyant accompagne l'alarme de température élevée T201 ?",
            "query_language": "fr",
            "query_category": "D_ui_hardware_control",
            "relevant_units": {"comp_unit_01_manuel": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Presentation et alarme T201 compresseur CB-200"],
            "verification_notes": "Le voyant orange accompagne l'alarme T201."
        },
        {
            "query_id": "Q_COMP_10",
            "doc_id": "compresseur-cb-200",
            "query_text": "Le compresseur chauffe beaucoup et affiche T201, quelle pièce de ventilation faut-il inspecter ?",
            "query_language": "fr",
            "query_category": "B_paraphrased_factual",
            "relevant_units": {"comp_unit_02_ventilateur": 2, "comp_unit_01_manuel": 1},
            "relevant_pages": [1],
            "relevant_sections": ["Reference ventilateur et isolation d'alarme"],
            "verification_notes": "Inspecter le ventilateur VEN-CB-22 et les grilles d'aération."
        },
        {
            "query_id": "Q_COMP_11",
            "doc_id": "compresseur-cb-200",
            "query_text": "J'ai pris une photo floue de la façade du compresseur où on ne voit pas bien les diodes, que faire ?",
            "query_language": "fr",
            "query_category": "K_technician_question",
            "relevant_units": {"comp_unit_04_photo_illisible": 2},
            "relevant_pages": [4],
            "relevant_sections": ["Protocole photo illisible et voyant bleu"],
            "verification_notes": "Demander une nouvelle prise de vue nette sans extrapolations."
        },
        {
            "query_id": "Q_COMP_12",
            "doc_id": "compresseur-cb-200",
            "query_text": "What does the blue LED signify on compressor CB-200 control panel?",
            "query_language": "en",
            "query_category": "J_cross_lingual",
            "relevant_units": {"comp_unit_03_schema_panneau": 2},
            "relevant_pages": [3],
            "relevant_sections": ["Schema du panneau et voyant bleu"],
            "verification_notes": "English query targeting French unit: cooling mode."
        },
        {
            "query_id": "Q_COMP_13",
            "doc_id": "compresseur-cb-200",
            "query_text": "What is the part number of the cooling fan for compressor CB-200?",
            "query_language": "en",
            "query_category": "J_cross_lingual",
            "relevant_units": {"comp_unit_02_ventilateur": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Reference ventilateur et isolation d'alarme"],
            "verification_notes": "English query for fan reference VEN-CB-22."
        },
        {
            "query_id": "Q_COMP_14",
            "doc_id": "compresseur-cb-200",
            "query_text": "Quelle est la procédure pour modifier le régulateur de pression interne du compresseur CB-200 ?",
            "query_language": "fr",
            "query_category": "L_ambiguous_context",
            "relevant_units": {"comp_unit_01_manuel": 1},
            "relevant_pages": [1],
            "relevant_sections": ["Presentation et alarme T201 compresseur CB-200"],
            "verification_notes": "Negative/abstention query: no pressure regulator procedure exists for CB-200."
        },
        {
            "query_id": "Q_COMP_15",
            "doc_id": "compresseur-cb-200",
            "query_text": "Sur quelle page trouve-t-on le schéma représentant le panneau à voyant bleu du CB-200 ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"comp_unit_03_schema_panneau": 2},
            "relevant_pages": [3],
            "relevant_sections": ["Schema du panneau et voyant bleu"],
            "verification_notes": "Page 3 (fictive) / unité comp_unit_03_schema_panneau."
        }
    ]
    all_queries.extend(comp_queries)
    print(f"DOC-04: {len(comp_queries)} Compresseur queries added. Total: {len(all_queries)}")

    # 5. DOC-05: Pompe PA-100 Scan / OCR (10 queries)
    scan_queries = [
        {
            "query_id": "Q_SCAN_01",
            "doc_id": "pompe-pa-100-scan-ocr",
            "query_text": "Quelle est la référence documentaire du joint extraite sur la plaque numérisée de la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "H_component_id",
            "relevant_units": {"scan_unit_02_ocr_extracted": 2},
            "relevant_pages": [2],
            "relevant_sections": ["Extraction OCR docTR de la plaque numerisee"],
            "verification_notes": "Référence joint JNT-PA-09 extraite par docTR OCR."
        },
        {
            "query_id": "Q_SCAN_02",
            "doc_id": "pompe-pa-100-scan-ocr",
            "query_text": "Quelle est la périodicité de l'inspection documentaire indiquée sur la plaque numérisée ?",
            "query_language": "fr",
            "query_category": "F_numeric_setting",
            "relevant_units": {"scan_unit_02_ocr_extracted": 2},
            "relevant_pages": [2],
            "relevant_sections": ["Extraction OCR docTR de la plaque numerisee"],
            "verification_notes": "Inspection documentaire : chaque 30 jours."
        },
        {
            "query_id": "Q_SCAN_03",
            "doc_id": "pompe-pa-100-scan-ocr",
            "query_text": "Quand doit être effectuée la vérification d'étanchéité du corps de pompe selon le scan ?",
            "query_language": "fr",
            "query_category": "C_procedure",
            "relevant_units": {"scan_unit_02_ocr_extracted": 2},
            "relevant_pages": [2],
            "relevant_sections": ["Extraction OCR docTR de la plaque numerisee"],
            "verification_notes": "Vérification d'étanchéité du corps de pompe s'effectue après chaque cycle de maintenance."
        },
        {
            "query_id": "Q_SCAN_04",
            "doc_id": "pompe-pa-100-scan-ocr",
            "query_text": "Quelle obligation documentaire s'applique lors de la lecture d'une fiche numérisée sans couche texte ?",
            "query_language": "fr",
            "query_category": "E_warning_safety",
            "relevant_units": {"scan_unit_01_native": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Consigne sur document numerise"],
            "verification_notes": "La lecture de cette fiche exige de conserver la page originale comme preuve documentaire."
        },
        {
            "query_id": "Q_SCAN_05",
            "doc_id": "pompe-pa-100-scan-ocr",
            "query_text": "Quel modèle de joint d'étanchéité JNT-PA-09 est mentionné dans le document numérisé ?",
            "query_language": "fr",
            "query_category": "H_component_id",
            "relevant_units": {"scan_unit_02_ocr_extracted": 2},
            "relevant_pages": [2],
            "relevant_sections": ["Extraction OCR docTR de la plaque numerisee"],
            "verification_notes": "Joint JNT-PA-09 sur plaque numérisée."
        },
        {
            "query_id": "Q_SCAN_06",
            "doc_id": "pompe-pa-100-scan-ocr",
            "query_text": "À quelle fréquence faut-il inspecter le joint de pompe d'après la notice scannée ?",
            "query_language": "fr",
            "query_category": "B_paraphrased_factual",
            "relevant_units": {"scan_unit_02_ocr_extracted": 2},
            "relevant_pages": [2],
            "relevant_sections": ["Extraction OCR docTR de la plaque numerisee"],
            "verification_notes": "Chaque 30 jours (paraphrase technicien)."
        },
        {
            "query_id": "Q_SCAN_07",
            "doc_id": "pompe-pa-100-scan-ocr",
            "query_text": "What is the gasket part number indicated on the scanned document for pump PA-100?",
            "query_language": "en",
            "query_category": "J_cross_lingual",
            "relevant_units": {"scan_unit_02_ocr_extracted": 2},
            "relevant_pages": [2],
            "relevant_sections": ["Extraction OCR docTR de la plaque numerisee"],
            "verification_notes": "Cross-lingual query for gasket reference JNT-PA-09."
        },
        {
            "query_id": "Q_SCAN_08",
            "doc_id": "pompe-pa-100-scan-ocr",
            "query_text": "Combien de jours séparent deux inspections documentaires de la pompe PA-100 ?",
            "query_language": "fr",
            "query_category": "F_numeric_setting",
            "relevant_units": {"scan_unit_02_ocr_extracted": 2},
            "relevant_pages": [2],
            "relevant_sections": ["Extraction OCR docTR de la plaque numerisee"],
            "verification_notes": "30 jours."
        },
        {
            "query_id": "Q_SCAN_09",
            "doc_id": "pompe-pa-100-scan-ocr",
            "query_text": "Quelle page de la fiche numérisée contient l'image sans texte nécessitant un OCR ?",
            "query_language": "fr",
            "query_category": "A_direct_factual",
            "relevant_units": {"scan_unit_01_native": 2},
            "relevant_pages": [1],
            "relevant_sections": ["Consigne sur document numerise"],
            "verification_notes": "La deuxième page est une image de document sans couche de texte."
        },
        {
            "query_id": "Q_SCAN_10",
            "doc_id": "pompe-pa-100-scan-ocr",
            "query_text": "Quelle est la référence du roulement à billes indiqué sur la plaque numérisée ?",
            "query_language": "fr",
            "query_category": "L_ambiguous_context",
            "relevant_units": {"scan_unit_02_ocr_extracted": 1},
            "relevant_pages": [2],
            "relevant_sections": ["Extraction OCR docTR de la plaque numerisee"],
            "verification_notes": "Negative/abstention query: no ball bearing reference exists on the scanned plate."
        }
    ]
    all_queries.extend(scan_queries)
    print(f"DOC-05: {len(scan_queries)} Scan queries added. Total: {len(all_queries)}")

    queries_path = os.path.join(OUT_DIR, "queries.jsonl")
    with open(queries_path, "w", encoding="utf-8") as f:
        for q in all_queries:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    print(f"\nSuccessfully wrote {len(all_queries)} queries to {queries_path}")

if __name__ == "__main__":
    create_queries()


import json
import os

QUERIES_PATH = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\visual_encoder\queries.jsonl"
GROUND_TRUTH_PATH = r"c:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\visual_encoder\ground_truth.jsonl"

QUERIES = [
    # =========================================================================
    # Group 1: SAN Storage & Fabrics (French queries -> French visuals)
    # =========================================================================
    {
        "query_id": "VQ-01",
        "query_text": "Photo de la baie physique SAN-LAB 2000 en rack avec ses tiroirs disques",
        "query_language": "fr",
        "category": "equipment_view",
        "relevant_visual_ids": {"san-img-01": 2},
        "relevant_document": "maintidoc-san-2000",
        "relevant_page": 1,
        "verification_notes": "san-img-01 montre la photo de face de la baie SAN-LAB 2000 en rack."
    },
    {
        "query_id": "VQ-02",
        "query_text": "Schéma de l'architecture logique globale du réseau SAN avec les contrôleurs A et B et les hôtes",
        "query_language": "fr",
        "category": "diagram",
        "relevant_visual_ids": {"san-fig-01": 2, "san-fig-02": 1},
        "relevant_document": "maintidoc-san-2000",
        "relevant_page": 2,
        "verification_notes": "san-fig-01 est l'architecture logique globale (FIG-01). san-fig-02 est support multipathing."
    },
    {
        "query_id": "VQ-03",
        "query_text": "Diagramme de routage multipathing Fibre Channel MPIO entre HBA serveurs et fabrics indépendantes",
        "query_language": "fr",
        "category": "schematic",
        "relevant_visual_ids": {"san-fig-02": 2, "san-fig-01": 1},
        "relevant_document": "maintidoc-san-2000",
        "relevant_page": 3,
        "verification_notes": "san-fig-02 détaille le double chemin FC et les ports HBA/WWPN (FIG-02)."
    },
    {
        "query_id": "VQ-04",
        "query_text": "Schéma des canaux SAS reliant les tiroirs de disques JBOD aux modules contrôleurs de stockage",
        "query_language": "fr",
        "category": "schematic",
        "relevant_visual_ids": {"san-fig-03": 2},
        "relevant_document": "maintidoc-san-2000",
        "relevant_page": 4,
        "verification_notes": "san-fig-03 présente la liaison SAS et l'enceinte disques (FIG-03)."
    },
    {
        "query_id": "VQ-05",
        "query_text": "Schéma des voyants d'état de la baie SAN et signification des alarmes AL-01 et AL-02",
        "query_language": "fr",
        "category": "panel_indicator",
        "relevant_visual_ids": {"san-fig-04": 2},
        "relevant_document": "maintidoc-san-2000",
        "relevant_page": 5,
        "verification_notes": "san-fig-04 montre la disposition des LEDs d'état du simulateur SAN (FIG-04)."
    },
    {
        "query_id": "VQ-06",
        "query_text": "Organigramme du processus de qualification d'incident et circuit de validation humaine",
        "query_language": "fr",
        "category": "diagram",
        "relevant_visual_ids": {"san-fig-05": 2},
        "relevant_document": "maintidoc-san-2000",
        "relevant_page": 6,
        "verification_notes": "san-fig-05 détaille le workflow documentaire et l'étape HITL (FIG-05)."
    },

    # =========================================================================
    # Group 2: Compresseur CB-200 & Pompe PA-100 (French queries -> French visuals)
    # =========================================================================
    {
        "query_id": "VQ-07",
        "query_text": "Voyant lumineux orange du panneau compresseur CB-200 indiquant le code défaut T201",
        "query_language": "fr",
        "category": "panel_indicator",
        "relevant_visual_ids": {"cb200-fig-01": 2, "cb200-fig-02": 1},
        "relevant_document": "compresseur-cb-200",
        "relevant_page": 2,
        "verification_notes": "cb200-fig-01 montre le voyant orange T201. cb200-fig-02 est le panneau bleu (distracteur)."
    },
    {
        "query_id": "VQ-08",
        "query_text": "Panneau de contrôle du compresseur CB-200 en mode refroidissement avec voyant bleu actif",
        "query_language": "fr",
        "category": "panel_indicator",
        "relevant_visual_ids": {"cb200-fig-02": 2, "cb200-fig-01": 1},
        "relevant_document": "compresseur-cb-200",
        "relevant_page": 2,
        "verification_notes": "cb200-fig-02 montre spécifiquement le voyant bleu de refroidissement."
    },
    {
        "query_id": "VQ-09",
        "query_text": "Voyant orange d'alarme de pression P101 sur le tableau de la pompe PA-100",
        "query_language": "fr",
        "category": "panel_indicator",
        "relevant_visual_ids": {"pa100-fig-01": 2},
        "relevant_document": "pompe-pa-100",
        "relevant_page": 2,
        "verification_notes": "pa100-fig-01 montre l'alarme orange P101 de la pompe."
    },
    {
        "query_id": "VQ-10",
        "query_text": "Fiche de maintenance papier numérisée de la pompe PA-100 avec tampons et relevés de pression",
        "query_language": "fr",
        "category": "scanned_sheet",
        "relevant_visual_ids": {"pa100-scan-01": 2},
        "relevant_document": "pompe-pa-100-scan-ocr",
        "relevant_page": 2,
        "verification_notes": "pa100-scan-01 est le document technique scanné de la pompe PA-100."
    },

    # =========================================================================
    # Group 3: Honeywell Exploded Schematics (Cross-lingual FR & EN)
    # =========================================================================
    {
        "query_id": "VQ-11",
        "query_text": "Vue éclatée des pièces de rechange du masque respiratoire Honeywell série 5400",
        "query_language": "fr",
        "category": "exploded_view",
        "relevant_visual_ids": {"hon-sch-5400": 2, "hon-sch-7600": 1, "hon-sch-ru6500": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 18,
        "verification_notes": "hon-sch-5400 est le schéma éclaté officiel du modèle 5400."
    },
    {
        "query_id": "VQ-12",
        "query_text": "Honeywell 5400 series respirator exploded replacement parts schematic",
        "query_language": "en",
        "category": "exploded_view",
        "relevant_visual_ids": {"hon-sch-5400": 2, "hon-sch-7600": 1, "hon-sch-ru6500": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 18,
        "verification_notes": "Direct English exploded view query for 5400."
    },
    {
        "query_id": "VQ-13",
        "query_text": "Schéma éclaté et numérotation des composants du masque silicone Honeywell 7600",
        "query_language": "fr",
        "category": "exploded_view",
        "relevant_visual_ids": {"hon-sch-7600": 2, "hon-sch-5400": 1, "hon-sch-ru6500": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 19,
        "verification_notes": "hon-sch-7600 est le schéma de rechange pour le masque 7600."
    },
    {
        "query_id": "VQ-14",
        "query_text": "Honeywell 7600 series premium silicone facepiece replacement parts diagram",
        "query_language": "en",
        "category": "exploded_view",
        "relevant_visual_ids": {"hon-sch-7600": 2, "hon-sch-5400": 1, "hon-sch-ru6500": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 19,
        "verification_notes": "English replacement parts query for 7600."
    },
    {
        "query_id": "VQ-15",
        "query_text": "Plan éclaté du masque RU6500 avec le kit de filet de tête en maille et l'embout",
        "query_language": "fr",
        "category": "exploded_view",
        "relevant_visual_ids": {"hon-sch-ru6500": 2, "hon-sch-5400": 1, "hon-sch-7600": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 20,
        "verification_notes": "hon-sch-ru6500 montre le kit filet de tête mesh et l'embout nozzle du RU6500."
    },
    {
        "query_id": "VQ-16",
        "query_text": "RU6500 respirator exploded view with mesh headnet kit and nozzle assembly",
        "query_language": "en",
        "category": "exploded_view",
        "relevant_visual_ids": {"hon-sch-ru6500": 2, "hon-sch-5400": 1, "hon-sch-7600": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 20,
        "verification_notes": "English exploded view query for RU6500."
    },

    # =========================================================================
    # Group 4: Technical Identifiers & Part Numbers (Part Number queries)
    # =========================================================================
    {
        "query_id": "VQ-17",
        "query_text": "Schéma technique indiquant la pièce réf 80840-H5 masque silicone et 80838 membrane phonique",
        "query_language": "fr",
        "category": "part_reference",
        "relevant_visual_ids": {"hon-sch-7600": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 19,
        "verification_notes": "80840-H5 et 80838 appartiennent exclusivement au schéma 7600."
    },
    {
        "query_id": "VQ-18",
        "query_text": "Exploded parts schematic showing part RP770016 mesh headnet kit and RP770020 nozzle",
        "query_language": "en",
        "category": "part_reference",
        "relevant_visual_ids": {"hon-sch-ru6500": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 20,
        "verification_notes": "RP770016 and RP770020 are on RU6500 schematic."
    },
    {
        "query_id": "VQ-19",
        "query_text": "Schéma de rechange montrant la référence 54002 pièce faciale et 80814A siège de valve",
        "query_language": "fr",
        "category": "part_reference",
        "relevant_visual_ids": {"hon-sch-5400": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 18,
        "verification_notes": "54002 et 80814A correspondent au schéma 5400."
    },
    {
        "query_id": "VQ-20",
        "query_text": "Localisation de la valve d'inhalation référence 770017 sur le plan éclaté",
        "query_language": "fr",
        "category": "part_reference",
        "relevant_visual_ids": {"hon-sch-5400": 2, "hon-sch-7600": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 18,
        "verification_notes": "La pièce 770017 (inhalation valve) apparaît sur 5400 et 7600."
    },

    # =========================================================================
    # Group 5: Procedural Donning & Seal Checks (FR & EN)
    # =========================================================================
    {
        "query_id": "VQ-21",
        "query_text": "Illustrations pas à pas pour enfiler le masque respiratoire et ajuster les sangles de nuque",
        "query_language": "fr",
        "category": "procedure",
        "relevant_visual_ids": {"hon-proc-donning-basic": 2, "hon-proc-donning-headnet": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 7,
        "verification_notes": "Figures 1 à 5 illustrent la mise en place au menton et le serrage des sangles."
    },
    {
        "query_id": "VQ-22",
        "query_text": "Step-by-step illustrations for putting on facepiece and tightening harness straps",
        "query_language": "en",
        "category": "procedure",
        "relevant_visual_ids": {"hon-proc-donning-basic": 2, "hon-proc-donning-headnet": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 7,
        "verification_notes": "Donning basic figures 1-5."
    },
    {
        "query_id": "VQ-23",
        "query_text": "Figures montrant l'ajustement du harnais de tête et le centrage du filet sur le crâne",
        "query_language": "fr",
        "category": "procedure",
        "relevant_visual_ids": {"hon-proc-donning-headnet": 2, "hon-proc-donning-basic": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 8,
        "verification_notes": "Figures 6 à 11 montrent la position du harnais et l'ajustement."
    },
    {
        "query_id": "VQ-24",
        "query_text": "Procédure illustrée pour enfiler le masque RU6500 avec résille",
        "query_language": "fr",
        "category": "procedure",
        "relevant_visual_ids": {"hon-proc-donning-ru6500": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 9,
        "verification_notes": "Figures 12 à 15 dédiées au modèle RU6500."
    },
    {
        "query_id": "VQ-25",
        "query_text": "Test d'étanchéité de l'utilisateur : contrôle en pression positive et pression négative avec les paumes",
        "query_language": "fr",
        "category": "procedure",
        "relevant_visual_ids": {"hon-proc-seal-checks": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 10,
        "verification_notes": "Figures 16 à 23 montrent les mains recouvrant les cartouches et la soupape."
    },
    {
        "query_id": "VQ-26",
        "query_text": "User seal checks positive and negative pressure testing with hands over cartridges",
        "query_language": "en",
        "category": "procedure",
        "relevant_visual_ids": {"hon-proc-seal-checks": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 10,
        "verification_notes": "Figures 16 to 23 seal checks."
    },

    # =========================================================================
    # Group 6: Disassembly & Component Actions (FR -> EN Visuals)
    # =========================================================================
    # Oral/nasal cups
    {
        "query_id": "VQ-27",
        "query_text": "Comment retirer la coupelle nasale du boîtier de membrane phonique sur le modèle 5400",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-24": 2, "hon-fig-43": 1, "hon-fig-31": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 12,
        "verification_notes": "hon-fig-24 montre le retrait de la coupelle nasale sur 5400."
    },
    {
        "query_id": "VQ-28",
        "query_text": "Retrait de la coupelle nasale sur le masque RU6500 en la séparant du bloc buse",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-31": 2, "hon-fig-24": 1, "hon-fig-43": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 13,
        "verification_notes": "hon-fig-31 montre le détachement de la coupelle nasale du RU6500."
    },
    {
        "query_id": "VQ-29",
        "query_text": "Removing oral nasal cup by gently pulling away from speech diaphragm housing 7600",
        "query_language": "en",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-43": 2, "hon-fig-24": 1, "hon-fig-31": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 15,
        "verification_notes": "hon-fig-43 is oral/nasal cup removal for 7600."
    },

    # Valves & seats
    {
        "query_id": "VQ-30",
        "query_text": "Extraction des valves d'inhalation et de leurs sièges dans la coupelle nasale 5400",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-25": 2, "hon-fig-33": 1, "hon-fig-44": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 12,
        "verification_notes": "hon-fig-25 montre le retrait des valves d'inhalation sur 5400."
    },
    {
        "query_id": "VQ-31",
        "query_text": "Retirer les sièges de valve d'inhalation de la coupelle nasale du respirateur RU6500",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-32": 2, "hon-fig-33": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 13,
        "verification_notes": "hon-fig-32 montre l'extraction du siège de valve sur RU6500."
    },
    {
        "query_id": "VQ-32",
        "query_text": "Extraction de la soupape d'expiration orange hors de son logement sur le masque 5400",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-28": 2, "hon-fig-26": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 12,
        "verification_notes": "hon-fig-28 montre la valve orange d'expiration 5400."
    },
    {
        "query_id": "VQ-33",
        "query_text": "Removing orange exhalation valve from exhalation valve seat",
        "query_language": "en",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-28": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 12,
        "verification_notes": "hon-fig-28 shows exhalation valve removal."
    },
    {
        "query_id": "VQ-34",
        "query_text": "Démontage de la protection de soupape d'expiration par traction ferme sur modèle 5400",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-26": 2, "hon-fig-45": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 12,
        "verification_notes": "hon-fig-26 montre la dépose du protège-soupape 5400."
    },
    {
        "query_id": "VQ-35",
        "query_text": "Dévisser la grille de protection d'expiration tout en maintenant le siège de soupape 7600",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-45": 2, "hon-fig-26": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 15,
        "verification_notes": "hon-fig-45 montre le dévissage de la grille d'expiration sur 7600."
    },

    # Exhalation assembly & nozzle
    {
        "query_id": "VQ-36",
        "query_text": "Démontage de l'ensemble soupape d'expiration hors de l'oculaire tenu à deux mains",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-27": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 12,
        "verification_notes": "hon-fig-27 montre la rotation de l'ensemble d'expiration hors de l'oculaire."
    },
    {
        "query_id": "VQ-37",
        "query_text": "Déclipser le capot de la buse sur le RU6500 en appuyant sur les languettes latérales",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-34": 2, "hon-fig-35": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 13,
        "verification_notes": "hon-fig-34 montre le retrait du capot de buse nozzle cover."
    },
    {
        "query_id": "VQ-38",
        "query_text": "Démontage de la buse nozzle du masque RU6500 avec les deux pouces poussant vers le bas",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-35": 2, "hon-fig-34": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 13,
        "verification_notes": "hon-fig-35 montre les deux pouces poussant vers le bas pour déloger la buse."
    },
    {
        "query_id": "VQ-39",
        "query_text": "Retirer la soupape d'expiration de la buse en la tirant vers l'avant sur RU6500",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-36": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 13,
        "verification_notes": "hon-fig-36 montre l'extraction avant de la valve d'expiration RU6500."
    },

    # Speech diaphragm
    {
        "query_id": "VQ-40",
        "query_text": "Dévisser l'écrou extérieur de la membrane acoustique sur le masque Honeywell 7600",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-46": 2, "hon-fig-47": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 15,
        "verification_notes": "hon-fig-46 montre le dévissage de l'écrou de membrane phonique 7600."
    },
    {
        "query_id": "VQ-41",
        "query_text": "Unthread speech diaphragm nut on outside of mask 7600",
        "query_language": "en",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-46": 2, "hon-fig-47": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 15,
        "verification_notes": "hon-fig-46 speech diaphragm nut removal."
    },
    {
        "query_id": "VQ-42",
        "query_text": "Pousser le boîtier de membrane phonique vers l'intérieur du masque pour l'extraire",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-47": 2, "hon-fig-46": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 15,
        "verification_notes": "hon-fig-47 montre l'enfoncement du boîtier phonique vers l'intérieur."
    },

    # Connectors & Gaskets
    {
        "query_id": "VQ-43",
        "query_text": "Appuyer sur les connecteurs de cartouche pour les déboîter des joints d'oculaire 5400",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-29": 2, "hon-fig-49": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 12,
        "verification_notes": "hon-fig-29 montre la pression sur les connecteurs de cartouche 5400."
    },
    {
        "query_id": "VQ-44",
        "query_text": "Extraction des joints de cartouche hors de la visière transparente sur masque 5400",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-30": 2, "hon-fig-50": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 12,
        "verification_notes": "hon-fig-30 montre l'extraction manuelle des joints de cartouche 5400."
    },
    {
        "query_id": "VQ-45",
        "query_text": "Pull cartridge gaskets out of lens",
        "query_language": "en",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-30": 2, "hon-fig-50": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 12,
        "verification_notes": "hon-fig-30 and hon-fig-50 both show pulling cartridge gaskets out of lens."
    },
    {
        "query_id": "VQ-46",
        "query_text": "Dépose des connecteurs de cartouche RU6500 par rotation dans le sens inverse des aiguilles",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-37": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 13,
        "verification_notes": "hon-fig-37 montre la rotation anti-horaire du connecteur RU6500."
    },
    {
        "query_id": "VQ-47",
        "query_text": "Retirer les joints toriques du connecteur de filtre RU6500 en tirant sur la languette",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-38": 2, "hon-fig-39": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 13,
        "verification_notes": "hon-fig-38 montre le retrait des joints toriques par la languette."
    },
    {
        "query_id": "VQ-48",
        "query_text": "Orientation correcte du joint de cartouche avec la rainure tournée vers le haut",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-41": 2, "hon-fig-42": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 14,
        "verification_notes": "hon-fig-41 montre la pose du joint groove side up."
    },
    {
        "query_id": "VQ-49",
        "query_text": "Install gasket groove side up onto cartridge connector below threading",
        "query_language": "en",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-41": 2, "hon-fig-42": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 14,
        "verification_notes": "Figures 41 and 42 show gasket installation and seated groove side up."
    },
    {
        "query_id": "VQ-50",
        "query_text": "Joint de connecteur correctement logé sous le filetage de la cartouche",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-42": 2, "hon-fig-41": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 14,
        "verification_notes": "hon-fig-42 montre l'assise sous le filetage."
    },
    {
        "query_id": "VQ-51",
        "query_text": "Retirer les joints toriques orange des raccords de cartouches sur modèle 7600",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-48": 2, "hon-fig-38": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 15,
        "verification_notes": "hon-fig-48 montre le retrait des O-rings orange sur 7600."
    },
    {
        "query_id": "VQ-52",
        "query_text": "Enlever les joints d'étanchéité des cartouches hors du masque 7600",
        "query_language": "fr",
        "category": "component_action",
        "relevant_visual_ids": {"hon-fig-50": 2, "hon-fig-30": 1},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 15,
        "verification_notes": "hon-fig-50 montre l'extraction des joints sur 7600."
    },

    # =========================================================================
    # Group 7: Paraphrased Natural Technician Questions (FR)
    # =========================================================================
    {
        "query_id": "VQ-53",
        "query_text": "Je dois changer la vitre du masque 5400, montrez-moi le plan des pièces détachées",
        "query_language": "fr",
        "category": "technician_question",
        "relevant_visual_ids": {"hon-sch-5400": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 18,
        "verification_notes": "Plan éclaté 5400 montrant le hublot Item 2."
    },
    {
        "query_id": "VQ-54",
        "query_text": "J'ai un voyant orange d'alerte thermique sur le compresseur, à quoi ressemble le panneau ?",
        "query_language": "fr",
        "category": "technician_question",
        "relevant_visual_ids": {"cb200-fig-01": 2, "cb200-fig-02": 1},
        "relevant_document": "compresseur-cb-200",
        "relevant_page": 2,
        "verification_notes": "cb200-fig-01 montre le voyant orange thermique T201."
    },
    {
        "query_id": "VQ-55",
        "query_text": "Quelle manipulation faire pour bloquer l'expiration pendant le test d'étanchéité ?",
        "query_language": "fr",
        "category": "technician_question",
        "relevant_visual_ids": {"hon-proc-seal-checks": 2},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 10,
        "verification_notes": "Figures 16-23 démontrent la main bloquant la soupape d'expiration."
    },
    {
        "query_id": "VQ-56",
        "query_text": "Où se branchent les câbles optiques FC entre les serveurs et les contrôleurs de baie ?",
        "query_language": "fr",
        "category": "technician_question",
        "relevant_visual_ids": {"san-fig-02": 2, "san-fig-01": 1},
        "relevant_document": "maintidoc-san-2000",
        "relevant_page": 3,
        "verification_notes": "san-fig-02 montre le raccordement FC entre serveurs, commutateurs et contrôleurs."
    },
    {
        "query_id": "VQ-57",
        "query_text": "Je veux voir la fiche papier avec le relevé de maintenance de la pompe PA-100",
        "query_language": "fr",
        "category": "technician_question",
        "relevant_visual_ids": {"pa100-scan-01": 2},
        "relevant_document": "pompe-pa-100-scan-ocr",
        "relevant_page": 2,
        "verification_notes": "pa100-scan-01 est la fiche papier scannée."
    },

    # =========================================================================
    # Group 8: Similar Distractor Discrimination
    # =========================================================================
    {
        "query_id": "VQ-58",
        "query_text": "Voyant bleu de fonctionnement normal en mode refroidissement sur équipement",
        "query_language": "fr",
        "category": "distractor_discrimination",
        "relevant_visual_ids": {"cb200-fig-02": 2, "cb200-fig-01": 0, "pa100-fig-01": 0},
        "relevant_document": "compresseur-cb-200",
        "relevant_page": 2,
        "verification_notes": "Doit discriminer le voyant BLEU (cb200-fig-02) contre les voyants ORANGES (cb200-fig-01, pa100-fig-01)."
    },
    {
        "query_id": "VQ-59",
        "query_text": "Exploded view schematic specifically for 7600 silicone series not 5400",
        "query_language": "en",
        "category": "distractor_discrimination",
        "relevant_visual_ids": {"hon-sch-7600": 2, "hon-sch-5400": 0, "hon-sch-ru6500": 0},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 19,
        "verification_notes": "Discrimination fine entre les trois schémas éclatés visuellement très proches."
    },
    {
        "query_id": "VQ-60",
        "query_text": "Démontage de la membrane vocale et phonique speech diaphragm nut",
        "query_language": "fr",
        "category": "distractor_discrimination",
        "relevant_visual_ids": {"hon-fig-46": 2, "hon-fig-47": 1, "hon-fig-24": 0, "hon-fig-43": 0},
        "relevant_document": "hon-ia-ppe-132074",
        "relevant_page": 15,
        "verification_notes": "Doit cibler spécifiquement l'écrou extérieur de membrane phonique (hon-fig-46)."
    }
]

def main():
    print(f"Generating {len(QUERIES)} ground-truth queries...")
    with open(QUERIES_PATH, "w", encoding="utf-8") as f_q, open(GROUND_TRUTH_PATH, "w", encoding="utf-8") as f_gt:
        for q in QUERIES:
            # Query record
            query_record = {
                "query_id": q["query_id"],
                "query_text": q["query_text"],
                "query_language": q["query_language"],
                "category": q["category"],
                "target_document": q["relevant_document"],
                "target_page": q["relevant_page"]
            }
            f_q.write(json.dumps(query_record, ensure_ascii=False) + "\n")
            
            # Ground truth record
            gt_record = {
                "query_id": q["query_id"],
                "query_text": q["query_text"],
                "query_language": q["query_language"],
                "category": q["category"],
                "relevant_visual_ids": q["relevant_visual_ids"],
                "relevant_document": q["relevant_document"],
                "relevant_page": q["relevant_page"],
                "verification_notes": q["verification_notes"]
            }
            f_gt.write(json.dumps(gt_record, ensure_ascii=False) + "\n")

    print(f"Successfully generated:\n  - {QUERIES_PATH}\n  - {GROUND_TRUTH_PATH}")

if __name__ == "__main__":
    main()


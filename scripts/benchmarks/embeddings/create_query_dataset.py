import os
import json

QUERIES_DATA = [
    # A. Direct Factual Lookup (French & English)
    {
        "query_id": "Q01",
        "query_text": "Quels sont les trois modèles de masques complets couverts par ce mode d'emploi ?",
        "query_language": "fr",
        "query_category": "A_direct_factual",
        "relevant_units": {"chunk_0103": 2, "chunk_0003": 1},
        "relevant_pages": [39, 3],
        "relevant_sections": ["INTRODUCTION (Part 1)"],
        "verification_notes": "Page 39 (chunk_0103) lists: Masque complet 5400, Masque complet 7600, Masque complet RU6500."
    },
    {
        "query_id": "Q02",
        "query_text": "What are the three full facepiece respirator models covered in this instruction manual?",
        "query_language": "en",
        "query_category": "A_direct_factual",
        "relevant_units": {"chunk_0003": 2, "chunk_0103": 1},
        "relevant_pages": [3, 39],
        "relevant_sections": ["INTRODUCTION (Part 1)"],
        "verification_notes": "Page 3 (chunk_0003) lists: 5400 Series full facepiece, 7600 Series full facepiece, RU6500 Series full facepiece."
    },
    {
        "query_id": "Q03",
        "query_text": "Quelle est la référence de la soupape d'exhalation pour le masque de la série 5400 ?",
        "query_language": "fr",
        "query_category": "A_direct_factual",
        "relevant_units": {"chunk_0151": 2, "chunk_0041": 1},
        "relevant_pages": [55, 18],
        "relevant_sections": ["PIÈCES DE RECHANGE 5400"],
        "verification_notes": "Page 55 (chunk_0151) Item 11: 770018 Soupape d'exhalation."
    },
    {
        "query_id": "Q04",
        "query_text": "What is the part number for the exhalation valve in the 5400 Series respirator?",
        "query_language": "en",
        "query_category": "A_direct_factual",
        "relevant_units": {"chunk_0041": 2, "chunk_0151": 1},
        "relevant_pages": [18, 55],
        "relevant_sections": ["REPLACEMENT PARTS 5400"],
        "verification_notes": "Page 18 (chunk_0041) Item 11: 770018 Exhalation valve."
    },
    {
        "query_id": "Q05",
        "query_text": "Quelle est la durée de la garantie offerte par Honeywell Safety Products sur ce masque respiratoire ?",
        "query_language": "fr",
        "query_category": "A_direct_factual",
        "relevant_units": {"chunk_0149": 2, "chunk_0039": 1},
        "relevant_pages": [53, 17],
        "relevant_sections": ["REMPLACEMENT DE LA LENTILLE", "WARRANTY"],
        "verification_notes": "Page 53/54 (chunk_0149) mentions 1 an à compter de la date d'expédition contre tout défaut."
    },
    {
        "query_id": "Q06",
        "query_text": "How long is the manufacturer warranty period from the date of shipment?",
        "query_language": "en",
        "query_category": "A_direct_factual",
        "relevant_units": {"chunk_0039": 2, "chunk_0149": 1},
        "relevant_pages": [17, 53],
        "relevant_sections": ["WARRANTY (Part 1)"],
        "verification_notes": "Page 17 (chunk_0039) explicitly states Honeywell warrants the product for one year from date of shipment."
    },

    # B. Paraphrased Factual Lookup (French & English)
    {
        "query_id": "Q07",
        "query_text": "Est-il autorisé d'utiliser ces appareils respiratoires si l'on porte une barbe ou des favoris épais ?",
        "query_language": "fr",
        "query_category": "B_paraphrased_factual",
        "relevant_units": {"chunk_0112": 2, "chunk_0011": 1},
        "relevant_pages": [41, 5],
        "relevant_sections": ["LIMITATIONS DE SANTÉ (Part 1)"],
        "verification_notes": "Page 41 (chunk_0112) states beard or facial hair prevents a good facepiece seal and is prohibited."
    },
    {
        "query_id": "Q08",
        "query_text": "Can a worker with facial hair or sideburns wear the respirator safely?",
        "query_language": "en",
        "query_category": "B_paraphrased_factual",
        "relevant_units": {"chunk_0011": 2, "chunk_0112": 1},
        "relevant_pages": [5, 41],
        "relevant_sections": ["HEALTH LIMITATIONS (Part 1)"],
        "verification_notes": "Page 5 (chunk_0011) states you should not wear respirator if facial hair interferes with the seal."
    },
    {
        "query_id": "Q09",
        "query_text": "Peut-on désinfecter et nettoyer la pièce faciale avec des solvants puissants ou des dérivés pétroliers ?",
        "query_language": "fr",
        "query_category": "B_paraphrased_factual",
        "relevant_units": {"chunk_0130": 2, "chunk_0147": 1},
        "relevant_pages": [48, 53],
        "relevant_sections": ["ENLEVER LE RESPIRATEUR (Part 1)", "REMPLACEMENT DE LA LENTILLE"],
        "verification_notes": "Page 48/53 warns against using solvents which degrade elastomeric parts and polycarbonate lens."
    },
    {
        "query_id": "Q10",
        "query_text": "Is it safe to wash the facepiece or lens using organic chemical solvents?",
        "query_language": "en",
        "query_category": "B_paraphrased_factual",
        "relevant_units": {"chunk_0027": 2, "chunk_0037": 1},
        "relevant_pages": [12, 16],
        "relevant_sections": ["CLEANING YOUR FACEPIECE", "Page 16 (Part 3)"],
        "verification_notes": "Page 12/16 warns that solvents damage facepiece rubber and make polycarbonate susceptible to cracking."
    },
    {
        "query_id": "Q11",
        "query_text": "Quels produits nettoyants sont préconisés pour l'entretien régulier du masque ?",
        "query_language": "fr",
        "query_category": "B_paraphrased_factual",
        "relevant_units": {"chunk_0131": 2, "chunk_0029": 1},
        "relevant_pages": [48, 12],
        "relevant_sections": ["ENLEVER LE RESPIRATEUR (Part 2)"],
        "verification_notes": "Page 48 (chunk_0131) specifies mild detergent or Honeywell cleaner-sanitizer."
    },

    # C. Procedure / Step-by-Step Lookup
    {
        "query_id": "Q12",
        "query_text": "Comment réaliser le test d'étanchéité à pression positive avant d'entrer en zone contaminée ?",
        "query_language": "fr",
        "query_category": "C_procedure",
        "relevant_units": {"chunk_0127": 2, "chunk_0128": 1},
        "relevant_pages": [47],
        "relevant_sections": ["AVERTISSEMENT (Part 1) - Contrôle étanchéité"],
        "verification_notes": "Page 47 explains placing palm over exhalation valve cover and exhaling gently."
    },
    {
        "query_id": "Q13",
        "query_text": "What are the exact steps to conduct a positive pressure user seal check?",
        "query_language": "en",
        "query_category": "C_procedure",
        "relevant_units": {"chunk_0024": 2, "chunk_0025": 1},
        "relevant_pages": [11],
        "relevant_sections": ["USER SEAL CHECKS (Part 1)"],
        "verification_notes": "Page 11 (chunk_0024) details covering exhalation housing with hand and blowing gently."
    },
    {
        "query_id": "Q14",
        "query_text": "Quelle est la méthode prescrite pour le contrôle d'étanchéité par pression négative avec des cartouches ?",
        "query_language": "fr",
        "query_category": "C_procedure",
        "relevant_units": {"chunk_0128": 2, "chunk_0127": 1},
        "relevant_pages": [47],
        "relevant_sections": ["AVERTISSEMENT (Part 2) - Contrôle pression négative"],
        "verification_notes": "Page 47 (chunk_0128) instructs placing palms over cartridges, inhaling gently, and holding breath for 5 to 10 seconds."
    },
    {
        "query_id": "Q15",
        "query_text": "How should a worker perform the negative pressure seal check using air-purifying cartridges?",
        "query_language": "en",
        "query_category": "C_procedure",
        "relevant_units": {"chunk_0024": 2, "chunk_0025": 1},
        "relevant_pages": [11],
        "relevant_sections": ["USER SEAL CHECKS (Part 1)"],
        "verification_notes": "Page 11 details covering cartridges with palms, inhaling gently, holding breath 5-10 seconds."
    },
    {
        "query_id": "Q16",
        "query_text": "Dans quel ordre faut-il serrer les sangles lors de la mise en place du masque facial ?",
        "query_language": "fr",
        "query_category": "C_procedure",
        "relevant_units": {"chunk_0122": 2, "chunk_0120": 1},
        "relevant_pages": [43],
        "relevant_sections": ["2 - INSTRUCTIONS SPÉCIALES (Part 3)"],
        "verification_notes": "Page 43 specifies starting with lower neck straps first, then tightening upper temple straps."
    },
    {
        "query_id": "Q17",
        "query_text": "What is the recommended sequence for tightening the head harness straps when donning?",
        "query_language": "en",
        "query_category": "C_procedure",
        "relevant_units": {"chunk_0020": 2, "chunk_0019": 1},
        "relevant_pages": [7],
        "relevant_sections": ["WARNING (Part 2) - Putting on respirator"],
        "verification_notes": "Page 7 states adjust lower neck straps first, then pull upper temple straps evenly."
    },
    {
        "query_id": "Q18",
        "query_text": "Procédure de remplacement de la lentille et du cerclage sur les masques 5400 et 7600.",
        "query_language": "fr",
        "query_category": "C_procedure",
        "relevant_units": {"chunk_0146": 2, "chunk_0147": 1},
        "relevant_pages": [53],
        "relevant_sections": ["REMPLACEMENT DE LA LENTILLE ET DU SERRAGE"],
        "verification_notes": "Page 53 describes unscrewing lens clamp screws, removing clamps, and inserting new lens into facepiece groove."
    },
    {
        "query_id": "Q19",
        "query_text": "What is the procedure for disassembling and cleaning the RU6500 facepiece components?",
        "query_language": "en",
        "query_category": "C_procedure",
        "relevant_units": {"chunk_0030": 2, "chunk_0027": 1},
        "relevant_pages": [13, 12],
        "relevant_sections": ["RU6500 RESPIRATOR (Page 13)"],
        "verification_notes": "Page 13 details removing oral/nasal cup, exhalation valve, and washing components."
    },

    # D. UI Control / Hardware Component Adjustment
    {
        "query_id": "Q20",
        "query_text": "Comment régler le harnais de tête sur la série RU6500 ?",
        "query_language": "fr",
        "query_category": "D_ui_hardware_control",
        "relevant_units": {"chunk_0124": 2, "chunk_0125": 1},
        "relevant_pages": [45],
        "relevant_sections": ["Pour la série RU6500 (Part 1)"],
        "verification_notes": "Page 45 explains adjusting headnet harness straps and buckle mechanisms on RU6500."
    },
    {
        "query_id": "Q21",
        "query_text": "How do you adjust the head harness and buckles on the RU6500 full facepiece?",
        "query_language": "en",
        "query_category": "D_ui_hardware_control",
        "relevant_units": {"chunk_0022": 2, "chunk_0020": 1},
        "relevant_pages": [9, 7],
        "relevant_sections": ["Page 9 - RU6500 series donning"],
        "verification_notes": "Page 9 details harness adjustment instructions specifically for RU6500."
    },
    {
        "query_id": "Q22",
        "query_text": "Où s'insère l'écrou extérieur sur l'ensemble d'exhalation du masque 7600 ?",
        "query_language": "fr",
        "query_category": "D_ui_hardware_control",
        "relevant_units": {"chunk_0146": 2, "chunk_0152": 1},
        "relevant_pages": [53, 56],
        "relevant_sections": ["REMPLACEMENT DE LA LENTILLE", "PIÈCES DE RECHANGE 7600"],
        "verification_notes": "Page 53 and 56 mention outer nut 80862-H5 on exhalation assembly."
    },

    # E. Warning / Safety / Caution Lookup
    {
        "query_id": "Q23",
        "query_text": "Peut-on utiliser ce respirateur dans une atmosphère contenant moins de 19,5 % d'oxygène ?",
        "query_language": "fr",
        "query_category": "E_warning_safety",
        "relevant_units": {"chunk_0108": 2, "chunk_0114": 1},
        "relevant_pages": [40, 41],
        "relevant_sections": ["AVERTISSEMENT (Part 2)"],
        "verification_notes": "Page 40 explicitly warns not to use in atmospheres with less than 19.5% oxygen (oxygen deficient)."
    },
    {
        "query_id": "Q24",
        "query_text": "Can this air-purifying respirator be worn in oxygen-deficient environments containing less than 19.5% oxygen?",
        "query_language": "en",
        "query_category": "E_warning_safety",
        "relevant_units": {"chunk_0007": 2, "chunk_0013": 1},
        "relevant_pages": [4, 5],
        "relevant_sections": ["WARNING (Part 2)"],
        "verification_notes": "Page 4 explicitly warns against use in oxygen-deficient atmospheres containing less than 19.5% oxygen."
    },
    {
        "query_id": "Q25",
        "query_text": "Que doit faire immédiatement l'utilisateur s'il ressent des vertiges, une irritation ou des difficultés à respirer ?",
        "query_language": "fr",
        "query_category": "E_warning_safety",
        "relevant_units": {"chunk_0111": 2, "chunk_0107": 1},
        "relevant_pages": [40],
        "relevant_sections": ["AVERTISSEMENT (Part 5)"],
        "verification_notes": "Page 40 instructs to leave the contaminated area immediately if breathing becomes difficult, dizziness, or irritation occurs."
    },
    {
        "query_id": "Q26",
        "query_text": "What action must a worker take immediately if they detect contaminant odor or experience dizziness?",
        "query_language": "en",
        "query_category": "E_warning_safety",
        "relevant_units": {"chunk_0010": 2, "chunk_0006": 1},
        "relevant_pages": [4],
        "relevant_sections": ["WARNING (Part 5)"],
        "verification_notes": "Page 4 states: leave contaminated area immediately if you smell/taste contaminant or experience dizziness."
    },
    {
        "query_id": "Q27",
        "query_text": "Est-il permis d'utiliser cet appareil dans des atmosphères immédiatement dangereuses pour la vie ou la santé (DIVS / IDLH) ?",
        "query_language": "fr",
        "query_category": "E_warning_safety",
        "relevant_units": {"chunk_0114": 2, "chunk_0108": 1},
        "relevant_pages": [41, 40],
        "relevant_sections": ["LIMITATIONS DE SANTÉ (Part 3)"],
        "verification_notes": "Page 41 prohibits use in atmospheres Immediately Dangerous to Life or Health (IDLH / DIVS)."
    },
    {
        "query_id": "Q28",
        "query_text": "Is this respirator certified for use in IDLH (Immediately Dangerous to Life or Health) conditions?",
        "query_language": "en",
        "query_category": "E_warning_safety",
        "relevant_units": {"chunk_0013": 2, "chunk_0007": 1},
        "relevant_pages": [5, 4],
        "relevant_sections": ["HEALTH LIMITATIONS (Part 3)"],
        "verification_notes": "Page 5 explicitly warns: Do not use in IDLH atmospheres."
    },

    # F. Numeric Value / Setting / Threshold Lookup
    {
        "query_id": "Q29",
        "query_text": "Quelle est la température maximale de l'eau autorisée pour laver le masque de protection ?",
        "query_language": "fr",
        "query_category": "F_numeric_setting",
        "relevant_units": {"chunk_0131": 2, "chunk_0029": 1},
        "relevant_pages": [48, 12],
        "relevant_sections": ["ENLEVER LE RESPIRATEUR (Part 2)"],
        "verification_notes": "Page 48 states water temperature must not exceed 43°C (110°F)."
    },
    {
        "query_id": "Q30",
        "query_text": "What is the maximum allowable wash water temperature when cleaning facepiece components?",
        "query_language": "en",
        "query_category": "F_numeric_setting",
        "relevant_units": {"chunk_0029": 2, "chunk_0131": 1},
        "relevant_pages": [12, 48],
        "relevant_sections": ["CLEANING YOUR FACEPIECE (Part 3)"],
        "verification_notes": "Page 12 specifies water temperature not exceeding 110°F (43°C)."
    },
    {
        "query_id": "Q31",
        "query_text": "Quelle est la température de stockage maximale à ne pas dépasser pour éviter la déformation du masque ?",
        "query_language": "fr",
        "query_category": "F_numeric_setting",
        "relevant_units": {"chunk_0148": 2, "chunk_0038": 1},
        "relevant_pages": [53, 16],
        "relevant_sections": ["REMPLACEMENT DE LA LENTILLE (Part 3)"],
        "verification_notes": "Page 53 warns not to expose to temperatures exceeding 60°C (140°F) to avoid distortion."
    },
    {
        "query_id": "Q32",
        "query_text": "What is the maximum storage temperature limit specified to prevent facepiece rubber distortion?",
        "query_language": "en",
        "query_category": "F_numeric_setting",
        "relevant_units": {"chunk_0038": 2, "chunk_0148": 1},
        "relevant_pages": [16, 53],
        "relevant_sections": ["Page 16 (Part 4) - Storage"],
        "verification_notes": "Page 16 specifies temperatures above 140°F (60°C) may distort the facepiece."
    },
    {
        "query_id": "Q33",
        "query_text": "Pendant combien de secondes l'utilisateur doit-il retenir sa respiration lors du test d'étanchéité négatif ?",
        "query_language": "fr",
        "query_category": "F_numeric_setting",
        "relevant_units": {"chunk_0128": 2, "chunk_0024": 1},
        "relevant_pages": [47, 11],
        "relevant_sections": ["AVERTISSEMENT (Part 2) - Contrôle étanchéité"],
        "verification_notes": "Page 47 specifies holding breath for 5 to 10 seconds."
    },

    # G. Technical Terminology / Acronym Lookup
    {
        "query_id": "Q34",
        "query_text": "Que signifie le sigle ESLI et sur quels types de cartouches se trouve-t-il ?",
        "query_language": "fr",
        "query_category": "G_technical_acronym",
        "relevant_units": {"chunk_0108": 2, "chunk_0007": 1},
        "relevant_pages": [40, 4],
        "relevant_sections": ["AVERTISSEMENT (Part 2)"],
        "verification_notes": "Page 40 and 4 describe ESLI: End-of-Service-Life Indicator for gas and vapor cartridges."
    },
    {
        "query_id": "Q35",
        "query_text": "What does ESLI stand for and how should cartridges with an ESLI be monitored?",
        "query_language": "en",
        "query_category": "G_technical_acronym",
        "relevant_units": {"chunk_0007": 2, "chunk_0026": 1},
        "relevant_pages": [4, 11],
        "relevant_sections": ["WARNING (Part 2)", "USER SEAL CHECKS"],
        "verification_notes": "Page 4 and 11 define End-of-Service-Life Indicator (ESLI)."
    },
    {
        "query_id": "Q36",
        "query_text": "Quels sont les organismes de certification et normes mentionnés pour l'homologation de ces masques ?",
        "query_language": "fr",
        "query_category": "G_technical_acronym",
        "relevant_units": {"chunk_0104": 2, "chunk_0003": 1},
        "relevant_pages": [39, 3],
        "relevant_sections": ["INTRODUCTION (Part 2)"],
        "verification_notes": "Page 39 mentions NIOSH, AS/NZS (Australie/Nouvelle-Zélande), OSHA, CSA."
    },
    {
        "query_id": "Q37",
        "query_text": "Quelle est la référence du kit araignée N750038 et à quoi sert-il ?",
        "query_language": "fr",
        "query_category": "G_technical_acronym",
        "relevant_units": {"chunk_0115": 2, "chunk_0014": 1},
        "relevant_pages": [41, 5],
        "relevant_sections": ["LIMITATIONS DE SANTÉ (Part 4)"],
        "verification_notes": "Page 41 mentions ref N750038 (araignée / spider adapter) used for prescription spectacles without breaking facepiece seal."
    },

    # H. Component / Feature Identification
    {
        "query_id": "Q38",
        "query_text": "Quelle est la référence de la lentille pelable de protection pour la visière du masque 7600 ?",
        "query_language": "fr",
        "query_category": "H_component_id",
        "relevant_units": {"chunk_0154": 2, "chunk_0043": 1},
        "relevant_pages": [56, 19],
        "relevant_sections": ["PIÈCES DE RECHANGE 7600 (Part 3)"],
        "verification_notes": "Page 56 (chunk_0154) lists 80836A Lentille pelable (peel-off lens covers)."
    },
    {
        "query_id": "Q39",
        "query_text": "What is the part number for peel-off lens covers used on the 7600 full facepiece?",
        "query_language": "en",
        "query_category": "H_component_id",
        "relevant_units": {"chunk_0043": 2, "chunk_0154": 1},
        "relevant_pages": [19, 56],
        "relevant_sections": ["Page 19 (Part 2) - Replacement parts 7600"],
        "verification_notes": "Page 19 lists 80836A Peel-off lens (three peel-off lenses)."
    },
    {
        "query_id": "Q40",
        "query_text": "Quelle pièce porte le numéro 80798 dans la nomenclature du masque 5400 ?",
        "query_language": "fr",
        "query_category": "H_component_id",
        "relevant_units": {"chunk_0151": 2, "chunk_0041": 1},
        "relevant_pages": [55, 18],
        "relevant_sections": ["PIÈCES DE RECHANGE 5400"],
        "verification_notes": "Page 55 Item 2 & 3: 80798 Pinces de lentilles, supérieures et inférieures (Lens clamps)."
    },
    {
        "query_id": "Q41",
        "query_text": "What component corresponds to part number 80844A on the 5400 respirator?",
        "query_language": "en",
        "query_category": "H_component_id",
        "relevant_units": {"chunk_0041": 2, "chunk_0151": 1},
        "relevant_pages": [18, 55],
        "relevant_sections": ["REPLACEMENT PARTS 5400"],
        "verification_notes": "Page 18 Item 5: 80844A Nut, lens clamp (écrou pour pince de lentille)."
    },
    {
        "query_id": "Q42",
        "query_text": "Quelle est la référence de la pièce faciale de base en taille moyenne/large pour le modèle 5400 ?",
        "query_language": "fr",
        "query_category": "H_component_id",
        "relevant_units": {"chunk_0151": 2, "chunk_0041": 1},
        "relevant_pages": [55, 18],
        "relevant_sections": ["PIÈCES DE RECHANGE 5400"],
        "verification_notes": "Page 55 Item 1a: 54002 Masque facial de base, Med/Lrg."
    },
    {
        "query_id": "Q43",
        "query_text": "Quel kit de filet de tête correspond à la référence 702089 sur le respirateur RU6500 ?",
        "query_language": "fr",
        "query_category": "H_component_id",
        "relevant_units": {"chunk_0156": 2, "chunk_0045": 1},
        "relevant_pages": [57, 20],
        "relevant_sections": ["RU6500 (Part 2) - Pièces de rechange"],
        "verification_notes": "Page 57 lists 702089 Kit de filet de tête (headnet kit for RU6500)."
    },

    # I. Cause / Behavior Lookup
    {
        "query_id": "Q44",
        "query_text": "Pour quelle raison la lentille en polycarbonate peut-elle se fissurer ou devenir opaque ?",
        "query_language": "fr",
        "query_category": "I_cause_behavior",
        "relevant_units": {"chunk_0147": 2, "chunk_0148": 1},
        "relevant_pages": [53],
        "relevant_sections": ["REMPLACEMENT DE LA LENTILLE (Part 2)"],
        "verification_notes": "Page 53 states polycarbonate lens is damaged by organic solvents and temperatures above 60°C."
    },
    {
        "query_id": "Q45",
        "query_text": "Why must the respirator never be stored in direct sunlight or extreme temperature?",
        "query_language": "en",
        "query_category": "I_cause_behavior",
        "relevant_units": {"chunk_0038": 2, "chunk_0037": 1},
        "relevant_pages": [16],
        "relevant_sections": ["Page 16 (Part 4) - Storage"],
        "verification_notes": "Page 16 explains heat and UV distort rubber sealing edges, preventing airtight fit."
    },
    {
        "query_id": "Q46",
        "query_text": "Quelle anomalie peut empêcher la soupape d'exhalation de se fermer correctement ?",
        "query_language": "fr",
        "query_category": "I_cause_behavior",
        "relevant_units": {"chunk_0117": 2, "chunk_0116": 1},
        "relevant_pages": [42],
        "relevant_sections": ["Page 42 (Part 2) - Inspection"],
        "verification_notes": "Page 42 mentions dirt, dust, cracks, distortion or tears on valve seat or valve preventing tight seal."
    },

    # J. Cross-Lingual: French Question -> English Evidence (Testing Multilingual Model Retrieval)
    {
        "query_id": "Q47",
        "query_text": "Où trouver les consignes en anglais pour remplacer le joint de boîtier d'exhalation sur le 5400 ?",
        "query_language": "fr",
        "query_category": "J_cross_lingual",
        "relevant_units": {"chunk_0041": 2, "chunk_0028": 1},
        "relevant_pages": [18, 12],
        "relevant_sections": ["REPLACEMENT PARTS 5400", "CLEANING YOUR FACEPIECE"],
        "verification_notes": "Page 18 (chunk_0041) Item 14: 54003 Gasket, and page 12 describe English exhalation housing gasket replacement."
    },
    {
        "query_id": "Q48",
        "query_text": "Quelles sont les spécifications en anglais concernant le contrôle médical et l'aptitude physique des opérateurs ?",
        "query_language": "fr",
        "query_category": "J_cross_lingual",
        "relevant_units": {"chunk_0011": 2, "chunk_0012": 1},
        "relevant_pages": [5],
        "relevant_sections": ["HEALTH LIMITATIONS (Part 1)"],
        "verification_notes": "Page 5 (chunk_0011) in English specifies physician medical certification before wearing respirator."
    },
    {
        "query_id": "Q49",
        "query_text": "Quelles instructions en anglais détaillent l'inspection visuelle des connecteurs de cartouches avant utilisation ?",
        "query_language": "fr",
        "query_category": "J_cross_lingual",
        "relevant_units": {"chunk_0017": 2, "chunk_0018": 1},
        "relevant_pages": [6],
        "relevant_sections": ["INSPECTION (Part 3)"],
        "verification_notes": "Page 6 (chunk_0017) in English instructs inspecting cartridge connectors, gaskets, and threads."
    },
    {
        "query_id": "Q50",
        "query_text": "Où se trouve dans la section anglaise le tableau de pièces de rechange de la série 7600 ?",
        "query_language": "fr",
        "query_category": "J_cross_lingual",
        "relevant_units": {"chunk_0042": 2, "chunk_0043": 1},
        "relevant_pages": [19],
        "relevant_sections": ["Page 19 (Part 1) - 7600 replacement parts"],
        "verification_notes": "Page 19 (chunk_0042) contains English replacement parts table for 7600."
    },
    {
        "query_id": "Q51",
        "query_text": "Quels sont les avertissements de sécurité en anglais relatifs aux atmosphères déficientes en oxygène ?",
        "query_language": "fr",
        "query_category": "J_cross_lingual",
        "relevant_units": {"chunk_0007": 2, "chunk_0013": 1},
        "relevant_pages": [4, 5],
        "relevant_sections": ["WARNING (Part 2)"],
        "verification_notes": "Page 4 (chunk_0007) in English specifies oxygen deficiency threshold under 19.5%."
    },
    {
        "query_id": "Q52",
        "query_text": "Quelle est la formulation en anglais de la clause de garantie limitée Honeywell ?",
        "query_language": "fr",
        "query_category": "J_cross_lingual",
        "relevant_units": {"chunk_0039": 2, "chunk_0040": 1},
        "relevant_pages": [17],
        "relevant_sections": ["WARRANTY (Part 1)"],
        "verification_notes": "Page 17 (chunk_0039) contains the exact English limited warranty text."
    },

    # K. Longer Natural Technician-Style Troubleshooting Question
    {
        "query_id": "Q53",
        "query_text": "Je suis technicien et lors du test d'étanchéité, l'air semble fuir sur les côtés des tempes. Comment réajuster correctement le masque pour éliminer cette fuite ?",
        "query_language": "fr",
        "query_category": "K_technician_question",
        "relevant_units": {"chunk_0127": 2, "chunk_0122": 1},
        "relevant_pages": [47, 43],
        "relevant_sections": ["AVERTISSEMENT (Part 1) - Contrôle étanchéité", "2 - INSTRUCTIONS SPÉCIALES"],
        "verification_notes": "Page 47 and 43 instruct how to reposition facepiece on face, tighten temple straps evenly, and re-test."
    },
    {
        "query_id": "Q54",
        "query_text": "A technician noticed a leak around the exhalation valve during positive pressure check. What maintenance steps should be followed to inspect and fix the valve?",
        "query_language": "en",
        "query_category": "K_technician_question",
        "relevant_units": {"chunk_0024": 2, "chunk_0028": 1},
        "relevant_pages": [11, 12],
        "relevant_sections": ["USER SEAL CHECKS", "CLEANING YOUR FACEPIECE"],
        "verification_notes": "Page 11 and 12 explain inspecting exhalation valve for dirt/curling and replacing valve if defective."
    },
    {
        "query_id": "Q55",
        "query_text": "Lors de l'inspection de routine avant quart, j'observe que les soupapes d'inhalation restent collées ou déformées. Comment les nettoyer ou les changer ?",
        "query_language": "fr",
        "query_category": "K_technician_question",
        "relevant_units": {"chunk_0117": 2, "chunk_0131": 1},
        "relevant_pages": [42, 48],
        "relevant_sections": ["Page 42 (Part 2) - Inspection", "ENLEVER LE RESPIRATEUR"],
        "verification_notes": "Page 42 and 48 cover inspecting inhalation valves for curling or tears and washing in lukewarm soapy water."
    },
    {
        "query_id": "Q56",
        "query_text": "We need to reorder replacement head straps and buckles for several 5400 full masks. What exact part number must be placed on the maintenance ticket?",
        "query_language": "en",
        "query_category": "K_technician_question",
        "relevant_units": {"chunk_0041": 2, "chunk_0151": 1},
        "relevant_pages": [18, 55],
        "relevant_sections": ["REPLACEMENT PARTS 5400"],
        "verification_notes": "Page 18 Item 6: 80757 Head strap, less hardware."
    },
    {
        "query_id": "Q57",
        "query_text": "Le masque RU6500 de notre atelier présente un joint torique torique usé sur le raccord. Quelle est la référence constructeur de ce joint O-ring ?",
        "query_language": "fr",
        "query_category": "K_technician_question",
        "relevant_units": {"chunk_0156": 2, "chunk_0044": 1},
        "relevant_pages": [57, 20],
        "relevant_sections": ["RU6500 (Part 2) - Pièces de rechange"],
        "verification_notes": "Page 57 lists joint O-ring RP805004 on RU6500."
    },

    # L. Ambiguous Query Requiring Nearby Contextual Evidence
    {
        "query_id": "Q58",
        "query_text": "Contrôle d'étanchéité et fuite d'air.",
        "query_language": "fr",
        "query_category": "L_ambiguous_context",
        "relevant_units": {"chunk_0127": 2, "chunk_0128": 1},
        "relevant_pages": [47],
        "relevant_sections": ["AVERTISSEMENT (Part 1)"],
        "verification_notes": "Page 47 covers positive and negative user seal check procedures and leakage remediation."
    },
    {
        "query_id": "Q59",
        "query_text": "Seal check failure.",
        "query_language": "en",
        "query_category": "L_ambiguous_context",
        "relevant_units": {"chunk_0025": 2, "chunk_0024": 1},
        "relevant_pages": [11],
        "relevant_sections": ["USER SEAL CHECKS (Part 2)"],
        "verification_notes": "Page 11 warns if seal check fails, readjust straps or test different facepiece size."
    },
    {
        "query_id": "Q60",
        "query_text": "Nettoyage eau tiède détergent.",
        "query_language": "fr",
        "query_category": "L_ambiguous_context",
        "relevant_units": {"chunk_0131": 2, "chunk_0130": 1},
        "relevant_pages": [48],
        "relevant_sections": ["ENLEVER LE RESPIRATEUR (Part 2)"],
        "verification_notes": "Page 48 describes preparing cleaning solution with warm water and mild detergent."
    },
    {
        "query_id": "Q61",
        "query_text": "Remplacement vis cerclage.",
        "query_language": "fr",
        "query_category": "L_ambiguous_context",
        "relevant_units": {"chunk_0151": 2, "chunk_0146": 1},
        "relevant_pages": [55, 53],
        "relevant_sections": ["PIÈCES DE RECHANGE 5400", "REMPLACEMENT DE LA LENTILLE"],
        "verification_notes": "Page 55 lists screw 80843A and nut 80844A for lens clamp."
    },
    {
        "query_id": "Q62",
        "query_text": "Cartridge connector gasket.",
        "query_language": "en",
        "query_category": "L_ambiguous_context",
        "relevant_units": {"chunk_0017": 2, "chunk_0041": 1},
        "relevant_pages": [6, 18],
        "relevant_sections": ["INSPECTION (Part 3)", "REPLACEMENT PARTS 5400"],
        "verification_notes": "Page 6 and 18 describe cartridge connector gasket inspection and part reference."
    },
    {
        "query_id": "Q63",
        "query_text": "Vis de serrage 80843A.",
        "query_language": "fr",
        "query_category": "G_technical_acronym",
        "relevant_units": {"chunk_0151": 2, "chunk_0041": 1},
        "relevant_pages": [55, 18],
        "relevant_sections": ["PIÈCES DE RECHANGE 5400"],
        "verification_notes": "Page 55 item 4 lists 80843A Vis, pince de lentille."
    },
    {
        "query_id": "Q64",
        "query_text": "Pièce faciale taille Small 54002S.",
        "query_language": "fr",
        "query_category": "H_component_id",
        "relevant_units": {"chunk_0151": 2, "chunk_0041": 1},
        "relevant_pages": [55, 18],
        "relevant_sections": ["PIÈCES DE RECHANGE 5400"],
        "verification_notes": "Page 55 item 1b lists 54002S Masque facial de base, Petit."
    },
    {
        "query_id": "Q65",
        "query_text": "Peut-on utiliser le respirateur pour des nanoparticules ?",
        "query_language": "fr",
        "query_category": "E_warning_safety",
        "relevant_units": {"chunk_0109": 2, "chunk_0009": 1},
        "relevant_pages": [40, 4],
        "relevant_sections": ["AVERTISSEMENT (Part 3)"],
        "verification_notes": "Page 40 explicitly addresses exposure to particles created during nanotechnology processes."
    }
]

def main():
    out_path = r"C:\Users\ghali\Desktop\Lab_ALAMI\src\lab_alami\MAINTiDOC\data\benchmarks\embeddings\hon_ia_ppe_132074\queries.jsonl"
    with open(out_path, "w", encoding="utf-8") as f:
        for q in QUERIES_DATA:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
            
    print(f"Created {len(QUERIES_DATA)} benchmark queries with verified ground truth.")
    print(f"Saved to {out_path}")
    
    # Summary stats
    langs = {}
    cats = {}
    for q in QUERIES_DATA:
        langs[q["query_language"]] = langs.get(q["query_language"], 0) + 1
        cats[q["query_category"]] = cats.get(q["query_category"], 0) + 1
    print("Queries by language:", langs)
    print("Queries by category:", cats)

if __name__ == "__main__":
    main()


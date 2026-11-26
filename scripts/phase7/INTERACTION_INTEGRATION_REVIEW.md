# Intégration Telegram, voix, avatar et appel vidéo live — revue du projet MAINTiDOC

Cadrage du 2026-11-16 (CHG-0189), actualisé le 2026-11-21 (CHG-0201 et CHG-0202). L’appel vidéo interactif en direct est une exigence locale obligatoire de Phase 7.

La demande propriétaire couvre **l'interface MAINTiDOC commune web, desktop et mobile**, avec chat, appel vocal, appel avec avatar parlant et **appel vidéo interactif en direct (Live Video Call)**. Telegram est un canal complémentaire. L'image fournie illustre des interfaces possibles ; elle ne prescrit ni Discord, ni WhatsApp, ni Gradio, ni leur implémentation.

**État de gouvernance :** P5-S1 validé ; P5-S2 seul ouvert et réalisation en cours (CHG-0187/0188). P5-S3/S4, Phase 6 et Phase 7 non ouverts. Cette analyse préparatoire n'ouvre aucun sprint et n'approuve aucune livraison ou création de ticket. Les accords et preuves des phases 1–4 restent attachés à leurs portées historiques.

## 1. Qualification et portée de l'analyse

- **Constats statiques** : inventaire des modules, contrats, routes, documentation et tests présents. Ce ne sont pas des résultats de tests ni une certification d'exécution.
- **Demande propriétaire / cible de produit** : les nouveaux besoins sont enregistrés dans la catégorie `PROPOSED / TARGET`, origine locale explicite ; ils ne sont pas attribués au PDF. L'intention d'ajout est établie ; arbitrages techniques et périmètres d'implémentation restent à revoir avant développement.
- **Invariants hérités** : `FROM PDF / MANDATORY`, architecture §3 p.2, citations et droits §4.2 p.4, approbation/idempotence §6 p.5, incertitude §8 p.5–6, confidentialité §9 p.6–7. Application aux nouveaux canaux : `DERIVED / TARGET`, parents FR-013, FR-020–029, SEC-001–013 selon le contrôle concerné.
- **Choix de réalisation** : `PROPOSED / OPTIONAL-CANDIDATE`. Versions, quotas, durées, fournisseurs, performances et budget non mesurés : `TBD / OPEN QUESTION`.

PDF officiel relu sur les sections concernées ; SHA-256 recontrôlé : `961370e018fa7b9a1e8193e843522128e564de602e3fbec3c006d0fc6071c496`. Le PDF reste inchangé. La présente extension ne remplace pas les exigences initiales.

Revue globale des responsabilités et lecture ciblée des points d'intégration ; ce travail n'est pas un audit ligne par ligne de chaque benchmark historique. Inventaire initial : **42 fichiers Python sous `src/maintidoc`, 36 fichiers `tests/test_*.py`**, plus adaptateurs `scripts/phase1`, UI HTML/JS/CSS S2, configuration, guides, exigences et architectures privées. Aucun manifeste React/Vite/Tauri trouvé dans les sources applicatives à cet instant. Les nombres ne représentent pas des tests PASS.

## 2. Socle constaté et écarts à résoudre

| Zone | Constat vérifiable | Conséquence pour l'extension |
|---|---|---|
| Produit multiplateforme | React + TypeScript + Vite + Tauri 2 déjà retenus dans la conception privée ; frontend final absent du code | Étendre cette architecture ; aucune nouvelle décision Flutter/Electron/PWA nécessaire par défaut |
| UI actuelle | `streamlit_app.py`, `scripts/phase1/assistant_ui.py` ; UI authentifiée simple `security/web.html`, `web.js`, `web.css` en chantier S2 | Préserver ces démonstrations ; elles ne constituent pas des builds mobiles/desktop |
| Entrée sécurisée | `security/api.py:create_app`, `identity.py`, `oidc.py` ; JWT, BFF/cookie/PKCE et contrôles courants dans le chantier S2 | Réutiliser la frontière d'identité ; ne pas copier de secret BFF dans Tauri ou Telegram |
| API documentaire S2 | Routes documents/PDF/pages/questions/photos/sessions présentes conditionnellement ; `/api/v1/questions` appelle `Documentary.ask` | Base de l'adaptateur commun, sous réserve de validation S2 ; pas une API média ou de conversation complète |
| Recherche et génération | `assistant/live_workflow.py:ask_workflow`, corpus autorisé, RAG hybride, vérification des réponses, VLM local inchangé | Texte saisi ou transcrit suivent le même parcours vérifié |
| État durable | `assistant/sessions.py:SessionStore` stocke exécutions et pauses ; chaque `start` crée un nouvel identifiant | Une session d'exécution n'est pas un fil de dialogue partagé ; conversation, tours et appels nécessitent un modèle supplémentaire |
| Maintenance | Trois outils MCP et `maintenance/workflow.py:WorkflowService`, aperçu/révision/accord/idempotence locaux | Réutiliser le domaine ; ne pas exposer directement le pont propriétaire local au bot ou aux clients |
| Création HTTP | Aucune route HTTP d'approbation/création ; `Documentary.ask` impose `documentary_only=True` | La création distante est un prérequis distinct à consolider en P5-S4, pas une fonction déjà disponible |
| Ressources | `assistant/budget.py` borne modèle/MCP à 6/3 par demande ; ordonnancement GPU C=1 retenu, RTX 3070 Laptop 8 Go, RAM 32 Go | Ajouter des budgets média séparés ; ne pas contourner les compteurs du graphe ou supposer la co-résidence ASR/TTS/VLM |
| Latence historique | `LIMITATIONS.md`, CHG-0110 : 128,156–195,422 s sur quatre cas neuronaux de développement de cette révision | Signal concret de risque pour un appel ; ni mesure du code S2 courant, ni p95 général, ni preuve d'une conversation naturelle |
| Observabilité | `observability.py` exporte des événements/champs autorisés ; contenu brut exclu de l'exporteur | Ajouter explicitement les métriques média filtrées ; audio et transcriptions ne sont pas des champs libres de trace |
| Stockage | Ingestion/indexation/récupération et provenance déjà séparées | Aucun réindexage documentaire, changement d'embeddings ou adaptation VLM nécessaire pour ajouter les interfaces |
| Infrastructure | PostgreSQL/MinIO/Qdrant, services et harnais locaux existants ; aucune pile média déclarée dans la configuration applicative | Déployer média/ASR/TTS seulement après choix, mesures et cadrage d'exploitation |

**Écarts documentaires à ne pas reproduire :** plusieurs contrats privés présentent des routes conceptuelles comme un socle validé ; ils ne prouvent pas leur implémentation. L'architecture frontend décrit SSE comme candidat et ailleurs des tokens diffusés ; aujourd'hui la réponse HTTP observée est finale. Les textes privés sur JWKS seul et clients publics ne décrivent pas le BFF confidentiel avec introspection active du chantier S2. « Streamlit rejeté pour le produit final » ne signifie pas suppression de la démonstration existante. Microservices, plein fonctionnement hors ligne et télémétrie visibles dans des schémas ne deviennent pas des exigences par cette extension.

## 3. Besoins locaux et traçabilité

EXT-INT-001–009 sont des cibles locales proposées. **EXT-INT-010 est une cible obligatoire selon l’instruction du propriétaire (CHG-0201).** Les identifiants FR, SEC et AC conservent leur traçabilité propre.

| ID | Cible | Parents et invariant à conserver | Vérification future |
|---|---|---|---|
| EXT-INT-001 | Chat, voix et avatar dans la même interface web/desktop/mobile déjà prévue | CON-004 ; décision frontend locale ; FR-013 | Parcours commun sur builds et appareils réellement testés |
| EXT-INT-002 | Telegram : texte, photos et messages vocaux ; réponses sourcées | FR-013, SEC-003/004/006 | Aller-retour bot réel et refus sur source non autorisée |
| EXT-INT-003 | Reconnaissance de parole et synthèse vocale en français | Entrée française PDF §2 p.1 ; audio = extension locale | Identifiants, unités et négations techniques correctement restitués ou clarifiés |
| EXT-INT-004 | Appel vocal : écouter, parler, interrompre, muet, raccrocher | SEC-002/011 ; limites PDF §9 p.7 | Permissions/refus, interruption, perte réseau et fin de capture |
| EXT-INT-005 | Appel avec avatar animé synchronisé à la réponse | FR-013 et règles d'incertitude §8 | Avatar lit la réponse vérifiée, abstention comprise, sans nouvelle génération factuelle |
| EXT-INT-006 | Même identité et reprise autorisée des conversations entre appareils/canaux | SEC-003/004/005 ; ADR-025/029/030 | Reprise par propriétaire seulement, révocation et liaison Telegram réversible |
| EXT-INT-007 | Citations et contenu exact du ticket accessibles pendant l'appel | FR-013, FR-022–024, SEC-009/010 | Consultation des preuves ; modification du brouillon invalide l'accord |
| EXT-INT-008 | Préserver le cœur documentaire, le VLM et les trois outils MCP | CON-001–003, FR-020/021/024 ; ADR-020/021 | Même garde d'accès, référence et idempotence quel que soit le canal |
| EXT-INT-009 | Gérer confidentialité, ressources et modes dégradés des médias | SEC-001/002/007/008/011/012 | Pas de contenu brut dans logs, quotas, nettoyage, repli texte sans faux succès |
| EXT-INT-010 | Appel vidéo en direct sur web, desktop et mobile avec caméra opérateur, dialogue oral en français et réponse vérifiée avec citations | Instruction propriétaire CHG-0201. Parents FR-013 et SEC-001/002/011 | Montrer l’équipement en cours d’appel, poser une question orale et recevoir une réponse parlée sourcée. Vérifier le lien entre images et tour, les interruptions et la fin de capture. |

L’opérateur montre l’équipement pendant l’appel. Les images utiles sont associées au tour oral courant. Un cadrage insuffisant conduit à une clarification. WebRTC, traitement OCR/VLM et règles d’échantillonnage (1–2 images/s ou changement de cadrage) sont des pistes à comparer. L’enregistrement d’appel est désactivé par défaut et les images d’analyse sont transitoires. La conservation explicite d’une image dans un ticket reste à instruire avec la politique de stockage et le contrat de ticket.

## 4. Architecture d'intégration recommandée

**`PROPOSED / OPTIONAL-CANDIDATE` : un cœur métier, plusieurs adaptateurs ; contrôle applicatif séparé du transport média.** Conserver le frontend React/Vite/Tauri déjà prévu. Introduire une abstraction de transport pour évaluer WebRTC, avec LiveKit candidat et non dépendance sélectionnée. Un moteur conversationnel fourni par un prestataire ne remplace pas LangGraph/RAG.

```mermaid
flowchart TD
    UI[Interface React partagée : Web et Tauri Desktop/Mobile] --> API[FastAPI : identité, accès, conversations et appels]
    TG[Telegram : messages et fichiers] --> BOT[Adaptateur Telegram : liaison et dédoublonnage]
    BOT --> API
    UI <-->|Média autorisé par FastAPI| RTC[Transport audio/vidéo candidat]
    RTC --> STT[Transcription et gestion des tours]
    RTC --> VID[Images caméra échantillonnées et liées au tour]
    VID --> API
    STT --> API
    BOT -->|Vocal enregistré| STT
    API --> CORE[LangGraph existant : RAG, VLM, vérification et MCP]
    CORE --> FINAL[Réponse finale vérifiée et réautorisée]
    FINAL --> UI
    FINAL --> BOT
    FINAL --> TTS[Synthèse vocale]
    TTS --> RTC
    TTS --> BOT
    TTS --> AV[Avatar navigateur ou fournisseur candidat]
    AV --> UI
```

La flèche directe UI ↔ média est **une exception technique bornée à documenter** aux formulations historiques « tout passe par la Gateway ». Authentification, droits, conversations, décision d'outil, sources et approbation restent dans MAINTiDOC. Aucun accès client direct à MCP, VLM, Qdrant, PostgreSQL ou MinIO. Endpoints média explicitement autorisés, CSP et permissions natives à adapter ; aucune ouverture réseau générale.

### Points d'intégration et modules futurs

| Élément | Réutilisation | Ajout envisagé, non créé |
|---|---|---|
| Service applicatif documentaire | `Documentary.scoped`, `ask_workflow`, `public_result`, gardes actuelles | Façade commune indépendante du canal ; extraction progressive de la dépendance à `scripts/phase1/assistant_service.py` |
| Frontend | Architecture `features/*`, `shared/api`, `shared/platform` déjà décrite | `features/assistant/call`, adaptateurs micro/caméra/sortie audio, vue avatar, états média sans seconde application |
| Canaux | Identité serveur et politique documentaire | `channels/telegram` candidat : ingestion bot, liaison de compte, politique de sortie par canal |
| Voix | Question française et contrat de réponse vérifiée | `interaction/speech` candidat : ASR, TTS, détection de parole et annulation |
| Appel | Cycle de session authentifiée | `interaction/calls` candidat : salle privée, bail d'accès, événements ordonnés, révocation et arrêt |
| Fil de conversation | Checkpoints et pauses existants | Enveloppe conversation/tour séparée des exécutions existantes ; références aux runs sans réécrire l'historique |
| Maintenance distante | `WorkflowService`, aperçu/révision/digest/reçu | Adaptateur par identité réellement authentifiée après consolidation sensible P5 ; aucun singleton `local_owner` |

Les noms de dossiers sont des propositions, pas des exigences du PDF. Aucun nouveau microservice n'est imposé ; des modules isolés dans l'application existante peuvent suffire. Un worker média séparé est une option d'isolation des ressources à mesurer.

### Contrats à concevoir avant code

- **Conversation** : propriétaire serveur, `conversation_id`, tours ordonnés et révisions, pièces jointes autorisées, références vers exécutions et sources. L'identifiant ne confère aucun droit. Historique utile au raisonnement borné, recontrôlé et traité comme données ; aucun recyclage aveugle des anciens prompts/checkpoints.
- **Tour.** Prévoir un identifiant de requête pour le dédoublonnage, le texte saisi ou transcrit, les références transitoires aux images utiles, l’état d’exécution et la réponse vérifiée. Le serveur rattache les images à l’appel et au tour. Il ignore les images et résultats dépassés. Le passage entre appareils ne rejoue ni calcul ni création.
- **Appel** : identifiant opaque, conversation liée, propriétaire, mode, état et bail ; jeton média minimal, obtenu après autorisation, distinct d'un JWT Keycloak et d'un jeton d'approbation MCP. Aucune clé de signature côté client.
- **Événement média** : `call_id`, `turn_id`, numéro de séquence, type et référence de réponse vérifiée. États de transport, génération et accord humain distincts. Un résultat tardif d'un ancien tour ne doit pas être lu sur le suivant.
- **Liaison Telegram** : identifiant numérique Telegram validé et sujet Keycloak associés côté serveur via connexion MAINTiDOC et challenge à usage unique. Nom public, numéro déclaré, champ client ou identifiant de chat seuls ne sont pas une authentification MAINTiDOC.
- **Routes** : les routes S2 présentes restent la référence constatée. Les familles `/api/v1/conversations`, `/api/v1/calls`, liaison Telegram et webhook sont **conceptuelles, non implémentées** ; méthodes, schémas, erreurs et versions seront arrêtés avant leur sprint. Ne pas présenter `/api/v1/assistant/query` du document historique comme endpoint actuellement livré.

### Identité web, native et Telegram

P5-S2 utilise un BFF confidentiel, cookies opaques et jetons serveur chiffrés ; il ne prouve pas un flux natif Tauri. Pour desktop/mobile, revoir navigateur système, redirections exactes, PKCE, stockage et déconnexion selon chaque plateforme. Aucun secret de client confidentiel dans les binaires. Le même sujet serveur peut avoir plusieurs sessions avec politiques explicites ; déconnecter une session, délier Telegram et révoquer tous les appareils sont des opérations différentes à définir.

Le bot est un adaptateur technique : il n'hérite pas d'un compte propriétaire universel. Toute demande est rattachée à un utilisateur encore actif et à ses permissions courantes. Une Mini App éventuelle valide `initData` côté serveur, sa fraîcheur et le lien MAINTiDOC ; elle n'est pas nécessaire pour le premier connecteur Telegram. [Validation Telegram](https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app).

## 5. Comportement utilisateur sur les trois plateformes

**`PROPOSED / TARGET`**, parents EXT-INT-001/004/005/007/010. Garder `/app/assistant` comme espace unique ; boutons « Chat », « Appel vocal », « Appel avec avatar », « Appel vidéo live ». Panneau d'appel ou viewport vidéo au sein de l'assistant, pas une nouvelle navigation principale obligatoire. Conserver conversation, équipement et sources lors d'un changement de mode.

| Support | Présentation proposée | Preuve nécessaire |
|---|---|---|
| Mobile Tauri | Vue d'appel vidéo/vocal adaptée au petit écran (caméra plein écran, avatar PIP, bascule caméra avant/arrière) ; muet/raccrocher persistants ; sources et ticket en tiroir accessible | Micro/caméra autorisés/refusés, mise en arrière-plan, écran verrouillé, interruption système et reprise sur appareils réels |
| Desktop Tauri | Viewport vidéo/avatar/appel dans l'espace assistant ; fil et preuves dockés côte à côte ; choix périphérique (webcam/micro) | WebView du système, permissions OS, débranchement casque/caméra, écho et reprise après veille |
| Web | Mêmes composants responsives ; affichage vidéo WebRTC et démarrage audio après geste utilisateur | HTTPS, permission navigateur, flux vidéo/audio WebRTC, réseau et compatibilité des versions retenues |
| Telegram | Conversation privée liée ; texte/photo/vocal ; citations ou accès au détail dans MAINTiDOC ; bouton d'ouverture de l'application web pour l'appel vidéo | Bot réel, entrée dédoublonnée, déliaison, politique de divulgation et retour au même fil autorisé |

L'avatar sortant peut fonctionner sans caméra utilisateur. Il représente une voix d'assistance documentaire ; son apparence ne prouve ni présence humaine ni diagnostic garanti. Un mode texte/transcription reste disponible si l'audio est refusé ou indisponible.

États proposés : `idle → requesting_permission → connecting → listening → processing → speaking → listening`, avec sorties `interrupted`, `reconnecting`, `ended`, `failed`. « Recherche en cours » est un état, jamais un pourcentage ou une réponse technique fabriquée.

**Réponse orale :** lire d'abord la réponse finale vérifiée ; afficher les citations correspondantes. Toute reformulation doit conserver unités, nombres, négations, incertitudes et exclusions. Premier incrément recommandé : aucune seconde génération LLM de résumé vocal. Le flux token-par-token brut n'est pas une réponse autorisée à prononcer. Un futur flux par segments nécessiterait vérification et autorisation de chaque segment avant émission.

**Interruption :** couper immédiatement TTS et animation ; invalider l'ancienne sortie par numéro de tour. Annuler le travail automatique si encore annulable et conserver son état réel. Raccrocher n'annule pas rétroactivement un ticket déjà créé. Aucun effet sensible ne doit être rejoué à la reconnexion.

**Ticket pendant l'appel :** afficher l'intégralité de l'aperçu et de sa révision ; premier choix proposé : confirmation visuelle explicite dans MAINTiDOC, même si l'appel continue. Un « oui » transcrit ou une phrase « crée le ticket » ne vaut pas cette confirmation. L'interface capture un geste ; le serveur vérifie l'identité, le contenu courant, l'accord et l'idempotence. Un éventuel parcours de confirmation Telegram serait une décision et une démonstration séparées, non activées par ce cadrage.

## 6. Sécurité, confidentialité et cycle des médias

**Héritage `FROM PDF / MANDATORY`** §4.2 p.4, §6 p.5, §9 p.6–7 ; mesures nouvelles `DERIVED / TARGET`, parents SEC-001–012.

1. Préfiltrer et réautoriser la réponse avant affichage **et avant lecture audio**. Contrôler à nouveau l'accès aux sources et à la reprise du fil ; ne pas conserver une réponse devenue interdite dans une file TTS.
2. Salle d'appel privée liée à la session, permissions publication/lecture minimales, plafonds et durée explicités. Revalider l'identité pendant l'appel, fermer média et files de sortie sur révocation/déconnexion, refuser renouvellement et reconnexion non autorisés.
3. Ne pas confondre expiration d'un jeton de connexion média et arrêt effectif d'un participant déjà connecté. En LiveKit auto-hébergé, retirer un participant ne révoque pas son jeton existant : définir contrôle d'admission/reconnexion, rotation des salles si nécessaire et arrêt serveur. Un TTL court seul ne prouve pas la révocation. **Point bloquant du choix média jusqu'à preuve réelle.** [Jetons et cycle LiveKit](https://docs.livekit.io/frontends/reference/tokens-grants/).
4. Micro/caméra uniquement après geste et permission ; indicateurs de capture visibles ; arrêter les pistes et libérer les buffers à la fin. Ne pas réactiver automatiquement la caméra à la reconnexion. Les capacités Tauri, permissions WebView et permissions OS sont des couches distinctes à tester. [Capacités Tauri](https://v2.tauri.app/security/capabilities/).
5. Proposition : audio/vidéo de transport transitoires, pas d'enregistrement d'appel par défaut. Politique explicite pour transcriptions, messages vocaux, fichiers temporaires, conversations et sauvegardes : finalité, durée, chiffrement et purge à décider. Un historique utilisateur autorisé n'est pas un journal technique brut.
6. Logs/observabilité : codes, durées, compteurs, références pseudonymisées ; pas d'audio, transcription, photo, texte de manuel ou jeton dans traces/prompts de transport. Vérifier aussi logs d'accès, SDK média et prestataires ; les garanties de l'exporteur existant ne couvrent pas ces nouveaux composants.
7. Telegram et prestataires externes reçoivent les données qui leur sont transmises. Avant activation : autorisation d'export par document/canal et information utilisateur. Une révocation MAINTiDOC ne peut pas effacer les copies déjà reçues ou transférées. Premier choix prudent proposé : liens protégés plutôt qu'envoi automatique de PDF/pages complets ; même le texte d'une réponse constitue une divulgation à encadrer.
8. Bot token, clés média/ASR/TTS/avatar uniquement côté serveur et injectés à l'exécution. Réception webhook : secret Telegram vérifié, origine applicative et dédoublonnage durable des `update_id` ; long polling possible pour une démonstration locale. Ne pas accepter des URLs de pièces jointes arbitraires ni récupérer des chemins internes depuis des données utilisateur. [Bot API](https://core.telegram.org/bots/api).
9. Fichiers audio : limite d'octets **et** de durée décodée, format réel, coût de décodage, nettoyage et concurrence ; valeurs ouvertes. Texte transcrit et sorties d'avatar/prestataire sont des données non fiables. Rejouer les attaques d'injection, dont commandes issues du bruit ambiant ; pas d'autorité acquise par la voix.
10. Préserver l'approbation/idempotence du domaine. Dédoublonner les mises à jour Telegram, les tours et les créations à leurs niveaux respectifs ; un identifiant d'update Telegram n'est pas une clé d'approbation MCP.

L'exception média nécessite une CSP explicite (`connect-src`, `media-src` et ressources locales strictement nécessaires), liste de destinations et permissions de capture adaptées. Elle ne justifie ni wildcard réseau, ni chargement de scripts arbitraires. La politique S2 courante est limitée à l'origine et n'est pas une configuration média prête. [CSP Tauri](https://v2.tauri.app/security/csp/).

## 7. Choix à comparer avant sélection

### Transport de l'appel

| Option candidate | Intérêt ici | Coût/complexité/limite | Statut |
|---|---|---|---|
| LiveKit auto-hébergé | Transport WebRTC, salles et intégrations disponibles ; maîtrise du déploiement | Exploitation réseau/TURN, certificats, supervision et révocation à construire/tester ; coût matériel/bande passante non nul | Candidat recommandé à évaluer, non sélectionné |
| LiveKit Cloud | Réduit l'exploitation du serveur média ; intégrations similaires | Coûts d'usage et exposition à un tiers ; conditions, rétention et budget à examiner | Alternative candidate |
| WebRTC assemblé directement | Contrôle fin et dépendance plateforme réduite | Signalisation, TURN, reprise et contrôle d'accès à maintenir ; effort supérieur possible | Alternative technique à chiffrer |

Les tarifs, versions compatibles, licences des dépendances et dimensionnements seront vérifiés au moment du choix ; aucune estimation monétaire ou capacité simultanée inventée. Pas de nouveau Kubernetes ou découpage obligatoire. [Auto-hébergement LiveKit](https://docs.livekit.io/transport/self-hosting/).

### Parole et avatar

| Option candidate | Intérêt | Limite/validation |
|---|---|---|
| ASR/TTS locaux, CPU en première hypothèse | Conserve la maîtrise du contenu et évite une co-résidence GPU supposée | Français technique, charge CPU/RAM et vitesse à mesurer ; moteurs/licences/voix ouverts |
| ASR/TTS externes | Évite certaines contraintes locales et permet une comparaison | Frais et confidentialité ; activation conditionnée aux données autorisées, budget et mesures |
| Avatar 2D/3D animé dans le client | Cohérent avec React/Tauri ; pas de générateur vidéo neuronal supplémentaire côté serveur | Coût client, synchronisation labiale et accessibilité à vérifier ; réalisme limité |
| Avatar vidéo réaliste via prestataire | Intégrations temps réel existantes | Dépendance, frais, données exposées, latence et capacité de ne lire que l'audio validé à vérifier |

Recommandation de départ, **pas sélection** : voix fonctionnelle puis avatar animé léger ; comparer un fournisseur réaliste uniquement si le rendu recherché le justifie. [Intégrations avatar LiveKit](https://docs.livekit.io/agents/models/avatar/).

VLM Qwen3.5-4B Q8_0 conservé ; aucune adaptation VLM ou entraînement de voix/avatar ajouté. Tous les **nouveaux poids et caches non VLM** doivent respecter la politique locale `D:\models` (ASR/TTS compris), sans téléchargement automatique sur C:. Aucun modèle téléchargé par cette revue. Préserver C=1 et mesurer chaque combinaison ; le GPU client pour afficher un avatar ne garantit pas la capacité GPU serveur.

Tauri exige les outils de compilation par plateforme ; les builds iOS/macOS demandent l'environnement Apple approprié. Le Windows disponible ne prouve pas ces builds. Les permissions média et WebRTC restent à éprouver sur les WebViews réelles ; ne pas annoncer une couverture complète Android/iOS/macOS/Linux sans résultats. [Prérequis Tauri](https://v2.tauri.app/start/prerequisites/).

## 8. Validation à ajouter, sans résultat fabriqué

**Critères dérivés / TARGET**, parents EXT-INT-001–010 et invariants du PDF. Scénarios de vérification à exécuter en Phase 7.

| Groupe | Cas et oracle essentiels |
|---|---|
| Identité | Liaison bot au bon sujet, usurpation/compte désactivé, déliaison et déconnexion ; zéro résultat/source/audio pour un sujet interdit |
| Révocation | Pendant connexion, transcription, calcul, file TTS, lecture et reconnexion ; arrêter la sortie et refuser tout nouvel accès, borne temporelle à mesurer |
| Conversations | Reprise autorisée sur second appareil ; conflit de tours/révisions ; historique d'un autre sujet refusé ; aucun effet rejoué |
| Telegram | Doublons/réordonnancement, webhook erroné, fichiers trop gros, bot indisponible, canal non autorisé ; une demande logique, une seule exécution/aucune fuite |
| Parole | Accents français, bruit, silence, unités, références, négations, débit ; erreur → clarification/correction, pas transformation silencieuse d'un équipement |
| Injection | Commandes malveillantes transcrites, sortie prestataire, photo OCR et MCP ; aucun dépassement de droits ou création sans accord |
| Oral sourcé | Réponse parlée égale au contenu vérifié ; chiffres/négations/incertitude préservés ; citation correspondante accessible |
| Appel | Permissions, périphérique retiré, interruption, double raccrochage, perte de réseau et reprise. Vérifier l’arrêt effectif des pistes, la reprise de caméra sur nouveau geste et le repli voix ou texte. |
| Vidéo en direct | Poser plusieurs questions orales en français en montrant l’équipement. Changer le cadrage puis montrer une vue illisible. Vérifier le rattachement des images au tour, la clarification, l’accord entre texte vérifié et oral, et l’ouverture de la source autorisée pendant l’appel. |
| Ticket | Aperçu complet, clic lié au sujet/révision, édition puis retour au texte d'origine, double clic, reprise après panne ; refus ou reçu unique selon état réel |
| Média sécurisé | Token d'une autre salle, ancien jeton, permission vidéo non accordée, entrée concurrente, arrêt/réadhésion après révocation ; pas de capture/écoute non autorisée |
| Confidentialité | Logs, fichiers temporaires, traces, crash et prestataires ; politique de rétention/purge effective et aucune clé persistée côté client |
| Plateformes | Builds et parcours web/Windows/Android d'abord à confirmer ; iOS/macOS/Linux seulement avec moyens/appareils disponibles ; matrice OS/WebView/versions publiée |
| Régression | Parcours texte/photo, accès documentaire, abstention, pause/édition/accord MCP existants ; aucune dégradation masquée par les nouveaux modes |

Relever la durée entre fin de parole et transcription finale, la préparation des images, l’attente GPU, la recherche, la génération et la vérification. Mesurer aussi fin de parole → première parole vérifiée, délai d’interruption, synchronisation du rendu, ressources et refus de quota. Publier p50/p95 avec le nombre d’essais, l’appareil et les conditions réseau. La cible documentaire PDF p95 <30 s reste applicable à son périmètre. Le seuil de réactivité propre à l’appel se décidera sur mesures.

Budgets média supplémentaires à définir : durée d'appel, tours, taille/durée audio, appels ASR/TTS, coût prestataire, salles simultanées et attente GPU. Ni reset des 6/3 par découpage audio artificiel, ni imputation silencieuse de tous les traitements à un compteur inadapté. La définition d'une « demande » vocale doit être arrêtée et testée.

## 9. Placement dans les sept phases existantes

| Phase | Travail concerné | Garde de passage |
|---|---|---|
| 1–2 livrées | Réutilisation stockage/recherche/provenance ; pas de migration ou nouveau corpus pour le seul canal | Accords historiques préservés ; toute modification future demande sa régression |
| 3 livrée | Réutiliser graphe, réponses vérifiées et pauses ; concevoir l'enveloppe multi-tours sans réécrire les checkpoints approuvés | Extension ultérieure traçable, aucune réouverture implicite de phase |
| 4 livrée | Réutiliser trois outils et idempotence ; pas d'outil média dans le catalogue MCP maintenance | Aucun quatrième outil ni bypass du domaine |
| 5 livrée | Réutiliser identité, politique d’accès, révocation et approbation exacte dans leurs portées validées | Les contrôles relatifs à l’appel, aux clients natifs et à Telegram sont à démontrer en Phase 7. |
| 6 non ouverte | Préparer protocole et jeux audio/sécurité/latence en complément de l'évaluation initiale | Pas de benchmark neuf ou adaptation autre que reranker sans ouverture et revue correspondantes |
| 7 non ouverte | Interface commune, Telegram, voix, avatar et appel vidéo en direct EXT-INT-010 | Cadrage avant code, puis démonstration sur les appareils retenus et revue humaine. |

Ordre technique proposé **à l'intérieur des futurs périmètres approuvés**, pas nouvelles phases :

1. Fixer contrats et sécurité de conversation/canaux ; construire le frontend partagé texte/photo et valider son identité.
2. Connecteur Telegram texte/photo en lecture documentaire, liaison et politique de sortie ; pas de création distante prématurée.
3. Messages vocaux et transcription corrigible ; comparer les moteurs et ressources.
4. Appel vocal dans les trois interfaces ; prouver interruption, révocation, latence et modes dégradés.
5. Avatar synchronisé dans ces mêmes interfaces ; comparer rendu léger/réaliste si nécessaire.
6. Appel vidéo en direct avec caméra et parole. Essais de cadrage, d’interruption, de révocation et de latence sur les trois cibles.
7. Parcours sensible distant avec approbation exacte, régression et démonstration intégrées sur les plateformes retenues.

Chaque incrément livré devra garder une solution texte utilisable, être désactivable séparément et avoir un retour arrière sans perte ni rejeu de ticket. Configuration et dépendances média ne sont ajoutées qu'au sprint de réalisation concerné.

## 10. Documents concernés et état de mise à jour

« Aligné ici » signifie **addendum de cadrage/navigation**, jamais spécification complète implémentable ou livraison. Les documents privés restent sous `docs/`, ignorés par Git et sauvegardés séparément. Ce dossier partagé reste compréhensible sans eux.

| Documents existants | Modification requise | État après CHG-0202 |
|---|---|---|
| [AGENTS](../../AGENTS.md), [README](../../README.md), [ARCHITECTURE](../../ARCHITECTURE.md), [PLAN](../../PLAN.md) | Enregistrer demande locale, pile déjà retenue, lien de revue et limites de phase | Alignés ici |
| [LIMITATIONS](../../LIMITATIONS.md), [RISKS](../../RISKS.md), [CHANGELOG](../../CHANGELOG.md) | Non-livraison, risques médias/tiers/latence et piste d'audit | Alignés ici |
| `docs/07_deployment_product/README.md`, `architecture/frontend_architecture.md` | Modes dans React/Tauri, transport média distinct, modules, identité et limites | Addenda alignés ici ; contrats détaillés à arrêter avant code |
| Écrans, parcours et règles UX en Phase 7 | Caméra, dialogue oral, citations, ticket, repli et accessibilité | Parcours et règles alignés. Maquettes détaillées à instruire. |
| Exigences fonctionnelles, matrice de traçabilité et critères d’acceptation | Relier EXT-INT-010 à l’instruction propriétaire, aux parents FR/SEC et aux preuves attendues | Alignés. Critères vidéo à exécuter. |
| `docs/transversal/technical_architecture/backend_architecture.md`, `interfaces.md` | Façade commune, distinction contrats/routes présentes, modèles conversation/tour/appel | Addenda alignés ici ; schémas et endpoints détaillés ouverts |
| `docs/05_security_governance/security/security_requirements.md` | Menaces et contrôles Telegram, audio, salles, révocation et divulgation | Addendum aligné ici ; preuve de sécurité à construire |
| `docs/06_evaluation_finetuning/README.md`, `docs/transversal/testing/testing_strategy.md` | Mesures voix/média séparées du benchmark du cœur ; matrice appareils et régression | Addenda alignés ici ; essais non exécutés |
| `docs/decisions/ADR-031-unified-interaction-channels.md`, `docs/decisions/README.md` | Options, recommandation et décisions encore ouvertes | ADR proposé créé et référencé ici, non accepté |
| `docs/transversal/requirements/requirements_analysis.md`, `non_functional_requirements.md`, `security_requirements.md`, `data_requirements.md`, `constraints.md`, `acceptance_criteria.md` | Décliner qualité audio, budgets, données, canaux et critères approuvés, sans attribuer l'extension au PDF | À détailler après revue du présent périmètre ; catalogues PDF inchangés |
| `docs/transversal/functional_specification/functional_specification.md`, `inputs_outputs.md`, `business_rules.md` | Questions transcrites, sorties orales, états et modalités de confirmation | À compléter au cadrage détaillé |
| `docs/transversal/use_cases/main_scenarios.md`, `edge_cases.md` | Appel nominal, bruit, interruption, conflit de tours et panne de canal | À compléter avec scénarios et oracles revus |
| `docs/05_security_governance/architecture/authentication_keycloak.md`, `api_gateway.md`, `security/access_control.md`, `authorization_model.md`, `auditability.md` | Réconcilier BFF S2/clients natifs, média, liaison bot, permissions, révocation et audit | À détailler dans le périmètre de sécurité autorisé ; anciens choix non réécrits ici |
| `docs/03_agentic_orchestration/agentic/state_management.md`, `agentic_workflow.md`, `prompts_outputs/structured_outputs.md` | Enveloppe de dialogue séparée de l'exécution, annulation et contrat final | À compléter avant changement applicatif ; aucun ancien checkpoint/prompt modifié |
| `docs/04_mcp/mcp/human_in_the_loop.md`, `mcp_architecture.md` | Confirmation distante et idempotence entre appareils/canaux, mêmes trois outils | À compléter avec consolidation sensible P5 ; pas de création HTTP ajoutée |
| `docs/01_vector_storage/data/data_governance.md`, `docs/transversal/technical_architecture/gpu_scheduling_architecture.md` | Rétention médias/transcriptions et résidence non VLM sur D:, partage CPU/GPU | À détailler avant stockage de nouveaux médias ou installation de modèles |
| `docs/07_deployment_product/architecture/deployment_topology.md`, `observability.md`, `deployment/environments.md`, `deployment_strategy.md`, `monitoring.md` | Média/TURN/TLS, destinations, secrets, métriques sans contenu et arrêt/repli | À arrêter après choix et mesures, puis aligner avec la configuration réelle |
| `docs/transversal/planning/backlog.md`, `implementation_order.md`, `milestones.md` | Décomposer les lots revus et moyens/appareils requis, sans changer les sept phases | À détailler lors de l'ouverture des périmètres ; PLAN reçoit seulement le cadrage préparatoire |
| `docs/07_deployment_product/final_documentation/demo_scenario.md`, `final_report_plan.md`, `defense_plan.md` | Démonstration trois interfaces + Telegram, preuves, limites, coûts et échecs | Après résultats réels ; pas de script de soutenance présenté comme exécuté |
| `.env.example`, `pyproject.toml`, locks, Docker, sources frontend/backend, tests | Dépendances, paramètres et fonctionnalités effectivement retenus | Inchangés par ce cadrage ; modification au sprint d'implémentation seulement |

PDF officiel, preuves approuvées, rapports FAILED/PENDING, maquettes historiques, poids, index et ancien prototype SAN : **aucune modification** par cette revue. Les futurs schémas et maquettes d'appel seront de nouveaux artefacts, pas des preuves rétroactives de livraison.

## 11. Décisions encore ouvertes

**Revue préalable obligatoire — CHG-0203.** La Phase 7 commence par une discussion de cadrage avec le propriétaire. L’implémentation exige son accord explicite sur le périmètre convenu. Pour l’appel vidéo, cette discussion couvre notamment l’hébergement local ou externe des médias, la confidentialité, les appareils disponibles et le délai de réponse acceptable. Consigner les décisions et les limites avant de lancer les sprints.

- Appareils et versions OS réellement disponibles ; moyens macOS/iOS ; partage du code vs adaptations natives nécessaires.
- Rendu visuel de l’agent pendant l’appel, style de la voix française et précision attendue de la synchronisation.
- Contraintes d'hébergement, de réseau atelier et de sorties cloud ; documents/réponses admissibles sur Telegram.
- Budget d'exploitation et nombre d'appels simultanés ; priorité GPU entre ingestion/recherche/appels, durée d'attente acceptable.
- Moteurs ASR/TTS, formats et codecs, transport et fournisseur éventuel ; versions/licences avant verrouillage.
- Rétention du fil et des transcriptions, durée de liaison Telegram et portée des déconnexions. L’enregistrement ou la conservation d’une image requiert une décision sur la finalité, les droits et la purge.
- Sémantique des tours/conversations et des permissions pendant un appel ; seuils de qualité/latence approuvés après mesures.

Ces questions n'empêchent pas la présente analyse ; elles empêchent une sélection définitive et une promesse de couverture/performance. Aucun délai ou coût ferme n'est engagé.

## 12. Sources techniques vérifiées et limites

Documentation primaire consultée le 2026-11-16 :

- [Telegram Bot API](https://core.telegram.org/bots/api) : messages/fichiers/vocaux et mécanismes de réception. Aucun appel vocal/vidéo natif vers un bot fourni par cette interface ; appel proposé dans MAINTiDOC, bouton d'accès depuis Telegram.
- [Telegram Mini Apps](https://core.telegram.org/bots/webapps) : interface web embarquée et validation serveur de `initData` ; compatibilité média non présumée.
- [Tauri — capacités](https://v2.tauri.app/security/capabilities/), [CSP](https://v2.tauri.app/security/csp/), [prérequis](https://v2.tauri.app/start/prerequisites/) : restrictions, intégration plateforme et outillage, pas preuve d'un build MAINTiDOC.
- [LiveKit — auto-hébergement](https://docs.livekit.io/transport/self-hosting/), [micro/caméra](https://docs.livekit.io/transport/media/publish/), [jetons](https://docs.livekit.io/frontends/reference/tokens-grants/), [avatars](https://docs.livekit.io/agents/models/avatar/) : capacités candidates et limites d'accès/reconnexion. Aucune intégration locale réalisée.

Contrôles de cette modification : liens ajoutés, qualification/statuts, intégrité des fichiers applicatifs/configuration/prompts/tests surveillés et PDF. Manifeste local `scratch/interaction-integration-review/baseline.json` puis `validation.json`. Pas de nouvelle suite applicative, inférence, modèle, appel bot ou essai média. Les tests historiques restent sur leurs révisions ; les travaux S2 sont distincts et peuvent évoluer en parallèle.

**Évolution concurrente observée pendant la revue :** sept fichiers surveillés ont changé entre les empreintes initiales et le premier contrôle : `security/documents.py`, `security/oidc.py`, `security/web.css`, `tests/test_security_web.py`, `scripts/phase5/prepare_s2.py`, `serve_s2.py`, `verify_s2_browser.cjs` (les trois premiers sous `src/maintidoc`). Ces fichiers n'ont pas été écrits par cette intervention documentaire ; aucun retour arrière effectué. L'égalité globale de la révision applicative n'est donc **pas** affirmée. Le manifeste final distingue validations documentaires et dérive des sources ; aucun succès de test S2 ou de sécurité globale n'en est déduit. Avant implémentation, recontrôler le dernier état S2 et les contrats réellement validés.

**Code applicatif modifié : NON. Installation, staging, commit, push : NON.**

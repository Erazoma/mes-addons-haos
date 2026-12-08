# Cahier des charges : One Piece Wanted Poster Generator (Add-on HAOS)

## 1. Contexte et Objectifs du Projet

### 1.1 Objectif Général
Développer un **add-on Home Assistant OS (HAOS)** clé en main permettant de transformer automatiquement n'importe quelle photo reçue via un bot Telegram en une véritable **affiche de recherche One Piece ("WANTED")**, avec :
- Détection du visage et intégration sur l'affiche sans aucune altération/déformation des traits originaux (face crop & blend fidèle).
- Analyse humoristique ou thématique du visage et du nom par une Intelligence Artificielle multimodale (OpenRouter ou Google Gemini en gratuit) afin de lui attribuer une prime (bounty en Berrys `฿`) et un crime/surnom farfelu.
- Renvoi immédiat de l'affiche finale HD directement dans la conversation Telegram (photo + document non compressé).
- Sauvegarde locale automatique en haute qualité dans le dossier partagé `/share/wanted_posters/` de Home Assistant.
- Interface Web intégrée via **HAOS Ingress** (accessible dans la barre latérale de Home Assistant) pour visualiser la galerie des affiches générées, consulter les statistiques, les logs, télécharger les affiches et retenter des générations manuellement.

---

## 2. Spécifications Fonctionnelles

### 2.1 Interaction Telegram
1. **Réception de la photo :**
   - L'utilisateur envoie une photo au bot Telegram.
   - En légende (caption), l'utilisateur indique le **nom du pirate** (ex: `Alexis "Le Furtif"`, `Capitaine Thomas`).
   - Si aucune légende n'est fournie, le bot répond avec un message d'aide invitant à renvoyer la photo avec un nom, ou attribue un nom par défaut / déduit.
2. **Filtrage d'accès :**
   - Option de filtrage par `allowed_chat_ids` dans la configuration de l'add-on pour n'autoriser que les utilisateurs/groupes définis.
3. **Accusé de réception & Suivi en direct :**
   - Dès réception, le bot envoie un statut éphémère (ex: *"Marine HQ : Analyse du pirate en cours..."*).
4. **Renvoi du résultat :**
   - Le bot renvoie l'affiche Wanted générée :
     - En format photo Telegram pour un affichage instantané dans le chat.
     - En format document (PNG non compressé) pour préserver la qualité d'impression.
     - Légende du message avec l'explication humoristique de la prime et le motif du crime rédigé par la Marine.

---

### 2.2 Analyse IA de la Prime (LLM Vision : OpenRouter & Google Gemini)
1. **Fournisseurs supportés (Gratuits) :**
   - **Google Gemini** : Utilisation de modèles multimodaux gratuits (ex: `gemini-1.5-flash` ou `gemini-2.0-flash`).
   - **OpenRouter** : Modèles multimodaux gratuits / low-cost (ex: `google/gemini-2.0-flash-exp:free`, `meta-llama/llama-3.2-11b-vision-instruct:free`).
   - **Mode Secours / Hors-ligne (Offline Fallback)** : Générateur d'humour algorithmique local basé sur des règles, garantissant qu'une affiche soit **toujours** produite même en cas de coupure internet, d'absence de clé API ou de quota dépassé.
2. **Gestion des Quotas et Rate Limits (HTTP 429) :**
   - Mise en place d'une boucle d'attente intelligente avec *exponential backoff* (retentatives espacées de 5s, 15s, 30s...).
   - Si le quota persiste après le délai maximum défini, bascule automatique et transparente vers le mode secours hors-ligne pour ne jamais bloquer l'utilisateur.
3. **Prompt d'Analyse :**
   - Le prompt instruit l'IA d'adopter le rôle d'un officier du QG de la Marine (One Piece).
   - Déduction d'un montant de prime en Berrys (entre 50 Berrys et 5 000 000 000 Berrys).
   - Génération d'une description drôle et d'un motif d'accusation absurde ou épique.
   - Retour au format JSON structuré pour une extraction fiable :
     `{"bounty_amount": 150000000, "epithet": "Le Dévoreur de Goûters", "crime_motive": "Recherché pour avoir vidé le frigo en pleine nuit sans laisser de trace."}`



---

## 2.3 Traitement d'Image Local et Respect Strict du Visage
1. **Zéro Déformation (Aucune hallucination IA sur les traits) :**
   - Le visage doit rester **100% reconnaissable et identique** à l'original.
2. **Détection Faciale Locale (OpenCV) :**
   - Utilisation de modèles locaux (Haar Cascade / DNN OpenCV) légers et ultra-rapides.
   - Calcul de la boîte englobante tête + buste pour un cadrage One Piece parfait.
   - Détection des yeux / nez pour centrer l'angle de vue.
3. **Incrustation & Composition Graphique (Pillow / PIL) :**
   - Rendu de l'affiche haute résolution (ex: 1200x1700 px).
   - Gabarit Wanted One Piece officiel (parchemin texturé, mentions "WANTED", "DEAD OR ALIVE", logo Marine).
   - Rendu du texte avec les polices typographiques One Piece :
     - **Nom du pirate** : Police vintage One Piece, redimensionnée dynamiquement pour ne jamais déborder.
     - **Montant de la prime** : Format standard avec séparateurs (ex: `150,000,000-`) avec le symbole officiel du Berry.
   - Filtre d'ambiance optionnel (parchemin sépia / grain vintage) débrayable dans les options si l'utilisateur souhaite les couleurs brutes de la photo d'origine.

---

## 2.4 Interface Web HAOS (Ingress)
1. **Accès & Ergonomie :**
   - Directement accessible depuis le panneau latéral de Home Assistant grâce au support `ingress: true`.
   - Design immersif sur le thème Pirate / Marine One Piece et moderne (Tailwind CSS, Dark mode compatible).
2. **Fonctionnalités de l'Interface Web :**
   - **Galerie des Affiches** : Visualisation en grille de toutes les affiches générées avec métadonnées (nom, prime, date, motif).
   - **Visualiseur HD** : Vue plein écran avec zoom, téléchargement direct du fichier PNG original.
   - **Génération Manuelle (Formulaire Web)** : Possibilité d'uploader une photo directement depuis l'interface avec un nom pour générer une affiche sans passer par Telegram.
   - **Journal des Événements (Logs temps réel)** : Affichage des messages Telegram reçus, des appels IA, des délais de réessai et des erreurs.
   - **Statistiques** : Nombre d'affiches créées, prime cumulée, pirate le plus recherché.

---

## 2.5 Stockage et Persistance
1. **Dossier partagé HAOS :**
   - Sauvegarde systématique dans `/share/wanted_posters/`.
   - Fichiers nommés de manière explicite : `YYYYMMDD_HHMMSS_<nom_du_pirate>.png`.
   - Accessibles directement via Samba, VS Code Server ou File Editor sur HAOS.
2. **Base de données SQLite locale :**
   - Stockage de l'historique des requêtes : ID Telegram, nom, montant prime, motif, chemin du fichier, statut du traitement.

---

## 3. Architecture Technique

### 3.1 Stack Logicielle
- **Base Docker :** Python 3.11 sur Alpine Linux ou Debian Slim (optimisé multi-architectures `aarch64` pour Raspberry Pi 4/5, `amd64` pour VM/NUC).
- **Backend Web :** FastAPI & Uvicorn (rapide, asynchrone, support Ingress via root_path).
- **Bot Telegram :** `python-telegram-bot` (mode polling asynchrone, ne nécessite aucune ouverture de port externe).
- **Traitement Graphique :** `Pillow (PIL)` + `opencv-python-headless`.
- **Clients IA :** `httpx` pour appels directs aux API REST Google Gemini & OpenRouter avec gestion des timeouts et codes HTTP 429.

---

## 4. Configuration de l'Add-on (`config.yaml`)

| Clé | Type | Défaut | Description |
|---|---|---|---|
| `telegram_bot_token` | string | `""` | Token du bot Telegram fourni par @BotFather |
| `allowed_chat_ids` | list(string) | `[]` | Liste optionnelle des Chat ID Telegram autorisés |
| `ai_provider` | enum | `gemini` | Choix du fournisseur : `gemini`, `openrouter`, `offline` |
| `gemini_api_key` | string | `""` | Clé API Google AI Studio (gratuite) |
| `openrouter_api_key` | string | `""` | Clé API OpenRouter (gratuite / low-cost) |
| `openrouter_model` | string | `google/gemini-2.0-flash-exp:free` | Modèle multimodal OpenRouter |
| `apply_vintage_filter` | boolean | `true` | Appliquer une teinte sépia / grain vintage sur la photo |
| `save_folder` | string | `/share/wanted_posters` | Répertoire HAOS où stocker les affiches HD |

---

## 5. Critères d'Acceptation et Validation

1. **Intégrité du visage** : La photo finale doit afficher le visage de la personne de manière nette, cadrée et non altérée par une IA générative.
2. **Robustesse aux pannes d'IA** : Si l'API renvoie une erreur 429 ou est indisponible, l'add-on temporise puis bascule sans crash sur le générateur d'humour local.
3. **Renvoi Telegram complet** : L'utilisateur reçoit l'affiche directement sur son application Telegram avec son nom, sa prime et le motif.
4. **Interface Ingress opérationnelle** : L'utilisateur peut ouvrir l'add-on dans Home Assistant, voir la liste des affiches, télécharger les images et en créer directement en ligne.

# Journal de Développement : One Piece Wanted Poster Generator (Add-on HAOS)

Ce document récapitule l'ensemble du parcours de conception, les fonctionnalités développées, les bugs rencontrés ainsi que les corrections et mises à jour apportées depuis le début du projet.

---

## 1. Phase de Conception & Cahier des Charges (v1.0.0)
- **Objectif initial** : Créer un add-on Home Assistant OS (HAOS) transformant une photo reçue sur Telegram en affiche "WANTED" de style One Piece, tout en préservant 100% le visage d'origine sans déformation (face crop & blend), et attribuant une prime humoristique calculée par IA.
- **Choix techniques validés** :
  - **Sans IA générative sur le visage** : Utilisation d'OpenCV (Haar Cascade) en local pour le cadrage facial et Pillow (PIL) pour la composition graphique.
  - **IA Gratuite pour l'analyse** : Support de **Google Gemini** et **OpenRouter** avec boucle de réessai (*exponential backoff* en cas de code HTTP 429) et mode secours hors-ligne (*offline humor*) garanti sans coupure.
  - **Interface Web Ingress** : Tableau de bord intégré au panneau latéral de Home Assistant.
  - **Stockage hybride** : Base de données SQLite locale pour l'historique et sauvegarde des fichiers haute définition dans `/share/wanted_posters/`.

---

## 2. Implémentation Initiale & Architecture (v1.0.0)
- **Structure modulaire mise en place** :
  - `config.yaml` : Schéma de configuration pour l'interface de Home Assistant.
  - `Dockerfile` & `run.sh` : Conteneur Python 3.11 optimisé multi-arch (`amd64`, `aarch64`).
  - `app/config.py` : Chargement des options HAOS et variables d'environnement.
  - `app/ai_analyzer.py` : Clients Gemini / OpenRouter et générateur de secours.
  - `app/face_engine.py` : Détection et recadrage facial local.
  - `app/composer.py` : Moteur de rendu graphique Pillow (police, prime, filtres).
  - `app/database.py` : Gestion SQLite de l'historique.
  - `app/telegram_handler.py` : Bot Telegram asynchrone (polling).
  - `web/templates/index.html` : Interface utilisateur Tailwind CSS.

---

## 3. Bugs Rencontrés et Résolutions (Chronologie des Mises à Jour)

### 📌 Bug 1 : Conflit de format de date dans les logs Python
- **Symptôme** : Erreur de formatage `ValueError: unsupported format character 'Y'` au démarrage lors du log avec `%Y-%m-%d`.
- **Correction** : Remplacement par l'utilisation standard du formatteur `asctime` de la bibliothèque `logging`.

### 📌 Bug 2 : Démarrage du conteneur bloqué si le Token Telegram est vide
- **Symptôme** : L'add-on plantait au démarrage si aucun token Telegram n'était encore configuré dans l'interface de l'add-on.
- **Correction** : Le cycle de vie FastAPI (`lifespan`) vérifie désormais si un token est présent. S'il est absent, le serveur web et l'interface Ingress démarrent normalement en mode "web uniquement", sans lancer le bot Telegram.

### 📌 Bug 3 : Obsolescence du modèle Gemini par l'API Google (v1.0.1 → v1.0.2)
- **Symptôme** : Erreur HTTP `404 Not Found` lors des appels à l'API Google Gemini.
- **Correction** : Mise à jour du nom de l'endpoint et du modèle vers `gemini-1.5-flash-latest`, accompagnée de logs d'erreur HTTP détaillés.

### 📌 Bug 4 : Filtre vintage / Problème de composition d'image (v1.0.2)
- **Symptôme** : Erreur `Image_process_failed` / `Bad Request` lors de l'envoi de l'affiche par Telegram.
- **Correction** : Remplacement de `Image.alpha_composite` par `Image.blend` en mode RGB pur, suppression du paramètre `quality=95` non valide pour le format PNG, et ajout d'une vérification stricte `img.verify()` après la sauvegarde.

### 📌 Bug 5 : Envoi Telegram du chemin de fichier au lieu des octets (v1.0.3)
- **Symptôme** : Telegram renvoyait un fichier générique nommé `application.octet-stream` de 47 octets au lieu de l'image.
- **Correction** : Lecture binaire du fichier généré (`open(..., "rb").read()`) transmise à `InputFile` avec un nom explicite (`wanted_*.png`).

### 📌 Bug 6 : Rendu graphique trop basique (v1.0.4)
- **Symptôme** : L'affiche de secours manquait d'authenticité par rapport à l'univers One Piece.
- **Correction** : Création d'un **template One Piece intégré de haute qualité** (fond parchemin texturé par bruit aléatoire, bordures décoratives doubles, teintes bordeaux et sépia fidèles). Ajout de l'option `template_path` dans la configuration pour permettre l'utilisation de templates personnalisés.

### 📌 Bug 7 : Problème d'accès aux routes API dans l'Ingress Home Assistant (v1.0.5 → v1.0.6)
- **Symptôme** : Erreurs 404 lors des appels `fetch('/api/history')` ou upload de template depuis l'interface web (car l'Ingress modifie le chemin de base).
- **Correction** : Passage de toutes les requêtes front-end en **chemins relatifs** (`api/history`, `api/templates`, `api/generate_web`), utilisation de `Form()` dans FastAPI pour la lecture du nom de pirate, et renforcement du système de diagnostic et de journalisation de la base SQLite.

---

## 4. Bilan des Fonctionnalités Actuelles (v1.0.6)

1. **Bot Telegram bidirectionnel** :
   - Réception photo + nom en légende.
   - Analyse par IA (Gemini / OpenRouter) ou mode secours hors-ligne en cas de panne/quota (HTTP 429).
   - Recadrage facial local sans déformation (OpenCV).
   - Génération et renvoi direct de l'affiche (Photo HD + Document non compressé).
2. **Interface Web Ingress (Home Assistant)** :
   - **Génération rapide (Web)** : Uploadez une photo et un nom pour créer une affiche instantanément depuis le navigateur.
   - **Upload de Template** : Ajoutez vos propres fonds d'affiches Wanted directement depuis l'interface.
   - **Galerie interactive** : Visualisez l'historique de toutes les affiches générées (Telegram + Web) avec boutons de téléchargement direct.
3. **Configuration & Sécurité** :
   - Saisie centralisée des clés et jetons dans l'onglet Configuration de l'add-on.
   - Masquage automatique des clés sensibles dans les journaux (logs).
   - Filtrage optionnel par `allowed_chat_ids`.

---

## 5. Nouvelle Analyse & Feuille de Route (v1.1.0 - Planifiée)

*Analyse réalisée le 2025-12-10 — Contraintes clés : **100% gratuit** (aucune API payante), **pas d'IA générative sur le visage** (préservation 100% traits originaux), **compatibilité HAOS multi-arch (aarch64/amd64/armhf/armv7/i386)**.*

### 5.1 Constats Techniques Majeurs

| Composant | État Actuel | Problème Identifié | Contrainte "Gratuit" |
|-----------|-------------|-------------------|---------------------|
| **Détection faciale** | Haar Cascade frontal (OpenCV) | Ne détecte que le visage, pas tête+buste ; pas de landmarks (yeux/nez) pour centrage One Piece | ✅ Local, gratuit, léger |
| **Template affiche** | Fallback procédural uniquement | Dossier `assets/templates/` inexistant → template PNG manquant | ✅ À créer une fois (gratuit) |
| **Analyse IA (prime/crime)** | Gemini / OpenRouter (gratuit) + fallback aléatoire | Envoie image complète (bruit arrière-plan) ; fallback purement aléatoire | ✅ APIs gratuites existantes |
| **Recadrage visage** | `ImageOps.fit` (crop centré) | Déforme ratio, ne préserve pas le visage entier | ✅ Local Pillow |
| **Frontend (UI)** | Tailwind CDN + Google Fonts CDN | Ne fonctionne pas en offline/air-gapped HAOS ; polling 10s brutal | ⚠️ À compiler localement |
| **Base de données** | SQLite chemin durci `/data/...` | Non configurable, pas de migrations | ✅ Local, gratuit |
| **Tests / CI** | Aucun | Pas de filet de sécurité pour évolutions | ✅ GitHub Actions gratuit |

### 5.2 Décisions Architecturales (Respect Contrainte "Gratuit")

1. **Pas d'IA de retouche photo par API** → Confirmé : tout traitement d'image reste **100% local** (OpenCV + Pillow). Aucune API externe pour modifier le visage.
2. **Détection faciale** : On garde **OpenCV** (Haar Cascade ou DNN YuNet inclus dans `opencv-python-headless`) → gratuit, pas de dépendance externe, multi-arch OK. MediaPipe exclu (dépendance `mediapipe` lourde, pas wheels `armhf/armv7` faciles).
3. **Template PNG** : Création **une seule fois** d'un template authentique (parchemin, cadres, logos) → stocké dans `assets/templates/wanted_template.png` → zéro coût runtime.
4. **Analyse IA** : Conserve Gemini (gratuit) + OpenRouter (gratuits) + fallback **offline contextuel** (analyse locale simple : luminosité, couleur dominante, ratio visage) → pas d'API payante.
5. **Frontend offline-first** : Compiler Tailwind + héberger polices localement → fonctionnement garanti sans Internet sur HAOS.
6. **Real-time UI** : Remplacer polling par **SSE (Server-Sent Events)** → natif FastAPI, pas de WebSocket complexe, gratuit.

### 5.3 Plan de Développement Priorisé (Phases)

#### Phase 1 — Corrections Critiques & Fondations (1-2 jours) — **v1.0.7** ✅ TERMINÉE
- [x] Corriger import manquant `save_generation` dans `main.py:205`
- [x] Créer `assets/templates/wanted_template.png` (1200×1700, parchemin, zones WANTED/DEAD OR ALIVE/photo/nom/prime) — *une fois pour toutes*
- [x] Uniformiser `allowed_chat_ids` : schema `list(str)` dans `config.yaml` + parsing robuste
- [x] Rendre `DB_PATH` configurable via option `database_path` (défaut `/data/one_piece_wanted.db`)
- [x] Corriger `ImageOps.fit` → letterbox/pad préservant ratio visage (pas de déformation)
- [x] Nettoyer code mort (`face_engine.py:26` `resized = cv2.resize(...)`)
- [x] Corriger `_extract_json` : `text.strip("")` → `text.strip("`")` (backticks)
- [x] Versions `requirements.txt` : bornes souples (`>=x.y.z,<x+1.0.0`) + `pip-audit` en CI

#### Phase 2 — Détection Faciale Robuste "Style One Piece" (2-3 jours) — **v1.1.0**
- [ ] Remplacer Haar Cascade par **OpenCV DNN (YuNet/SSD)** inclus dans `opencv-python-headless` → modèle `face_detection_yunet_2023mar.onnx` (téléchargé au build Docker)
- [ ] Implémenter détection **landmarks** (yeux, nez, menton) via YuNet → permet centrage précis
- [ ] Calculer boîte **"tête + buste"** style One Piece : partir du menton, remonter au-dessus du front, élargir aux épaules (ratio ~3:4 ou 2:3)
- [ ] Recadrer visage **AVANT** envoi à l'IA (analyse plus pertinente) + pour composition
- [ ] Option config `face_detection_model: "haar|yunet"` pour fallback si YuNet échoue sur arch exotiques

#### Phase 3 — IA Offline Contextuelle + Stats API (2-3 jours) — **v1.1.0**
- [ ] Fallback offline **contextuel** (pas purement aléatoire) :
  - Luminosité moyenne → "pirate de nuit/jour"
  - Couleur dominante (HSV) → épithète thématique (ex: rouge → "Le Fléau Écarlate")
  - Ratio visage/cadre + landmarks → "regard perçant", "sourire carnassier", etc.
  - Hash stable du nom + image → prime déterministe (même pirate = même prime offline)
- [ ] Ajouter endpoint `/api/stats` : nb affiches, prime cumulée, top pirate, moyenne prime, distribution par provider
- [ ] Intégrer stats dans UI (carte "Statistiques" dans dashboard)

#### Phase 4 — Frontend Offline-First & UX (2 jours) — **v1.1.0**
- [ ] Compiler Tailwind localement : `npx tailwindcss -i ./web/static/css/input.css -o ./web/static/css/style.css --minify`
- [ ] Télécharger polices (Playfair Display, Roboto) → `web/static/fonts/` + `@font-face` CSS
- [ ] Remplacer `setInterval(loadPosters, 10000)` par **SSE** (`/api/events` → push nouvelle affiche, logs, stats)
- [ ] Visualiseur HD modal avec zoom/pan (bibliothèque légère : `panzoom` ou CSS `transform`)
- [ ] Bouton "🔄 Régénérer" sur chaque affiche (garde nom, relance IA + composition)
- [ ] Onglet "Journal temps réel" (logs SSE : réception Telegram, appel IA, retry, génération, envoi)

#### Phase 5 — Qualité Prod & Observabilité (1-2 jours) — **v1.2.0**
- [ ] Tests unitaires `pytest` + `pytest-asyncio` : `face_engine`, `composer`, `ai_analyzer`, `database`, `config`
- [ ] Health check complet `/health` → `{db: ok, disk: ok, telegram: ok|disabled, ai_provider: ok|fallback}`
- [ ] Logging structuré JSON (option `log_format: json|text`) → compatible Loki/Grafana
- [ ] Migrations DB simples (table `schema_version` + scripts versionnés)
- [ ] GitHub Actions : build multi-arch (docker/build-push-action) + test + release auto sur tag
- [ ] Documentation `README.md` complète (installation, config, usage, développement)

### 5.4 Idées Bonus (Backlog — À décider plus tard)

| Idée | Valeur | Effort | Contrainte Gratuit |
|------|--------|--------|-------------------|
| Mode "Équipage" : générer plusieurs affiches d'un coup (grille) | Fun | Moyen | ✅ Local |
| Thèmes alternatifs (Marine, Yonko, Révolutionnaires) | Fun | Moyen | ✅ Templates PNG |
| OCR nom sur photo si pas de caption (Tesseract local) | Gadget | Moyen | ✅ `tesseract-ocr` apt |
| Notification HA persistante + action "Voir affiche" | UX | Faible | ✅ HA API |
| TTS vocal pour annonce prime (Coqui TTS / Piper local) | Fun | Élevé | ⚠️ Modèle lourd |

### 5.5 Points de Vigilance Multi-Arch (aarch64/amd64/armhf/armv7/i386)
- **OpenCV DNN YuNet** : Vérifier que le modèle `.onnx` charge sur toutes arches (CPU only, pas CUDA)
- **Docker base** : `python:3.11-slim` OK multi-arch ; `opencv-python-headless` wheels dispo partout
- **Polices** : Embarquer les `.ttf` dans l'image (déjà fait) → pas de `fontconfig` système requis
- **SQLite** : Fichier unique, pas de verrouillage réseau → OK multi-instance si volume partagé

---

## 6. Prochaine Étape Immédiate

**Démarrer Phase 1** (corrections critiques + template PNG) pour stabiliser la v1.0.7 avant d'attaquer la refonte détection faciale (Phase 2).

*Journal mis à jour par analyse automatisée — Prêt pour début développement Phase 1.*

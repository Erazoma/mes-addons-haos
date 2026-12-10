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

# DevOps Project API

Petite API REST FastAPI de gestion de tâches, avec tests automatisés, image Docker, pipeline GitHub Actions, analyse SAST et DAST, métriques Prometheus, tableau Grafana, traces OpenTelemetry/Jaeger et déploiement local sur Kubernetes/Minikube.

## Prérequis

- Git, Python 3.10+, Docker Desktop et Docker Compose
- Pour le déploiement local : `kubectl`, Minikube et un moteur Docker actif
- Pour publier l'image : compte Docker Hub et token personnel Docker Hub (PAT)

## Démarrage local

### Avec Python

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload
```

L'API est disponible sur `http://127.0.0.1:8000`. La documentation interactive se trouve sur `/docs`.

### Avec Docker et l'observabilité

```powershell
docker compose up --build
```

| Service | Adresse | Identifiants locaux |
| --- | --- | --- |
| API / Swagger | <http://localhost:8000/docs> | aucun |
| Métriques Prometheus | <http://localhost:8000/metrics> | aucun |
| Prometheus | <http://localhost:9090> | aucun |
| Grafana | <http://localhost:3000> | `admin` / `devops-local` |
| Jaeger | <http://localhost:16686> | aucun |

Le tableau « DevOps API overview » est chargé automatiquement dans Grafana. Il suit le débit des requêtes, la latence p95 et les réponses par code HTTP. Changez le mot de passe local de Grafana en définissant `GRAFANA_ADMIN_PASSWORD` avant de lancer Compose. Ces identifiants par défaut sont réservés à une démonstration locale.

Si le port `8000` est déjà utilisé, choisissez un port hôte avant le démarrage, par exemple `$env:API_HOST_PORT=18000`; ouvrez alors Swagger sur `http://localhost:18000/docs`. Prometheus, Grafana et Jaeger acceptent aussi les variables `PROMETHEUS_HOST_PORT`, `GRAFANA_HOST_PORT` et `JAEGER_HOST_PORT`.

Arrêter et supprimer les conteneurs :

```powershell
docker compose down
```

## API

| Méthode | Route | Résultat |
| --- | --- | --- |
| `GET` | `/health` | état de santé |
| `GET` | `/metrics` | métriques Prometheus |
| `GET` | `/tasks` | liste des tâches |
| `POST` | `/tasks` | crée une tâche (`{"title":"Lire le brief"}`) |
| `GET` | `/tasks/{task_id}` | lit une tâche |
| `DELETE` | `/tasks/{task_id}` | supprime une tâche |

Le stockage des tâches est en mémoire et est réinitialisé au redémarrage. Il sert à la démonstration DevOps, pas à conserver des données de production.

## CI, sécurité et publication

Le workflow `.github/workflows/ci.yml` s'exécute sur les pull requests vers `main` et les pushs vers `main`. Il installe Python 3.12, lance les tests existants, analyse `app/` avec Bandit et construit l'image. Après configuration des secrets Docker Hub, un push vers `main` publie les tags `latest` et le SHA du commit.

Dans GitHub, ajoutez ces secrets au dépôt sous **Settings → Secrets and variables → Actions** :

- `DOCKERHUB_USERNAME` : votre identifiant Docker Hub
- `DOCKERHUB_TOKEN` : un PAT Docker Hub avec les droits de lecture/écriture

Créez le PAT dans Docker Hub et collez-le directement dans le secret GitHub. Ne l'ajoutez jamais aux fichiers du dépôt ni à un message. Sans ces deux secrets, les étapes tests, SAST et build fonctionnent; l'étape de publication est ignorée.

Le workflow `.github/workflows/dast.yml` lance OWASP ZAP Baseline contre l'API à chaque pull request et push vers `main`. Pour l'exécuter manuellement : **Actions → DAST → Run workflow**.

Depuis le poste local, lancez aussi le scan avec :

```powershell
docker compose up -d api
docker compose --profile security run --rm zap
docker compose down
```

## Déploiement Kubernetes sur Minikube

Le script télécharge les images d'observabilité, construit l'API dans Minikube, charge les images localement et applique les manifests :

```powershell
minikube -p devops-project start --driver=docker
.\scripts\deploy.ps1
kubectl --context=devops-project get pods -n devops-project
kubectl --context=devops-project port-forward -n devops-project svc/devops-project-api 8000:8000
```

La commande `port-forward` reste au premier plan; gardez-la ouverte. L'API est ensuite disponible sur `http://localhost:8000/docs`. Dans d'autres terminaux, ouvrez les interfaces :

```powershell
kubectl --context=devops-project port-forward -n devops-project svc/prometheus 9090:9090
kubectl --context=devops-project port-forward -n devops-project svc/grafana 3000:3000
kubectl --context=devops-project port-forward -n devops-project svc/jaeger 16686:16686
```

Grafana utilise ici `admin` / `devops-local`. Pour retirer toutes les ressources du projet :

```powershell
.\scripts\undeploy.ps1
```

Le déploiement Minikube est manuel depuis le poste local. GitHub Actions ne peut pas joindre le cluster Minikube d'un poste personnel; le workflow automatise les contrôles et la publication, puis le script réalise le déploiement local.

## Journalisation, métriques et traces

- Les logs de requête sont écrits en JSON sur stdout et comprennent la route, la méthode, le statut, la durée et l'identifiant de trace lorsqu'il existe.
- Prometheus collecte `/metrics` toutes les 15 secondes. Les étiquettes utilisent les modèles de route FastAPI (`/tasks/{task_id}`) afin d'éviter une série différente par identifiant de tâche.
- OpenTelemetry instrumente les requêtes FastAPI et exporte les traces en OTLP/HTTP vers Jaeger (`4318`). Consultez les traces dans l'interface Jaeger.

## Structure

```text
app/                         API FastAPI
tests/                       tests unitaires
.github/workflows/           CI/CD et DAST
k8s/                         manifests Kubernetes
monitoring/                  configuration Prometheus et Grafana
scripts/                     déploiement et retrait Minikube
docs/rapport.md              rapport de synthèse
docs/presentation.md         support de présentation en 8 diapositives
docs/rapport.docx            rapport final modifiable
output/pdf/rapport.pdf       rapport final prêt à imprimer
docs/assets/                 visuel de couverture du support
```

Le support visuel modifiable en 8 diapositives est également disponible dans le document de présentation lié à cette conversation Codex; exportez-le en PowerPoint ou en PDF depuis l'interface de présentation pour le joindre à votre rendu. `docs/presentation.md` contient le plan oral correspondant.

## Résultats vérifiés

- Tests unitaires : 5 réussis.
- Bandit : aucune alerte de gravité moyenne ou élevée (`-ll`).
- OWASP ZAP Baseline : 0 échec, 59 contrôles réussis et 9 avertissements à examiner. Les avertissements signalent surtout des en-têtes HTTP et la documentation Swagger; le scan ne prouve pas l'absence de vulnérabilités.
- Minikube : API, Prometheus, Grafana et Jaeger vérifiés prêts (4 pods `1/1`).
- Docker Hub : l'image `moeness2003/devops-project-api` a été publiée avec les tags `latest` et `4e5bef3129379ee464134a9f59a9e06889fe0d64`. Pour publier les prochains commits de `main`, les secrets Docker Hub doivent rester disponibles dans GitHub Actions.

## Limites connues

- Les tâches sont en mémoire, sans base de données ni authentification.
- L'API, Jaeger et les mots de passe d'observabilité sont configurés pour un exercice local; ne les exposez pas tels quels sur Internet.
- Le déploiement Kubernetes suppose l'image construite localement dans Minikube. Pour un cluster distant, adaptez l'image publiée et ajoutez un mécanisme de secrets adapté.

# Rapport de projet DevOps

## Objectif

Ce projet met en place un cycle DevOps pour une petite API de gestion de tâches. Le but est de livrer une application conteneurisée, contrôlée automatiquement à chaque changement, observable pendant son exécution et déployable sur un cluster Kubernetes local. Le dépôt peut être développé individuellement; la revue par un camarade reste une activité de collaboration à organiser avec l'enseignant si nécessaire.

## Application et conteneur

L'API REST utilise FastAPI. Elle permet de créer, lister, consulter et supprimer des tâches, et expose `/health` et `/metrics`. Les tâches sont stockées en mémoire afin de garder l'exercice simple. L'image utilise Python 3.12 slim, installe les dépendances d'exécution séparément des outils de développement et exécute le serveur avec un utilisateur non privilégié. Le endpoint de santé est également utilisé par Docker Compose et par les sondes Kubernetes.

## Intégration et livraison continues

Le workflow GitHub Actions s'exécute sur les pull requests vers `main` et les commits de `main`. Il installe Python 3.12, lance les tests unitaires déjà présents, analyse le code de l'API avec Bandit et construit l'image. Quand les secrets Docker Hub sont configurés, une fusion vers `main` publie des tags `latest` et basés sur le SHA du commit. Le workflow DAST lance l'API puis un scan OWASP ZAP Baseline. Ces contrôles donnent un retour automatisé avant la livraison.

Le déploiement vers Minikube s'effectue avec `scripts/deploy.ps1` sous Windows ou `scripts/deploy.sh` sous Linux/macOS. Le script construit l'image dans le cluster, applique les manifests Kubernetes et attend que l'API soit prête. La publication d'image est automatisée dans GitHub Actions; le cluster Minikube installé sur un poste privé n'est pas joignable depuis un runner GitHub hébergé, donc son déploiement est déclenché localement.

## Sécurité et observabilité

Bandit fournit une analyse statique des risques Python courants. OWASP ZAP Baseline examine l'API lancée dans Docker. Le conteneur et le pod API s'exécutent sans privilèges, et Kubernetes applique des limites de ressources, des sondes HTTP, un système de fichiers en lecture seule et la suppression des capabilities Linux. Les secrets de publication sont enregistrés dans les paramètres du dépôt GitHub et ne sont jamais stockés dans le code.

Les logs de requête sont structurés en JSON sur la sortie standard et incluent méthode, route, statut, durée et identifiant de trace lorsque disponible. Prometheus collecte les compteurs de requêtes et les histogrammes de latence. Grafana provisionne une vue du débit, de la latence p95 et du statut HTTP. OpenTelemetry instrumente les requêtes FastAPI et envoie les traces en OTLP/HTTP à Jaeger. Ces services peuvent fonctionner ensemble avec Docker Compose ou Kubernetes.

## Résultat et limites

Le dépôt contient le code de l'API, sa suite de tests, les images et services Compose, les workflows CI/CD et DAST, les configurations d'observabilité, les manifests Kubernetes, des scripts de déploiement, ce rapport et un support de présentation. Les étapes automatisées sont décrites dans le README afin de rendre le projet reproductible.

Les tâches ne sont pas persistées et l'API n'a pas d'authentification; il s'agit d'une démonstration destinée à un environnement local. Les identifiants Grafana de démonstration doivent être changés avant toute exposition. Une suite possible serait d'ajouter une base de données, une authentification et un cluster distant avec une stratégie de secrets et de déploiement dédiée.

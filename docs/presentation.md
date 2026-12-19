# Présentation — Projet DevOps API

Support oral suggéré : 5 à 7 minutes. Chaque section correspond à une diapositive.

Le support visuel modifiable en 8 diapositives est disponible dans le document de présentation créé dans ChatGPT Spaces. Exportez-le en PPTX ou PDF depuis l'interface avant de le déposer avec le rendu. Ce fichier Markdown sert de notes orales et de plan de secours.

## 1. Titre et objectif

**Projet DevOps : API de gestion de tâches**

- Construire et livrer une API REST de façon reproductible.
- Automatiser les contrôles de qualité et de sécurité.
- Observer l'application et la déployer sur Kubernetes local.

À dire : le dépôt illustre le parcours du code jusqu'au déploiement, en gardant une application volontairement petite.

## 2. Architecture

```text
Client → FastAPI → tâches en mémoire
            ├─ /metrics → Prometheus → Grafana
            ├─ traces OTLP → Jaeger
            └─ logs JSON → stdout Docker/Kubernetes
```

À dire : les services sont lancés avec Compose pour le développement et avec des manifests pour Minikube.

## 3. API et conteneur

- Routes de tâches : créer, lister, consulter, supprimer.
- Routes système : `/health`, `/metrics`, `/docs`.
- Image Python slim, utilisateur non-root, dépendances de production séparées.

À montrer : Swagger sur `/docs`, puis le Dockerfile et le service `api` de Compose.

## 4. CI et livraison

- Pull request vers `main` : tests unitaires, Bandit et build Docker.
- Push sur `main` : publication de l'image si les secrets Docker Hub sont présents.
- Tags publiés : `latest` et SHA du commit.

À dire : les identifiants de publication vivent dans les secrets GitHub, jamais dans le dépôt.

## 5. Sécurité

- SAST : Bandit analyse le code Python.
- DAST : OWASP ZAP Baseline examine l'API en cours d'exécution.
- Résultat du scan réalisé : 0 échec, 59 contrôles réussis, 9 avertissements.
- Exécution non-root, sondes de santé, limites de ressources et filesystem en lecture seule dans Kubernetes.

À dire : ces contrôles réduisent les erreurs fréquentes, mais ne remplacent pas une revue de sécurité complète.

## 6. Observabilité

- Prometheus collecte le débit et la latence des requêtes.
- Grafana présente le débit, la latence p95 et le statut HTTP.
- OpenTelemetry envoie les traces à Jaeger; les logs JSON contiennent l'identifiant de trace.

À montrer : le dashboard Grafana et une trace Jaeger après quelques appels à l'API.

## 7. Déploiement Minikube

- `scripts/deploy.ps1` construit l'image dans Minikube et applique les manifests.
- L'API est exposée localement avec `kubectl port-forward`.
- Prometheus, Grafana et Jaeger sont déployés dans le namespace `devops-project`.

À dire : le déploiement vers Minikube est local car le cluster du poste n'est pas accessible au runner GitHub hébergé.

## 8. Bilan et suites possibles

- Cycle automatisé et reproductible du contrôle au déploiement.
- Limites actuelles : données en mémoire, pas d'authentification, observabilité conçue pour une démo locale.
- Suites : base de données, authentification, tests d'intégration et déploiement sur un cluster distant.

À conclure : le projet couvre les pratiques DevOps principales tout en exposant clairement les limites de l'application de démonstration.

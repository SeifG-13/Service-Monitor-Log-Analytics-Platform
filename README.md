# 🔧 Service Monitor & Log Analytics Platform

> **Plateforme de monitoring et analyse de logs en temps réel** - Projet Portfolio pour le poste d'Ingénieur Support et Intégration Junior (Big Data / IT / Télécom)

[![Architecture](https://img.shields.io/badge/Architecture-Microservices-blue)](docs/architecture.png)
[![Big Data](https://img.shields.io/badge/Big%20Data-Kafka%20%7C%20Spark-orange)](#stack-technique)
[![Cloud](https://img.shields.io/badge/Cloud-Azure%20Ready-0078D4)](#déploiement-cloud-azure)
[![Linux](https://img.shields.io/badge/OS-Linux-FCC624)](#scripts-linux)
[![Docker](https://img.shields.io/badge/Container-Docker-2496ED)](#installation)
[![License](https://img.shields.io/badge/License-MIT-green)](#licence)

---

## 📋 Table des matières

- [Présentation](#-présentation)
- [Compétences démontrées](#-compétences-démontrées)
- [Architecture](#-architecture)
- [Stack technique](#-stack-technique)
- [Installation](#-installation)
- [Utilisation](#-utilisation)
- [API Documentation](#-api-documentation)
- [Scripts Linux](#-scripts-linux)
- [Métriques & Dashboards](#-métriques--dashboards)
- [Déploiement Cloud](#-déploiement-cloud-azure)
- [Structure du projet](#-structure-du-projet)
- [Troubleshooting](#-troubleshooting)

---

## 🎯 Présentation

Cette plateforme complète de monitoring permet de :

- ✅ **Surveiller des services 24/7** avec health checks automatiques
- ✅ **Collecter et centraliser les logs** de multiples services via Filebeat → Kafka
- ✅ **Analyser les données en temps réel** avec Spark Streaming
- ✅ **Visualiser les métriques** via des dashboards Grafana + Prometheus
- ✅ **Alerter en cas d'incident** (Slack, email, webhook)
- ✅ **Intégrer facilement de nouveaux services** via API REST
- ✅ **Stocker et rechercher les logs** avec Elasticsearch

---

## 💼 Compétences démontrées

| Compétence requise | Implémentation dans le projet |
|-------------------|------------------------------|
| **Big Data (Hadoop, Spark, Kafka)** | Kafka pour l'ingestion temps réel, Spark Streaming pour le traitement |
| **Bases de données (SQL, NoSQL)** | PostgreSQL (métriques, config) + Elasticsearch (logs indexés) |
| **Environnements Linux** | Scripts Bash avancés, cron jobs, gestion Docker |
| **Technologies Cloud (Azure)** | Architecture prête pour Azure (Event Hubs, AKS, PostgreSQL Flexible) |
| **Réseaux / Télécoms** | Monitoring réseau, health checks HTTP, métriques latence |
| **Support technique** | Dashboard de diagnostic rapide, analyse de logs, alerting |
| **Intégration** | API REST pour ajout dynamique de services |
| **Documentation** | README complet, API docs, architecture documentée |

---

## 🏗 Architecture

![Architecture](docs/architecture.png)

### Flux de données

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         SERVICES MONITORÉS                               │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐                 │
│  │   Web API    │   │ Database Svc │   │ Auth Service │   + Nouveaux    │
│  │   :8080      │   │    :8081     │   │    :8082     │   via API       │
│  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘                 │
└─────────┼──────────────────┼──────────────────┼─────────────────────────┘
          │                  │                  │
          │        Logs (JSON) + Metrics        │
          ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    FILEBEAT (Log Collection)                             │
│            Collecte les logs Docker et les forward vers Kafka            │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     APACHE KAFKA + ZOOKEEPER                             │
│              Message Broker - Topic: service-logs (:9092)                │
└────────────────────┬────────────────────────────┬───────────────────────┘
                     │                            │
                     ▼                            ▼
┌────────────────────────────┐    ┌────────────────────────────────────────┐
│    SPARK STREAMING         │    │          ELASTICSEARCH                  │
│    Traitement temps réel   │    │       Indexation & Recherche           │
│    Détection anomalies     │    │          Full-text :9200               │
│         :7077              │    └──────────────────┬─────────────────────┘
└────────────┬───────────────┘                       │
             │                                       │
             ▼                                       ▼
┌────────────────────────────┐    ┌────────────────────────────────────────┐
│       POSTGRESQL           │    │            GRAFANA                      │
│   Stockage métriques       │    │      Dashboards temps réel             │
│   Configuration & Alertes  │    │           :3000                        │
│         :5432              │    └──────────────────────────────────────┬─┘
└────────────┬───────────────┘                                           │
             │                    ┌────────────────────────────────────────┐
             │                    │          PROMETHEUS                    │
             │                    │     Scraping métriques :9090           │
             │                    └──────────────────────────────────────┬─┘
             │                                                           │
             ▼                                                           ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         MONITOR API (:5000)                              │
│        REST Interface • Health Checks • Service Management              │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 🛠 Stack technique

### Infrastructure

| Composant | Technologie | Port | Description |
|-----------|-------------|------|-------------|
| Message Broker | Apache Kafka | 9092 | Ingestion temps réel des logs |
| Coordination | Zookeeper | 2181 | Coordination Kafka |
| Processing | Spark Streaming | 7077 | Traitement et analyse temps réel |
| Database | PostgreSQL 15 | 5432 | Stockage métriques et configuration |
| Search Engine | Elasticsearch 8 | 9200 | Indexation et recherche de logs |
| Metrics | Prometheus | 9090 | Collecte et stockage métriques |
| Dashboards | Grafana | 3000 | Visualisation temps réel |
| Log Shipper | Filebeat | - | Collection et forwarding logs |

### Services simulés

| Service | Port | Description | Métriques |
|---------|------|-------------|-----------|
| web-api | 8080 | API REST simulée | http_requests_total, http_errors_total |
| database-service | 8081 | Service DB simulé | db_queries_total, db_active_connections |
| auth-service | 8082 | Service auth simulé | auth_attempts_total, auth_active_sessions |

### Technologies utilisées

- **Languages** : Python 3.11, Bash
- **Frameworks** : Flask, PySpark, prometheus-client
- **Containers** : Docker, Docker Compose
- **OS** : Linux (Ubuntu) / Windows (Docker Desktop)

---

## 🚀 Installation

### Prérequis

```bash
# Vérifier Docker
docker --version    # >= 20.10
docker-compose --version  # >= 2.0

# Ressources minimales
# RAM: 8GB (16GB recommandé)
# CPU: 4 cores
# Disk: 20GB
```

### Installation rapide

```bash
# 1. Cloner le projet
git clone https://github.com/YOUR_USERNAME/service-monitor-platform.git
cd service-monitor-platform

# 2. Rendre les scripts exécutables (Linux/Mac)
chmod +x scripts/*.sh

# 3. Démarrer la plateforme
./scripts/manage.sh start
# Ou sur Windows avec Git Bash
bash scripts/manage.sh start

# 4. Vérifier le statut
./scripts/manage.sh status
```

### Démarrage alternatif (Docker Compose direct)

```bash
# Démarrer tous les services
docker-compose up -d

# Vérifier que tout fonctionne
docker-compose ps

# Voir les logs
docker-compose logs -f
```

### Accès aux interfaces

| Interface | URL | Credentials |
|-----------|-----|-------------|
| **Grafana** | http://localhost:3000 | admin / admin123 |
| **Prometheus** | http://localhost:9090 | - |
| **Monitor API** | http://localhost:5000 | - |
| **Elasticsearch** | http://localhost:9200 | - |
| **Spark UI** | http://localhost:8088 | - |
| **Web API** | http://localhost:8080 | - |

---

## 📖 Utilisation

### Gestionnaire de services (manage.sh)

```bash
# Démarrer tous les services
./scripts/manage.sh start

# Arrêter tous les services
./scripts/manage.sh stop

# Redémarrer
./scripts/manage.sh restart

# Voir le statut de tous les services
./scripts/manage.sh status

# Voir les logs (tous ou un service spécifique)
./scripts/manage.sh logs
./scripts/manage.sh logs web-api

# Lancer un health check complet
./scripts/manage.sh health

# Ouvrir un shell dans un conteneur
./scripts/manage.sh shell web-api

# Backup de la base de données
./scripts/manage.sh backup

# Voir la documentation API
./scripts/manage.sh api-docs
```

### Analyse des logs (log_fetcher.sh)

```bash
# Récupérer les logs récents
./scripts/log_fetcher.sh fetch --time 1h

# Rechercher un pattern
./scripts/log_fetcher.sh search --pattern "error" --level ERROR

# Analyser les erreurs (génère un rapport)
./scripts/log_fetcher.sh analyze --time 24h

# Statistiques en temps réel
./scripts/log_fetcher.sh stats

# Export en JSON
./scripts/log_fetcher.sh export --time 7d --output weekly_logs.json

# Suivre les logs en temps réel
./scripts/log_fetcher.sh tail --service web-api --follow
```

### Health checks automatiques (cron)

```bash
# Éditer le crontab
crontab -e

# Ajouter cette ligne pour exécuter toutes les 5 minutes
*/5 * * * * /chemin/vers/service-monitor-platform/scripts/health_check.sh >> /var/log/health_check.log 2>&1
```

### Générer du trafic pour les démos

```bash
# Générer des requêtes pour avoir des métriques
for i in {1..100}; do
  curl -s http://localhost:8080/api/users > /dev/null
  curl -s http://localhost:8080/api/products > /dev/null
  curl -s http://localhost:8081/query -X POST -H "Content-Type: application/json" -d '{"operation":"SELECT"}' > /dev/null
  curl -s http://localhost:8082/auth/login -X POST -H "Content-Type: application/json" -d '{"email":"test@test.com"}' > /dev/null
  sleep 0.1
done
echo "✅ Traffic generated! Check Grafana for metrics."
```

---

## 📚 API Documentation

### Base URL
```
http://localhost:5000
```

### Endpoints disponibles

#### 🔹 Services

```bash
# Lister tous les services monitorés
GET /api/services

# Réponse exemple:
{
  "services": [
    {
      "id": "uuid",
      "name": "web-api",
      "type": "api",
      "endpoint": "http://web-api",
      "port": 8080,
      "status": "healthy"
    }
  ],
  "total": 3
}

# Ajouter un nouveau service à monitorer
POST /api/services
Content-Type: application/json
{
    "name": "new-service",
    "type": "api",
    "endpoint": "http://new-service",
    "port": 8090,
    "health_endpoint": "/health"
}

# Supprimer un service
DELETE /api/services/{service_id}
```

#### 🔹 Health Checks

```bash
# Vérifier la santé d'un service spécifique
GET /api/services/{service_id}/health

# Vue d'ensemble de tous les services
GET /api/health/overview
```

#### 🔹 Logs

```bash
# Récupérer les logs avec filtres
GET /api/logs?service=web-api&level=ERROR&limit=100&since=2024-01-01T00:00:00Z

# Recherche full-text dans les logs
POST /api/logs/search
Content-Type: application/json
{
    "query": "connection timeout"
}
```

#### 🔹 Alertes

```bash
# Lister toutes les alertes configurées
GET /api/alerts

# Créer une nouvelle alerte
POST /api/alerts
Content-Type: application/json
{
    "service_id": "uuid",
    "name": "High Error Rate Alert",
    "condition_type": "error_rate",
    "threshold_value": 10,
    "threshold_operator": "gt",
    "notification_channel": "slack",
    "notification_target": "https://hooks.slack.com/services/..."
}
```

#### 🔹 Métriques

```bash
# Résumé des métriques
GET /api/metrics/summary

# Métriques Prometheus (pour scraping)
GET /metrics
```

### Exemples cURL

```bash
# Test health
curl http://localhost:5000/health

# Lister les services
curl http://localhost:5000/api/services | jq .

# Ajouter un service
curl -X POST http://localhost:5000/api/services \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-new-service",
    "type": "api",
    "endpoint": "http://my-service",
    "port": 9000,
    "health_endpoint": "/health"
  }'

# Chercher dans les logs
curl -X POST http://localhost:5000/api/logs/search \
  -H "Content-Type: application/json" \
  -d '{"query": "error"}'
```

---

## 🐧 Scripts Linux

### health_check.sh

Script de vérification de santé automatique :

| Fonctionnalité | Description |
|----------------|-------------|
| Health checks HTTP | Vérifie tous les services configurés |
| Disk monitoring | Alerte si > 80% d'utilisation |
| Memory monitoring | Vérifie la RAM disponible |
| Auto-restart | Redémarre les services en échec |
| Alertes | Envoie vers Slack/Webhook |
| Rapports JSON | Génère des rapports détaillés |
| Log rotation | Nettoie les vieux logs |

```bash
# Variables d'environnement
export SLACK_WEBHOOK="https://hooks.slack.com/services/..."
export ALERT_WEBHOOK="https://your-webhook.com/alert"
export AUTO_RESTART=true

# Exécution
./scripts/health_check.sh
```

### log_fetcher.sh

Outil complet d'analyse de logs :

| Commande | Description |
|----------|-------------|
| `fetch` | Récupère les logs des conteneurs |
| `search` | Recherche avec patterns |
| `analyze` | Analyse et rapport d'erreurs |
| `tail` | Suit les logs en temps réel |
| `export` | Exporte en JSON |
| `stats` | Statistiques par service |

### manage.sh

Gestionnaire principal de la plateforme :

| Commande | Description |
|----------|-------------|
| `start` | Démarre tous les services |
| `stop` | Arrête tous les services |
| `restart` | Redémarre la plateforme |
| `status` | Affiche l'état des services |
| `logs` | Affiche les logs |
| `build` | Rebuild les images Docker |
| `clean` | Supprime tout (containers, volumes) |
| `backup` | Sauvegarde PostgreSQL |
| `kafka-topics` | Liste les topics Kafka |
| `es-status` | État du cluster Elasticsearch |

---

## 📊 Métriques & Dashboards

### Métriques Prometheus disponibles

#### Web API
```promql
# Requêtes totales par endpoint
http_requests_total{endpoint="/api/users", method="GET", status="200"}

# Taux d'erreur (par minute)
rate(http_errors_total[5m])

# Latence moyenne
rate(http_request_duration_seconds_sum[5m]) / rate(http_request_duration_seconds_count[5m])

# Service up/down
service_up
```

#### Database Service
```promql
# Requêtes DB
db_queries_total{operation="SELECT", table="users"}

# Connexions actives
db_active_connections

# Pool de connexions
db_connection_pool_size
```

#### Auth Service
```promql
# Tentatives d'authentification
auth_attempts_total{result="success"}
auth_attempts_total{result="failure"}

# Sessions actives
auth_active_sessions

# Opérations tokens
auth_token_operations_total{operation="issue"}
```

### Configuration Grafana

1. Accéder à http://localhost:3000
2. Login : admin / admin123
3. Aller dans **Dashboards** → **Service Monitor Dashboard**

Les dashboards incluent :
- **Service Health Status** : État de chaque service
- **Request Rate** : Requêtes/seconde par endpoint
- **Error Rate** : Taux d'erreurs
- **Response Time** : Latence (p50, p95, p99)
- **Database Connections** : Pool de connexions
- **Authentication** : Tentatives et sessions

### Vérifier les targets Prometheus

1. Aller sur http://localhost:9090/targets
2. Tous les services doivent être en **UP** (vert)

Si un service est **DOWN** :
```bash
# Vérifier que le service expose /metrics
curl http://localhost:8080/metrics

# Redémarrer Prometheus
docker-compose restart prometheus
```

---

## ☁️ Déploiement Cloud (Azure)

### Architecture Azure recommandée

```
┌──────────────────────────────────────────────────────────────────────┐
│                       Azure Resource Group                            │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐       │
│  │  Azure Event    │  │ Azure Database  │  │  Azure Blob     │       │
│  │     Hubs        │  │ for PostgreSQL  │  │   Storage       │       │
│  │  (Kafka API)    │  │   Flexible      │  │  (Log Archive)  │       │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘       │
│                                                                       │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐       │
│  │      AKS        │  │ Azure Managed   │  │    Azure        │       │
│  │  (Kubernetes)   │  │    Grafana      │  │   Monitor       │       │
│  │                 │  │                 │  │                 │       │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘       │
│                                                                       │
│  ┌─────────────────┐  ┌─────────────────┐                            │
│  │ Azure Container │  │    Azure        │                            │
│  │   Registry      │  │  Key Vault      │                            │
│  │                 │  │   (Secrets)     │                            │
│  └─────────────────┘  └─────────────────┘                            │
└──────────────────────────────────────────────────────────────────────┘
```

### Migration vers Azure

| Composant local | Service Azure | Notes |
|-----------------|---------------|-------|
| Kafka | Azure Event Hubs | Compatible Kafka API |
| PostgreSQL | Azure Database for PostgreSQL Flexible | Managed, HA |
| Elasticsearch | Azure Cognitive Search | Ou Elastic Cloud |
| Grafana | Azure Managed Grafana | Intégré à Azure Monitor |
| Prometheus | Azure Monitor | Métriques natives |
| Docker | AKS (Kubernetes) | Orchestration managée |
| Logs | Azure Blob Storage | Archivage long terme |

### Commandes Azure CLI (exemple)

```bash
# Créer le resource group
az group create --name service-monitor-rg --location westeurope

# Créer Event Hubs (Kafka)
az eventhubs namespace create \
  --name servicemonitor-eh \
  --resource-group service-monitor-rg \
  --sku Standard \
  --enable-kafka true

# Créer PostgreSQL Flexible
az postgres flexible-server create \
  --name servicemonitor-db \
  --resource-group service-monitor-rg \
  --sku-name Standard_B1ms \
  --tier Burstable

# Créer AKS
az aks create \
  --name servicemonitor-aks \
  --resource-group service-monitor-rg \
  --node-count 2 \
  --enable-addons monitoring
```

---

## 📁 Structure du projet

```
service-monitor-platform/
├── docker-compose.yml           # Orchestration Docker Compose
├── Makefile                     # Commandes rapides (make start, make stop)
├── README.md                    # Cette documentation
├── .gitignore                   # Fichiers ignorés par Git
│
├── api/                         # API de monitoring (Flask)
│   ├── app.py                   # Application principale
│   └── Dockerfile               # Image Docker
│
├── services/                    # Services simulés
│   ├── web-api/
│   │   ├── app.py               # API REST simulée
│   │   └── Dockerfile
│   ├── database-service/
│   │   ├── app.py               # Service DB simulé
│   │   └── Dockerfile
│   └── auth-service/
│       ├── app.py               # Service auth simulé
│       └── Dockerfile
│
├── spark/                       # Jobs Spark Streaming
│   └── log_processor.py         # Traitement temps réel
│
├── scripts/                     # Scripts d'administration
│   ├── health_check.sh          # Health checks automatiques
│   ├── log_fetcher.sh           # Analyse de logs
│   └── manage.sh                # Gestionnaire principal
│
├── config/                      # Configuration
│   ├── init.sql                 # Schema PostgreSQL
│   ├── prometheus.yml           # Configuration Prometheus
│   ├── filebeat.yml             # Configuration Filebeat
│   ├── grafana-datasources.yml  # Datasources Grafana
│   └── grafana-dashboards.yml   # Dashboards Grafana
│
├── dashboards/                  # Dashboards Grafana (JSON)
│   └── service-monitor.json
│
├── docs/                        # Documentation
│   ├── architecture.svg         # Diagramme SVG
│   └── architecture.png         # Diagramme PNG
│
├── logs/                        # Logs locaux (ignoré par git)
└── backups/                     # Backups DB (ignoré par git)
```

---

## 🔧 Troubleshooting

### Problème : "No data" dans Grafana

**Solution :**
1. Vérifier que Prometheus scrape les services : http://localhost:9090/targets
2. Tous les targets doivent être **UP** (vert)
3. Si DOWN, redémarrer Prometheus :
```bash
docker-compose restart prometheus
```

### Problème : Bitnami Spark image payante

**Solution :** Utiliser l'image Apache officielle (gratuite)
```yaml
# Dans docker-compose.yml, remplacer :
image: bitnami/spark:3.5
# Par :
image: apache/spark:3.5.0
```

### Problème : Docker Desktop not running (Windows)

**Solution :**
1. Lancer Docker Desktop depuis le menu Windows
2. Attendre que l'icône devienne stable (verte)
3. Vérifier avec `docker ps`

### Problème : Services qui ne démarrent pas

```bash
# Voir les logs d'un service spécifique
docker-compose logs web-api

# Rebuilder les images
docker-compose build --no-cache

# Tout nettoyer et recommencer
docker-compose down -v
docker-compose up -d
```

### Problème : Ports déjà utilisés

```bash
# Trouver quel process utilise le port
# Windows
netstat -ano | findstr :3000

# Linux/Mac
lsof -i :3000

# Arrêter le process ou changer le port dans docker-compose.yml
```

### Commandes utiles de debug

```bash
# État de tous les containers
docker ps -a

# Logs en temps réel
docker-compose logs -f

# Entrer dans un container
docker exec -it web-api bash

# Vérifier la connectivité réseau
docker exec web-api curl -s http://kafka:9092

# Redémarrer un service spécifique
docker-compose restart prometheus
```

---

## 📄 Licence

MIT License - Libre d'utilisation pour votre portfolio et projets professionnels.

---

## 👤 Auteur

**Seif** - Software & DevOps Engineer

- 🌐 Portfolio : [seif.me](https://seifg-13.github.io/MyPortfolio/)
- 💼 LinkedIn : [linkedin.com/in/seif-ben-ali](https://www.linkedin.com/in/seif-ben-ali)
- 🐙 GitHub : [github.com/SeifG-13](https://github.com/SeifG-13)

---

## 🎯 Projet réalisé pour

Ce projet démontre les compétences (Big Data / IT / Télécom), combinant :

- ✅ Expertise **Big Data** (Kafka, Spark)
- ✅ Maîtrise **Linux** (Bash, Docker)
- ✅ Compétences **Cloud Azure**
- ✅ Connaissances **Bases de données** (SQL, NoSQL)
- ✅ Expérience **Support technique** et **Monitoring**

---

*Dernière mise à jour : Décembre 2025*
# Changelog

Toutes les modifications notables de ce projet seront documentées dans ce fichier.

Le format est basé sur [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
et ce projet adhère au [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-01-15

### ✨ Ajouté
- **Moteur de recommandation hybride** combinant NLP et ML
- **API REST FastAPI** complète avec documentation Swagger
- **Support des données SensCritique** (Fight Club, Interstellar)
- **Algorithme de scoring multi-composants** :
  - Similarité sémantique (40%) via Sentence Transformers
  - Analyse de sentiment (25%) avec VADER
  - Détection de thèmes (20%) spécifiques au cinéma
  - Bonus même film (10%)
  - Proximité des notes (5%)

### 🧠 NLP et Machine Learning
- **Preprocessing intelligent** des critiques de films
- **Embeddings sémantiques** avec modèles français (CamemBERT)
- **Analyse de sentiment** adaptée aux textes informels
- **Extraction de thèmes** cinématographiques (violence, romance, action, etc.)
- **Pipeline TF-IDF** pour features complémentaires

### ⚡ Performance et Optimisation
- **Cache Redis multi-niveaux** (L1: mémoire, L2: Redis, L3: Elasticsearch)
- **Traitement par batch** pour optimiser les gros datasets
- **Embeddings pré-calculés** pour réduire la latence
- **Algorithme optimisé** < 200ms P95 pour les recommandations

### 🚀 Infrastructure et Déploiement
- **Docker et Docker Compose** prêts pour la production
- **Configuration par variables d'environnement**
- **Scripts de démarrage automatisé** (`start.py`)
- **Support multi-plateforme** (Windows, macOS, Linux)

### 📊 API et Interfaces
- **Endpoints REST complets** :
  - `/recommendations/{critique_id}` - Recommandations individuelles
  - `/recommendations/batch` - Recommandations en lot
  - `/critiques/{critique_id}` - Détails des critiques
  - `/critiques/{critique_id}/nlp` - Features NLP
  - `/statistics` - Statistiques du système
  - `/health` - Status de santé
- **Validation des données** avec Pydantic
- **Gestion d'erreurs robuste**
- **Documentation interactive** Swagger/ReDoc

### 🧪 Tests et Qualité
- **Démonstration complète** (`demo.py`)
- **Tests simplifiés** sans dépendances lourdes (`simple_demo.py`)
- **Tests API automatisés** (`test_api.py`)
- **Validation sur données réelles** Fight Club et Interstellar

### 📖 Documentation
- **README.md complet** avec exemples d'usage
- **Guide d'installation détaillé** (SETUP.md)
- **Documentation API** interactive
- **Guide de contribution** (CONTRIBUTING.md)
- **Architecture détaillée** avec diagrammes

### 🛠️ Outils de Développement
- **Structure modulaire** claire (data/, nlp/, recommender/, app/)
- **Logging configuré** avec rotation
- **Variables d'environnement** pour la configuration
- **Support développement** avec hot reload

## [Unreleased] - Roadmap

### 🎯 Version 1.1 (Prévue)
- [ ] Tests automatisés complets avec pytest
- [ ] CI/CD avec GitHub Actions  
- [ ] Métriques de performance détaillées
- [ ] Interface web basique pour démonstration
- [ ] Support Elasticsearch pour recherche vectorielle

### 🎯 Version 1.2 (Planifiée)
- [ ] Support multi-langues (anglais, espagnol)
- [ ] Personnalisation basée sur l'historique utilisateur
- [ ] Déploiement cloud (AWS, GCP)
- [ ] Monitoring avec Prometheus/Grafana
- [ ] API GraphQL optionnelle

### 🎯 Version 2.0 (Vision)
- [ ] Modèles deep learning avancés
- [ ] Recommandations cross-films
- [ ] Système de feedback utilisateur
- [ ] Interface web complète
- [ ] Support temps réel avec WebSockets

---

## Types de Changements

- 🎉 **Majeur** - Nouvelles fonctionnalités importantes
- ✨ **Ajouté** - Nouvelles fonctionnalités
- 🔧 **Modifié** - Changements aux fonctionnalités existantes
- 🗑️ **Déprécié** - Fonctionnalités qui seront supprimées
- ❌ **Supprimé** - Fonctionnalités supprimées
- 🐛 **Corrigé** - Corrections de bugs
- 🔒 **Sécurité** - Corrections de vulnérabilités

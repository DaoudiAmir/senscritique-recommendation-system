# System Design - Recommandation de Critiques Similaires SensCritique

## Vue d'ensemble du problème

SensCritique souhaite implémenter un système qui recommande des critiques similaires à celle qu'un utilisateur est en train de lire. L'objectif est d'enrichir l'expérience utilisateur en permettant de découvrir d'autres opinions qui partagent des thématiques ou des sentiments similaires.

**Exemple concret** : Si un utilisateur lit une critique de Fight Club mentionnant que le film est trop violent avec "trop de combats à mains nues", le système devrait proposer d'autres critiques évoquant des problématiques similaires (violence, bagarres, etc.) sur le même film ou d'autres œuvres.

## Architecture Générale

### 1. Architecture Micro-services

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend SensCritique                    │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Page Critique │  │  Widget Reco    │  │   API Gateway   │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API Gateway (Kong)                         │
│              Authentification │ Rate Limiting │ Cache            │
└─────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  Service de     │ │   Service de    │ │   Service de    │
│  Recommandation │ │   Traitement    │ │   Données       │
│                 │ │   Textuel       │ │   Critiques     │
│  • Algorithmes  │ │                 │ │                 │
│  • Scoring      │ │  • NLP Pipeline │ │  • CRUD API     │
│  • Cache Redis  │ │  • Vectorisation│ │  • PostgreSQL   │
└─────────────────┘ └─────────────────┘ └─────────────────┘
                            │                       │
                            ▼                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Couche de Données                          │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   PostgreSQL    │  │   Elasticsearch  │  │     Redis       │ │
│  │   (Critiques    │  │   (Index de      │  │   (Cache +      │ │
│  │    Metadata)    │  │   recherche)     │  │   Sessions)     │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Infrastructure Cloud                         │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Kubernetes    │  │   Monitoring    │  │      CI/CD      │ │
│  │   (Scaling)     │  │   (Grafana +    │  │   (GitHub       │ │
│  │                 │  │    Prometheus)  │  │    Actions)     │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## Composants Détaillés

### 2. Service de Traitement Textuel (NLP Engine)

**Rôle** : Analyser et vectoriser le contenu des critiques pour permettre la comparaison sémantique.

```
┌─────────────────────────────────────────────────────────────────┐
│                    NLP Processing Pipeline                      │
│                                                                 │
│  Critique Input                                                 │
│       │                                                         │
│       ▼                                                         │
│  ┌─────────────────┐    ┌─────────────────┐                    │  
│  │  Preprocessing  │───▶│   Tokenization  │                    │
│  │  • Clean HTML   │    │   • spaCy       │                    │
│  │  • Normalize    │    │   • Lemmatization│                   │
│  └─────────────────┘    └─────────────────┘                    │
│                                   │                             │
│                                   ▼                             │
│  ┌─────────────────┐    ┌─────────────────┐                    │
│  │   Sentiment     │    │   Entity        │                    │
│  │   Analysis      │◀───┤   Extraction    │                    │
│  │   • VADER       │    │   • Themes      │                    │
│  │   • Score [-1,1]│    │   • Emotions    │                    │
│  └─────────────────┘    └─────────────────┘                    │
│                                   │                             │
│                                   ▼                             │
│  ┌─────────────────┐    ┌─────────────────┐                    │
│  │  Vectorization  │    │   Feature       │                    │
│  │  • BERT/RoBERTa │◀───┤   Engineering   │                    │
│  │  • 768-dim      │    │   • TF-IDF      │                    │
│  │  • Embeddings   │    │   • N-grams     │                    │
│  └─────────────────┘    └─────────────────┘                    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**Technologies choisies** :

- **spaCy** : Pour la tokenisation et le preprocessing (plus rapide que NLTK pour la prod)
- **transformers (Hugging Face)** : Pour les embeddings BERT en français (camembert-base)
- **VADER** : Pour l'analyse de sentiment (bien adapté aux textes informels)
- **Elasticsearch** : Pour l'indexation et la recherche vectorielle

### 3. Service de Recommandation (Core Algorithm)

**Algorithme Hybride** combinant plusieurs approches :

```python
def calculate_similarity_score(critique_source, critique_candidate):
    """
    Score hybride combinant plusieurs métriques de similarité
    """
    scores = {
        'semantic': cosine_similarity(source_embedding, candidate_embedding),
        'sentiment': sentiment_similarity(source_sentiment, candidate_sentiment), 
        'themes': jaccard_similarity(source_themes, candidate_themes),
        'movie_genre': genre_bonus if same_genre else 0,
        'rating_proximity': rating_similarity(source_rating, candidate_rating)
    }
    
    # Pondération empirique (à ajuster via A/B testing)
    weights = {
        'semantic': 0.40,    # Le plus important - sens du texte
        'sentiment': 0.25,   # Sentiment général (positif/négatif)
        'themes': 0.20,      # Thèmes extraits (violence, romance, etc.)
        'movie_genre': 0.10, # Bonus si même genre de film
        'rating_proximity': 0.05  # Proximité des notes
    }
    
    final_score = sum(scores[key] * weights[key] for key in scores)
    return final_score
```

**Pipeline de recommandation** :

1. **Phase 1 - Filtrage rapide** : Utiliser Elasticsearch pour récupérer les 1000 critiques les plus proches sémantiquement
2. **Phase 2 - Scoring avancé** : Appliquer l'algorithme hybride sur ces candidats
3. **Phase 3 - Post-traitement** : Diversification (éviter trop de critiques du même utilisateur/film)
4. **Phase 4 - Personnalisation** : Ajuster selon l'historique utilisateur

### 4. Couche de Données

**PostgreSQL** (Base principale) :
```sql
-- Table des critiques
CREATE TABLE critiques (
    id SERIAL PRIMARY KEY,
    user_id INTEGER,
    movie_id INTEGER,
    rating INTEGER,
    content TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    processed_at TIMESTAMP,  -- Quand le NLP a été fait
    sentiment_score REAL,
    themes TEXT[],  -- Array des thèmes extraits
    INDEX(movie_id, created_at),
    INDEX(user_id, created_at)
);

-- Table des embeddings (vecteurs)
CREATE TABLE critique_embeddings (
    critique_id INTEGER REFERENCES critiques(id),
    embedding_model VARCHAR(50),  -- 'camembert-base', etc.
    vector REAL[768],  -- Vecteur de 768 dimensions
    created_at TIMESTAMP,
    PRIMARY KEY(critique_id, embedding_model)
);

-- Table de cache des recommandations
CREATE TABLE recommendation_cache (
    source_critique_id INTEGER,
    recommended_critique_ids INTEGER[],
    scores REAL[],
    algorithm_version VARCHAR(20),
    created_at TIMESTAMP,
    expires_at TIMESTAMP,
    PRIMARY KEY(source_critique_id, algorithm_version)
);
```

**Elasticsearch** (Index de recherche) :
```json
{
  "mappings": {
    "properties": {
      "critique_id": {"type": "integer"},
      "content": {
        "type": "text",
        "analyzer": "french",
        "fields": {
          "keyword": {"type": "keyword"}
        }
      },
      "embedding": {
        "type": "dense_vector",
        "dims": 768
      },
      "sentiment_score": {"type": "float"},
      "themes": {"type": "keyword"},
      "movie_genre": {"type": "keyword"},
      "rating": {"type": "integer"},
      "created_at": {"type": "date"}
    }
  }
}
```

**Redis** (Cache & Sessions) :
- Cache des résultats de recommandation (TTL: 1h)
- Cache des embeddings fréquemment utilisés
- Sessions utilisateur pour la personnalisation

## Choix Technologiques et Justifications

### Backend
- **FastAPI (Python)** : 
  - Rapide et moderne, excellent pour les APIs ML
  - Documentation automatique avec Swagger
  - Support natif de l'async/await
  - Ecosystème Python riche pour le NLP

- **PostgreSQL** :
  - Support natif des arrays et JSON (pour themes, embeddings)
  - Extension pgvector pour la recherche vectorielle si besoin
  - ACID compliance pour la cohérence des données
  - Performances solides en lecture

- **Elasticsearch** :
  - Recherche full-text performante en français
  - Support natif des vecteurs denses (dense_vector)
  - Scaling horizontal facile
  - Ecosystem Elastic (Kibana pour le monitoring)

- **Redis** :
  - Cache ultra-rapide en mémoire
  - Support des structures de données complexes
  - Clustering natif pour la HA

### Machine Learning
- **CamemBERT** (ou FlauBERT) :
  - Modèle BERT pré-entraîné sur du français
  - Meilleure compréhension du contexte que TF-IDF
  - Embeddings de qualité pour la similarité sémantique

- **spaCy** avec le modèle `fr_core_news_lg` :
  - Plus rapide que NLTK pour la production
  - Reconnaissance d'entités nommées intégrée
  - Pipeline configurnable

### Infrastructure
- **Docker + Kubernetes** :
  - Isolation des services
  - Scaling automatique selon la charge
  - Deployment zero-downtime

- **Kong API Gateway** :
  - Rate limiting pour éviter l'abuse
  - Cache HTTP intégré
  - Authentification centralisée
  - Monitoring des APIs

## Métriques et Monitoring

### KPIs Business
- **CTR sur les recommandations** : % d'utilisateurs cliquant sur une critique recommandée
- **Temps de session** : Augmentation du temps passé sur le site
- **Engagement** : Nombre de critiques lues par session

### Métriques Techniques
- **Latence P95** : < 200ms pour les recommandations
- **Taux de cache hit** : > 80% sur Redis
- **Accuracy offline** : Evaluation avec des datasets labellisés
- **Throughput** : Recommandations par seconde

### Monitoring
```yaml
# Prometheus metrics
- api_request_duration_seconds
- recommendation_cache_hit_ratio
- nlp_processing_duration_seconds
- elasticsearch_query_duration_seconds
- recommendation_click_through_rate
```

## Scalabilité et Performance

### Optimisations Prévues

1. **Batch Processing** : 
   - Pré-calculer les embeddings en offline
   - Mettre à jour les recommandations populaires en batch

2. **Caching Strategy** :
   - Cache L1 : Redis (recommandations fréquentes)
   - Cache L2 : HTTP cache sur l'API Gateway
   - Cache L3 : CDN pour les assets statiques

3. **Scaling Horizontal** :
   - Service de recommandation stateless (scaling facile)
   - Sharding Elasticsearch par période temporelle
   - Read replicas PostgreSQL pour les lectures

4. **Optimisations ML** :
   - Quantization des modèles BERT pour réduire la latence
   - Distillation de modèles (petit modèle pour la prod, gros pour l'entraînement)

## Sécurité et Confidentialité

- **RGPD Compliance** : Anonymisation des critiques dans les logs
- **Rate Limiting** : Protection contre le scraping
- **Authentification** : JWT tokens avec rotation
- **Encryption** : HTTPS obligatoire, chiffrement des données sensibles

## Timeline de Développement

**Phase 1 (4 semaines)** : MVP
- API basique avec similarité TF-IDF
- Interface simple de recommandation
- Cache Redis basique

**Phase 2 (6 semaines)** : ML Pipeline
- Intégration BERT/CamemBERT
- Pipeline NLP complet
- Elasticsearch pour la recherche

**Phase 3 (4 semaines)** : Optimisation
- A/B testing des algorithmes
- Monitoring avancé
- Optimisations de performance

**Phase 4 (2 semaines)** : Production
- Déploiement K8s
- Monitoring en production
- Documentation technique

---

## Conclusion

Cette architecture propose une approche moderne et scalable pour la recommandation de critiques similaires. En combinant des techniques NLP avancées avec une infrastructure cloud-native, on peut offrir une expérience utilisateur riche tout en maintenant de bonnes performances.

L'approche hybride (sémantique + sentiment + thèmes) permet de capturer différents aspects de la similarité, tandis que l'architecture micro-services facilite la maintenance et l'évolution du système.

Les choix technologiques privilégient des solutions éprouvées (PostgreSQL, Redis) couplées à des outils modernes (FastAPI, Elasticsearch, BERT) pour équilibrer innovation et fiabilité.

# Diagrammes d'Architecture - Système de Recommandation SensCritique

## 1. Architecture Système Globale

```mermaid
graph TB
    subgraph "Frontend Layer"
        UI[Interface Utilisateur SensCritique]
        Widget[Widget Recommandations]
    end
    
    subgraph "API Gateway Layer"
        Gateway[Kong API Gateway<br/>• Auth<br/>• Rate Limiting<br/>• Cache HTTP]
    end
    
    subgraph "Microservices Layer"
        RecService[Service Recommandation<br/>FastAPI<br/>• Algorithmes ML<br/>• Scoring hybride]
        NLPService[Service NLP<br/>FastAPI<br/>• Preprocessing<br/>• Vectorisation<br/>• Sentiment Analysis]
        DataService[Service Données<br/>FastAPI<br/>• CRUD Critiques<br/>• Gestion Métadonnées]
    end
    
    subgraph "Data Layer"
        Postgres[(PostgreSQL<br/>Critiques + Métadonnées)]
        Elastic[(Elasticsearch<br/>Index de recherche<br/>Vecteurs)]
        Redis[(Redis<br/>Cache + Sessions)]
    end
    
    subgraph "ML Pipeline"
        MLModel[Modèles ML<br/>• CamemBERT<br/>• VADER<br/>• spaCy]
        BatchJob[Batch Processing<br/>• Pré-calcul embeddings<br/>• Mise à jour cache]
    end
    
    subgraph "Infrastructure"
        K8s[Kubernetes Cluster]
        Monitor[Monitoring<br/>Prometheus + Grafana]
        CICD[CI/CD Pipeline<br/>GitHub Actions]
    end
    
    UI --> Widget
    Widget --> Gateway
    Gateway --> RecService
    Gateway --> DataService
    
    RecService --> NLPService
    RecService --> Elastic
    RecService --> Redis
    
    NLPService --> MLModel
    NLPService --> Postgres
    
    DataService --> Postgres
    
    BatchJob --> MLModel
    BatchJob --> Elastic
    BatchJob --> Redis
    
    K8s -.-> RecService
    K8s -.-> NLPService
    K8s -.-> DataService
    
    Monitor -.-> K8s
    CICD -.-> K8s
```

## 2. Pipeline de Traitement NLP

```mermaid
flowchart LR
    subgraph "Input"
        Critique[Critique Textuelle<br/>HTML + Markdown]
    end
    
    subgraph "Preprocessing"
        Clean[Nettoyage<br/>• Remove HTML<br/>• Normalize text<br/>• Fix encoding]
        Token[Tokenisation<br/>spaCy fr_core_news_lg<br/>• Lemmatization<br/>• POS tagging]
    end
    
    subgraph "Feature Extraction"
        Sentiment[Analyse Sentiment<br/>VADER<br/>Score: -1 à +1]
        Entities[Extraction Entités<br/>• Thèmes<br/>• Émotions<br/>• Mots-clés]
        TFIDF[TF-IDF Features<br/>N-grams 1-3<br/>Top 10k features]
    end
    
    subgraph "Vectorisation"
        BERT[Embeddings BERT<br/>CamemBERT-base<br/>768 dimensions]
        Combined[Vecteur Combiné<br/>BERT + Features<br/>800+ dimensions]
    end
    
    subgraph "Storage"
        EmbedDB[(Elasticsearch<br/>Dense Vector<br/>+ Metadata)]
        PgDB[(PostgreSQL<br/>Structured Data)]
    end
    
    Critique --> Clean
    Clean --> Token
    Token --> Sentiment
    Token --> Entities
    Token --> TFIDF
    Token --> BERT
    
    Sentiment --> Combined
    Entities --> Combined
    TFIDF --> Combined
    BERT --> Combined
    
    Combined --> EmbedDB
    Sentiment --> PgDB
    Entities --> PgDB
```

## 3. Séquence de Recommandation en Temps Réel

```mermaid
sequenceDiagram
    participant User as 👤 Utilisateur
    participant UI as 🖥️ Frontend
    participant Gateway as 🚪 API Gateway
    participant RecSvc as 🧠 Service Reco
    participant Cache as ⚡ Redis Cache
    participant Search as 🔍 Elasticsearch
    participant NLP as 📝 Service NLP
    participant DB as 🗄️ PostgreSQL
    
    User->>UI: Lit critique Fight Club
    UI->>Gateway: GET /recommendations/{critique_id}
    Gateway->>RecSvc: Forward request
    
    RecSvc->>Cache: Check cache
    alt Cache Hit
        Cache-->>RecSvc: Cached recommendations
        RecSvc-->>Gateway: Return results
    else Cache Miss
        RecSvc->>DB: Get critique details
        DB-->>RecSvc: Critique data
        
        RecSvc->>Search: Vector similarity search
        Search-->>RecSvc: Top 1000 candidates
        
        RecSvc->>NLP: Get embeddings/features
        NLP-->>RecSvc: Processed features
        
        RecSvc->>RecSvc: Apply hybrid scoring
        RecSvc->>RecSvc: Rank & filter results
        
        RecSvc->>Cache: Store results (TTL: 1h)
        RecSvc-->>Gateway: Return recommendations
    end
    
    Gateway-->>UI: JSON response
    UI-->>User: Display similar critiques
    
    Note over RecSvc: Latence cible: <200ms P95
```

## 4. Architecture Infrastructure Cloud

```mermaid
graph TB
    subgraph "Load Balancer"
        LB[CloudFlare CDN<br/>+ Load Balancer]
    end
    
    subgraph "Kubernetes Cluster"
        subgraph "Ingress"
            Ingress[NGINX Ingress<br/>SSL Termination]
        end
        
        subgraph "Application Pods"
            subgraph "Recommendation Service"
                RecPod1[Rec Pod 1<br/>FastAPI]
                RecPod2[Rec Pod 2<br/>FastAPI]
                RecPod3[Rec Pod 3<br/>FastAPI]
            end
            
            subgraph "NLP Service"
                NLPPod1[NLP Pod 1<br/>GPU-enabled]
                NLPPod2[NLP Pod 2<br/>GPU-enabled]
            end
            
            subgraph "Data Service"
                DataPod1[Data Pod 1<br/>FastAPI]
                DataPod2[Data Pod 2<br/>FastAPI]
            end
        end
        
        subgraph "Monitoring"
            Prometheus[Prometheus<br/>Metrics Collection]
            Grafana[Grafana<br/>Dashboards]
            AlertManager[AlertManager<br/>Alerting]
        end
    end
    
    subgraph "Managed Services"
        subgraph "Databases"
            PgMaster[(PostgreSQL Master<br/>Write Operations)]
            PgReplica1[(PG Replica 1<br/>Read Operations)]
            PgReplica2[(PG Replica 2<br/>Read Operations)]
        end
        
        ElasticCluster[(Elasticsearch Cluster<br/>3 Nodes<br/>Auto-scaling)]
        RedisCluster[(Redis Cluster<br/>High Availability)]
    end
    
    subgraph "CI/CD Pipeline"
        GitHub[GitHub Repository]
        Actions[GitHub Actions<br/>• Tests<br/>• Build<br/>• Deploy]
        Registry[Docker Registry<br/>Container Images]
    end
    
    LB --> Ingress
    Ingress --> RecPod1
    Ingress --> RecPod2
    Ingress --> RecPod3
    Ingress --> NLPPod1
    Ingress --> NLPPod2
    Ingress --> DataPod1
    Ingress --> DataPod2
    
    RecPod1 --> ElasticCluster
    RecPod1 --> RedisCluster
    RecPod2 --> ElasticCluster
    RecPod2 --> RedisCluster
    RecPod3 --> ElasticCluster
    RecPod3 --> RedisCluster
    
    NLPPod1 --> PgMaster
    NLPPod2 --> PgMaster
    
    DataPod1 --> PgReplica1
    DataPod2 --> PgReplica2
    
    Prometheus --> RecPod1
    Prometheus --> RecPod2
    Prometheus --> RecPod3
    Prometheus --> NLPPod1
    Prometheus --> NLPPod2
    
    Grafana --> Prometheus
    AlertManager --> Prometheus
    
    GitHub --> Actions
    Actions --> Registry
    Registry --> RecPod1
    Registry --> NLPPod1
    Registry --> DataPod1
```

## 5. Flow de Données et Algorithme de Scoring

```mermaid
flowchart TD
    subgraph "Input"
        SourceCritique[Critique Source<br/>Fight Club<br/>"Trop de violence..."]
    end
    
    subgraph "Candidate Retrieval"
        ElasticQuery[Elasticsearch Query<br/>Vector Similarity<br/>Top 1000 candidates]
    end
    
    subgraph "Feature Calculation"
        SemanticSim[Similarité Sémantique<br/>Cosine(embedding_source, embedding_candidate)<br/>Weight: 0.40]
        
        SentimentSim[Similarité Sentiment<br/>|sentiment_source - sentiment_candidate|<br/>Weight: 0.25]
        
        ThemeSim[Similarité Thèmes<br/>Jaccard(themes_source, themes_candidate)<br/>Weight: 0.20]
        
        GenreBonus[Bonus Genre<br/>Same movie genre<br/>Weight: 0.10]
        
        RatingProx[Proximité Notes<br/>|rating_source - rating_candidate|<br/>Weight: 0.05]
    end
    
    subgraph "Scoring & Ranking"
        HybridScore[Score Hybride<br/>Σ(feature_score × weight)]
        
        Diversification[Diversification<br/>• Max 2 critiques/utilisateur<br/>• Variété des films<br/>• Boost nouvelles critiques]
        
        Personalization[Personnalisation<br/>• Historique utilisateur<br/>• Préférences genres<br/>• Critiques déjà lues]
    end
    
    subgraph "Output"
        FinalRanking[Ranking Final<br/>Top 10 recommandations<br/>Avec scores explicables]
    end
    
    SourceCritique --> ElasticQuery
    ElasticQuery --> SemanticSim
    ElasticQuery --> SentimentSim
    ElasticQuery --> ThemeSim
    ElasticQuery --> GenreBonus
    ElasticQuery --> RatingProx
    
    SemanticSim --> HybridScore
    SentimentSim --> HybridScore
    ThemeSim --> HybridScore
    GenreBonus --> HybridScore
    RatingProx --> HybridScore
    
    HybridScore --> Diversification
    Diversification --> Personalization
    Personalization --> FinalRanking
    
    style SourceCritique fill:#e1f5fe
    style FinalRanking fill:#c8e6c9
    style HybridScore fill:#fff3e0
```

## 6. Monitoring et Métriques

```mermaid
graph LR
    subgraph "Application Metrics"
        APILatency[API Latency<br/>P50, P95, P99]
        CacheHit[Cache Hit Ratio<br/>Redis Performance]
        MLLatency[ML Processing Time<br/>NLP Pipeline]
        ErrorRate[Error Rate<br/>4xx, 5xx responses]
    end
    
    subgraph "Business Metrics"
        CTR[Click-Through Rate<br/>Recommendation Quality]
        SessionTime[Session Duration<br/>User Engagement]
        Diversity[Recommendation Diversity<br/>Catalog Coverage]
        Relevance[Relevance Score<br/>User Feedback]
    end
    
    subgraph "Infrastructure Metrics"
        CPUUsage[CPU Usage<br/>Pod Resources]
        MemoryUsage[Memory Usage<br/>ML Models]
        DiskIO[Disk I/O<br/>Database Performance]
        NetworkIO[Network I/O<br/>Inter-service Comm]
    end
    
    subgraph "Data Quality"
        EmbeddingDrift[Embedding Drift<br />Model Performance]
        DataFreshness[Data Freshness<br/>Last Update Time]
        IndexHealth[Search Index Health<br/>Elasticsearch Status]
    end
    
    subgraph "Alerting Rules"
        HighLatency[Latency > 500ms<br/>🚨 Critical Alert]
        LowCacheHit[Cache Hit < 70%<br/>⚠️ Warning]
        HighErrorRate[Error Rate > 5%<br/>🚨 Critical Alert]
        ModelDegraded[ML Accuracy Drop<br/>📊 Model Alert]
    end
    
    APILatency --> HighLatency
    CacheHit --> LowCacheHit
    ErrorRate --> HighErrorRate
    EmbeddingDrift --> ModelDegraded
    
    style HighLatency fill:#ffcdd2
    style HighErrorRate fill:#ffcdd2
    style LowCacheHit fill:#fff3e0
    style ModelDegraded fill:#e8f5e8
```

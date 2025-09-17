# Diagramme Détaillé - Algorithme de Recommandation

## Algorithme Hybride de Scoring - Vue Détaillée

```mermaid
flowchart TB
    subgraph "Phase 1: Preprocessing"
        A1[Critique Input<br/>"Fight Club: trop de violence<br/>les bagarres m'ont dérangé..."]
        A2[Text Cleaning<br/>• Remove HTML/Markdown<br/>• Normalize Unicode<br/>• Handle encoding]
        A3[Tokenization<br/>spaCy: lemmatization<br/>POS tagging, NER]
        A1 --> A2 --> A3
    end
    
    subgraph "Phase 2: Feature Extraction"
        B1[Embedding Generation<br/>CamemBERT-base<br/>768-dim vector]
        B2[Sentiment Analysis<br/>VADER French<br/>Score: -1.0 to +1.0]
        B3[Theme Extraction<br/>• Violence: 0.8<br/>• Action: 0.6<br/>• Déception: 0.7]
        B4[TF-IDF Features<br/>Top keywords<br/>N-grams 1-3]
        
        A3 --> B1
        A3 --> B2
        A3 --> B3
        A3 --> B4
    end
    
    subgraph "Phase 3: Candidate Retrieval"
        C1[Elasticsearch Query<br/>Vector similarity search<br/>minimum_should_match: 0.7]
        C2[Filter & Rank<br/>Top 1000 candidates<br/>Relevance threshold: 0.5]
        
        B1 --> C1
        C1 --> C2
    end
    
    subgraph "Phase 4: Hybrid Scoring"
        D1[Semantic Similarity<br/>cosine(emb_source, emb_candidate)<br/>Range: [0,1] × Weight: 0.40]
        D2[Sentiment Similarity<br/>1 - |sent_source - sent_candidate|<br/>Range: [0,1] × Weight: 0.25]
        D3[Theme Overlap<br/>jaccard(themes_src, themes_cand)<br/>Range: [0,1] × Weight: 0.20]
        D4[Genre Bonus<br/>same_genre ? 0.1 : 0<br/>Range: [0,0.1] × Weight: 0.10]
        D5[Rating Proximity<br/>1 - |rating_src - rating_cand|/10<br/>Range: [0,1] × Weight: 0.05]
        
        C2 --> D1
        C2 --> D2
        C2 --> D3
        C2 --> D4
        C2 --> D5
    end
    
    subgraph "Phase 5: Score Aggregation"
        E1[Weighted Sum<br/>final_score = Σ(component × weight)]
        E2[Normalization<br/>MinMax scaling [0,1]]
        E3[Confidence Score<br/>Based on feature agreement]
        
        D1 --> E1
        D2 --> E1
        D3 --> E1
        D4 --> E1
        D5 --> E1
        E1 --> E2 --> E3
    end
    
    subgraph "Phase 6: Post-Processing"
        F1[Diversity Filter<br/>• Max 2 per user<br/>• Genre variety<br/>• Temporal spread]
        F2[Personalization Layer<br/>• User history boost<br/>• Preference alignment<br/>• Recency decay]
        F3[Final Ranking<br/>Top 10 recommendations<br/>With explanation scores]
        
        E3 --> F1 --> F2 --> F3
    end
    
    subgraph "Output Format"
        G1[Structured Response<br/>{<br/>  critique_id: 123,<br/>  similarity: 0.87,<br/>  components: {...},<br/>  explanation: "Similar themes"<br/>}]
        
        F3 --> G1
    end
    
    style A1 fill:#e3f2fd
    style G1 fill:#e8f5e8
    style E1 fill:#fff3e0
```

## Matrice de Similarité - Exemple Concret

```mermaid
graph TD
    subgraph "Critique Source: Fight Club"
        Source["🎬 Fight Club Review<br/>⭐ Note: 6/10<br/>😞 Sentiment: -0.3<br/>🏷️ Thèmes: [violence, déception, masculinité]<br/>📝 'Trop de bagarres, film décevant'"]
    end
    
    subgraph "Candidats Potentiels"
        Cand1["🎬 Fight Club #2<br/>⭐ 5/10 | 😞 -0.4<br/>🏷️ [violence, ennui]<br/>📊 Score: 0.89"]
        
        Cand2["🎬 Matrix<br/>⭐ 7/10 | 😐 0.1<br/>🏷️ [action, philosophie]<br/>📊 Score: 0.45"]
        
        Cand3["🎬 Fight Club #3<br/>⭐ 9/10 | 😍 0.8<br/>🏷️ [violence, chef-d'œuvre]<br/>📊 Score: 0.67"]
        
        Cand4["🎬 John Wick<br/>⭐ 6/10 | 😞 -0.2<br/>🏷️ [violence, action]<br/>📊 Score: 0.72"]
    end
    
    subgraph "Calculs de Similarité"
        Calc1["Candidate 1:<br/>• Sémantique: 0.95 × 0.40 = 0.38<br/>• Sentiment: 0.90 × 0.25 = 0.23<br/>• Thèmes: 0.67 × 0.20 = 0.13<br/>• Genre: 0.10 × 0.10 = 0.01<br/>• Rating: 0.90 × 0.05 = 0.05<br/>🎯 Total: 0.80"]
        
        Calc2["Candidate 2:<br/>• Sémantique: 0.40 × 0.40 = 0.16<br/>• Sentiment: 0.60 × 0.25 = 0.15<br/>• Thèmes: 0.25 × 0.20 = 0.05<br/>• Genre: 0.00 × 0.10 = 0.00<br/>• Rating: 0.90 × 0.05 = 0.05<br/>🎯 Total: 0.41"]
        
        Calc3["Candidate 3:<br/>• Sémantique: 0.90 × 0.40 = 0.36<br/>• Sentiment: 0.15 × 0.25 = 0.04<br/>• Thèmes: 0.67 × 0.20 = 0.13<br/>• Genre: 0.10 × 0.10 = 0.01<br/>• Rating: 0.70 × 0.05 = 0.04<br/>🎯 Total: 0.58"]
    end
    
    Source --> Cand1
    Source --> Cand2  
    Source --> Cand3
    Source --> Cand4
    
    Cand1 -.-> Calc1
    Cand2 -.-> Calc2
    Cand3 -.-> Calc3
    
    style Source fill:#ffeb3b
    style Cand1 fill:#c8e6c9
    style Calc1 fill:#c8e6c9
```

## Pipeline de Performance et Optimisation

```mermaid
graph LR
    subgraph "Cold Path (Batch)"
        B1[Scheduled Job<br/>Every 6h]
        B2[Process New Critiques<br/>Generate Embeddings]
        B3[Update Search Index<br/>Elasticsearch bulk]
        B4[Precompute Popular<br/>Cache warm-up]
        
        B1 --> B2 --> B3 --> B4
    end
    
    subgraph "Hot Path (Real-time)"
        H1[User Request<br/>GET /recommendations]
        H2[Cache Check<br/>Redis lookup]
        H3[Compute On-Demand<br/>If cache miss]
        H4[Return Results<br/>< 200ms target]
        
        H1 --> H2
        H2 -->|Miss| H3
        H2 -->|Hit| H4
        H3 --> H4
    end
    
    subgraph "Fallback Strategy"
        F1[Elasticsearch Timeout<br/>> 100ms]
        F2[Use TF-IDF Backup<br/>Precomputed similarities]
        F3[Return Cached Popular<br/>General recommendations]
        
        F1 --> F2 --> F3
    end
    
    subgraph "Performance Monitoring"
        M1[Latency Tracking<br/>P50, P95, P99]
        M2[Cache Hit Ratio<br/>Target: > 80%]
        M3[ML Model Performance<br/>Accuracy tracking]
        M4[User Engagement<br/>CTR, Time on page]
    end
    
    H4 --> M1
    H2 --> M2
    B2 --> M3
    H4 --> M4
    
    style B1 fill:#e1f5fe
    style H1 fill:#fff3e0
    style F1 fill:#ffcdd2
    style M1 fill:#f3e5f5
```

## Architecture de Cache Multi-Niveaux

```mermaid
graph TB
    subgraph "Cache L1 - Application Level"
        AppCache[In-Memory Cache<br/>LRU: 1000 entries<br/>TTL: 5 minutes<br/>Hot recommendations]
    end
    
    subgraph "Cache L2 - Redis Cluster"
        RedisHot[Redis Hot Cache<br/>Popular critiques<br/>TTL: 1 hour<br/>High hit rate]
        RedisCold[Redis Cold Cache<br/>All recommendations<br/>TTL: 24 hours<br/>Fallback layer]
    end
    
    subgraph "Cache L3 - Elasticsearch"
        ESCache[ES Query Cache<br/>Vector search results<br/>TTL: 6 hours<br/>Raw candidates]
    end
    
    subgraph "Cache L4 - Database"
        PgCache[PostgreSQL Cache<br/>Shared buffers<br/>Query plan cache<br/>OS page cache]
    end
    
    User[👤 User Request] --> AppCache
    AppCache -->|Miss| RedisHot
    RedisHot -->|Miss| RedisCold
    RedisCold -->|Miss| ESCache
    ESCache -->|Miss| PgCache
    
    AppCache -->|Hit: ~40%| User
    RedisHot -->|Hit: ~35%| User
    RedisCold -->|Hit: ~20%| User
    ESCache -->|Hit: ~4%| User
    PgCache -->|Hit: ~1%| User
    
    style AppCache fill:#c8e6c9
    style RedisHot fill:#fff3e0
    style RedisCold fill:#fff3e0
    style ESCache fill:#e8eaf6
    style PgCache fill:#fce4ec
```

# Guide d'Installation et de Démarrage

## 🚀 Installation Rapide

### Prérequis
- Python 3.9 ou supérieur
- Git
- 4GB RAM minimum

### 1. Cloner le repository
```bash
git clone https://github.com/votre-username/senscritique-recommender.git
cd senscritique-recommender
```

### 2. Installation automatique
```bash
# Installation complète avec démonstration
python start.py all

# Ou étape par étape
python start.py install  # Installer les dépendances
python start.py demo     # Lancer la démonstration
python start.py api      # Démarrer l'API
```

### 3. Installation manuelle
```bash
# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Installer les dépendances
pip install -r requirements.txt

# Modèles NLP français
python -m spacy download fr_core_news_md

# Test rapide
python simple_demo.py
```

## 📊 Données Requises

Placez vos fichiers CSV dans le répertoire parent :
- `fight_club_critiques.csv`
- `interstellar_critique.csv`

**Format attendu :**
```csv
id,url,rating,created_at,updated_at,user_id,content
20761,https://...,6,2010-03-12 00:00:00,2010-03-12 00:00:00,35796,"Critique text..."
```

## 🧪 Tests et Démonstrations

### Test Rapide (Sans dépendances lourdes)
```bash
python simple_demo.py
```

### Démonstration Complète (Avec NLP avancé)
```bash
python demo.py
```

### Test de l'API
```bash
# Terminal 1: Démarrer l'API
python start.py api

# Terminal 2: Tester l'API
python test_api.py
```

## 🐳 Déploiement Docker

### Avec Docker Compose (Recommandé)
```bash
# Construire et démarrer
docker-compose up --build

# API disponible sur http://localhost:8000
# Redis sur port 6379
# Grafana sur http://localhost:3000 (admin/admin)
```

### Docker simple
```bash
# Construire l'image
docker build -t senscritique-recommender .

# Lancer le conteneur
docker run -p 8000:8000 -v $(pwd)/data:/app/data senscritique-recommender
```

## 🔧 Configuration

### Variables d'environnement
Copier `.env.example` vers `.env` et ajuster :

```env
# Cache Redis
REDIS_HOST=localhost
REDIS_PORT=6379
CACHE_ENABLED=true

# API
API_PORT=8000
DEBUG=false

# Poids de l'algorithme
WEIGHT_SEMANTIC=0.40
WEIGHT_SENTIMENT=0.25
WEIGHT_THEMES=0.20
WEIGHT_GENRE=0.10
WEIGHT_RATING=0.05
```

## 📈 Utilisation de l'API

### Endpoints principaux
```bash
# Santé du système
curl http://localhost:8000/health

# Initialiser avec des données
curl -X POST "http://localhost:8000/initialize?data_path=../&cache_enabled=true"

# Obtenir des recommandations
curl "http://localhost:8000/recommendations/20761?limit=5&same_movie_only=true"

# Statistiques du système
curl http://localhost:8000/statistics
```

### Documentation interactive
- API Docs : http://localhost:8000/docs
- Redoc : http://localhost:8000/redoc

## 🧩 Utilisation Programmatique

```python
from recommender.engine import RecommendationEngine

# Initialiser
engine = RecommendationEngine(cache_enabled=True)
engine.load_data("data/fight_club_critiques.csv")
engine.preprocess_critiques()

# Obtenir des recommandations
recommendations = engine.get_recommendations(
    critique_id=20761,
    num_recommendations=5,
    same_movie_only=True
)

# Afficher les résultats
for rec in recommendations:
    print(f"Score: {rec.similarity_score:.3f}")
    print(f"Contenu: {rec.content}")
    print()
```

## 🔍 Résolution de Problèmes

### Problèmes courants

**"No module named 'spacy'"**
```bash
pip install spacy
python -m spacy download fr_core_news_md
```

**"Redis connection failed"**
```bash
# Installer Redis localement ou utiliser Docker
docker run -d -p 6379:6379 redis:alpine
```

**"Critique not found"**
- Vérifiez que les données sont bien chargées
- Utilisez des IDs existants dans vos données

### Logs et Debug
```bash
# Activer les logs détaillés
export LOG_LEVEL=DEBUG
python start.py api

# Logs stockés dans app.log
tail -f app.log
```

## 🚀 Performance

### Optimisations recommandées
- Activer Redis pour le cache
- Utiliser plusieurs workers en production
- Pré-calculer les embeddings pour de gros datasets

### Benchmarks typiques
- **Initialisation** : ~30s pour 1000 critiques
- **Recommandations** : <200ms P95
- **Throughput** : 100+ req/s avec cache

## 📞 Support

- 🐛 **Issues** : [GitHub Issues](https://github.com/DaoudiAmir/senscritique-recommender/issues)
- 📧 **Email** : daoudiamirsalaheddine@gmail.com
- 📖 **Documentation** : [Wiki du projet](https://github.com/DaoudiAmir/senscritique-recommender/wiki)

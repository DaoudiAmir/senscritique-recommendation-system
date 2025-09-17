# 🤝 Guide de Contribution

Merci de votre intérêt pour contribuer au système de recommandation SensCritique ! 

## 🚀 Comment Contribuer

### 1. Fork et Setup
```bash
# Fork le projet sur GitHub, puis :
git clone https://github.com/DaoudiAmir/senscritique-recommendation-system.git
cd senscritique-recommendation-system

# Installer en mode développement
python start.py install
pip install -r requirements-dev.txt
```

### 2. Créer une Branche
```bash
git checkout -b feature/ma-nouvelle-fonctionnalite
# ou
git checkout -b fix/correction-bug
```

### 3. Développement
- Suivez les conventions de code Python (PEP 8)
- Ajoutez des tests pour les nouvelles fonctionnalités
- Documentez votre code avec des docstrings
- Testez localement avec `python simple_demo.py`

### 4. Tests
```bash
# Tests rapides
python simple_demo.py

# Tests API (si applicable)
python test_api.py

# Formatage du code
black .
flake8 .
```

### 5. Commit et Push
```bash
git add .
git commit -m "✨ Add feature: description claire"
git push origin feature/ma-nouvelle-fonctionnalite
```

### 6. Pull Request
- Créez une Pull Request sur GitHub
- Décrivez clairement les changements
- Référencez les issues liées si applicable

## 🎯 Types de Contributions Recherchées

### 🧠 Améliorations NLP
- Nouveaux modèles d'embeddings
- Amélioration de l'analyse de sentiment
- Détection de thèmes plus précise
- Support d'autres langues

### ⚡ Performance
- Optimisations d'algorithmes
- Amélioration du cache
- Parallélisation des traitements
- Réduction de l'usage mémoire

### 🔧 Infrastructure
- Déploiement cloud (AWS, GCP, Azure)
- CI/CD avec GitHub Actions
- Monitoring et métriques
- Tests automatisés

### 📊 Données et Évaluation
- Nouveaux datasets de critiques
- Métriques d'évaluation
- Benchmarks de performance
- Validation croisée

### 🎨 Interface et API
- Nouvelles fonctionnalités API
- Interface web (optionnel)
- Documentation interactive
- Exemples d'utilisation

## 📝 Standards de Code

### Style Python
```python
# ✅ Bon style
def compute_similarity_score(source_critique: pd.Series, 
                           candidate_critique: pd.Series) -> float:
    """
    Calcule le score de similarité entre deux critiques.
    
    Args:
        source_critique: Critique source
        candidate_critique: Critique candidate
        
    Returns:
        Score de similarité [0, 1]
    """
    # Implementation...
    return score

# ❌ Mauvais style
def compute_sim(s,c):
    return cosine_similarity(s,c)[0,0]
```

### Documentation
- Docstrings pour toutes les fonctions publiques
- Comments pour la logique complexe
- README à jour avec les nouvelles fonctionnalités
- Exemples d'utilisation

### Tests
```python
def test_recommendation_engine():
    """Test basique du moteur de recommandation."""
    engine = RecommendationEngine()
    # Setup et assertions...
    assert len(recommendations) > 0
    assert all(rec.similarity_score <= 1.0 for rec in recommendations)
```

## 🐛 Signaler des Bugs

### Template d'Issue
```markdown
**Description du Bug**
Description claire et concise du problème.

**Reproduction**
1. Étapes pour reproduire
2. Comportement attendu vs observé
3. Captures d'écran si applicable

**Environnement**
- OS: [Windows/macOS/Linux]
- Python: [3.9/3.10/3.11]
- Version du projet: [commit hash]

**Logs**
```
Coller les logs d'erreur ici
```

## 💡 Proposer des Fonctionnalités

### Template de Feature Request
```markdown
**Problème à Résoudre**
Quel problème cette fonctionnalité résoudrait-elle ?

**Solution Proposée**
Description de la solution souhaitée.

**Alternatives Considérées**
Autres solutions envisagées.

**Impact**
- Performance: [Amélioration/Neutre/Dégradation]
- Complexité: [Simple/Modérée/Complexe]
- Utilisateurs affectés: [Développeurs/API users/Tous]
```

## 🏆 Reconnaissance des Contributions

Les contributeurs sont listés dans :
- README.md (section Contributors)
- Changelog pour les releases
- Commits git avec attribution appropriée

### Types de Contributions Reconnues
- 💻 Code
- 📖 Documentation
- 🐛 Bug reports
- 💡 Ideas & Planning
- 🎨 Design
- 🧪 Tests
- 🔍 Review

## 📞 Communication

- **Issues GitHub** : Pour bugs et feature requests
- **Discussions GitHub** : Pour questions générales
- **Email** : [maintainer@example.com] pour questions privées

## ⚖️ Code de Conduite

Ce projet suit le [Contributor Covenant](https://www.contributor-covenant.org/) :
- Soyez respectueux et inclusif
- Acceptez les critiques constructives
- Concentrez-vous sur ce qui est le mieux pour la communauté

## 🎯 Roadmap

### Version 1.1 (Court terme)
- [ ] Tests automatisés complets
- [ ] CI/CD GitHub Actions
- [ ] Métriques de performance
- [ ] Documentation API enrichie

### Version 1.2 (Moyen terme)
- [ ] Support multi-langues
- [ ] Interface web basique
- [ ] Déploiement cloud
- [ ] Monitoring avancé

### Version 2.0 (Long terme)
- [ ] Deep learning models
- [ ] Recommandations cross-film
- [ ] Personnalisation utilisateur
- [ ] API GraphQL

---

**Merci de contribuer à rendre ce projet encore meilleur ! 🚀**

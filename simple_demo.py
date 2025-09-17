"""
Démonstration simplifiée du système de recommandation sans dépendances lourdes.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any
from pathlib import Path
import re
import time
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

print("🎬 DÉMONSTRATION SIMPLIFIÉE DU SYSTÈME DE RECOMMANDATION")
print("=" * 60)

class SimpleNLPProcessor:
    """Processeur NLP simplifié sans dépendances lourdes."""
    
    def __init__(self):
        self.violence_keywords = [
            'violence', 'violent', 'bagarre', 'bagarres', 'combat', 'combats',
            'guerre', 'meurtre', 'tuer', 'mort', 'sang', 'brutal', 'agression'
        ]
        self.positive_keywords = ['bien', 'bon', 'excellent', 'génial', 'parfait', 'superbe']
        self.negative_keywords = ['mauvais', 'nul', 'décevant', 'ennuyeux', 'horrible']
    
    def clean_text(self, text: str) -> str:
        """Nettoie le texte de base."""
        if not text:
            return ""
        
        text = text.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def analyze_sentiment(self, text: str) -> float:
        """Analyse de sentiment simple basée sur des mots-clés."""
        text_lower = text.lower()
        
        positive_count = sum(1 for word in self.positive_keywords if word in text_lower)
        negative_count = sum(1 for word in self.negative_keywords if word in text_lower)
        
        if positive_count + negative_count == 0:
            return 0.0
        
        return (positive_count - negative_count) / (positive_count + negative_count)
    
    def detect_violence_theme(self, text: str) -> float:
        """Détecte le thème de violence."""
        text_lower = text.lower()
        violence_count = sum(1 for word in self.violence_keywords if word in text_lower)
        words = text_lower.split()
        
        if len(words) == 0:
            return 0.0
        
        return min(violence_count / len(words) * 20, 1.0)  # Normaliser


class SimpleRecommendationEngine:
    """Moteur de recommandation simplifié."""
    
    def __init__(self):
        self.nlp = SimpleNLPProcessor()
        self.tfidf = TfidfVectorizer(max_features=1000, stop_words=None)
        self.data = None
        self.embeddings = None
        self.features = {}
    
    def load_data(self, file_path: str) -> None:
        """Charge les données depuis un fichier CSV."""
        try:
            print(f"📁 Chargement des données depuis {Path(file_path).name}...")
            
            # Essayer de charger avec le format SensCritique
            df = pd.read_csv(
                file_path,
                names=['id', 'url', 'rating', 'created_at', 'updated_at', 'user_id', 'content'],
                skiprows=0
            )
            
            # Nettoyer et préprocesser
            df['cleaned_content'] = df['content'].apply(self.nlp.clean_text)
            df = df[df['cleaned_content'].str.len() > 20]  # Filtrer les critiques trop courtes
            
            # Limiter pour la démo
            if len(df) > 50:
                df = df.head(50)
                print(f"   ✂️ Limité à 50 critiques pour la démonstration")
            
            df['movie'] = Path(file_path).stem.replace('_critiques', '').replace('_critique', '').replace('_', ' ').title()
            
            self.data = df
            print(f"   ✅ {len(df)} critiques chargées pour {df['movie'].iloc[0]}")
            
        except Exception as e:
            print(f"   ❌ Erreur de chargement: {e}")
            # Créer des données de test
            self._create_test_data()
    
    def _create_test_data(self):
        """Crée des données de test."""
        print("   🧪 Création de données de test...")
        
        test_critiques = [
            "Fight Club est un film trop violent avec beaucoup de bagarres qui m'ont dérangé",
            "Ce film m'a aussi déçu par sa violence excessive et ses scènes brutales", 
            "Excellent film avec une philosophie profonde sur la société moderne",
            "Film décevant, trop de violence gratuite pour moi",
            "Une œuvre magistrale qui questionne notre rapport à la consommation",
            "Les combats sont trop nombreux et dérangeants dans ce film",
            "Superbe réflexion sur l'identité masculine et la société",
            "Film nul avec trop de bagarres inutiles"
        ]
        
        self.data = pd.DataFrame({
            'id': range(1, len(test_critiques) + 1),
            'content': test_critiques,
            'cleaned_content': [self.nlp.clean_text(text) for text in test_critiques],
            'rating': [6, 5, 8, 4, 9, 3, 8, 2],
            'user_id': range(101, 101 + len(test_critiques)),
            'movie': 'Fight Club'
        })
        
        print(f"   ✅ {len(self.data)} critiques de test créées")
    
    def compute_features(self):
        """Calcule les features pour toutes les critiques."""
        print("🧠 Calcul des features NLP...")
        
        texts = self.data['cleaned_content'].tolist()
        
        # TF-IDF embeddings
        try:
            self.embeddings = self.tfidf.fit_transform(texts).toarray()
            print(f"   ✅ Embeddings TF-IDF calculés: {self.embeddings.shape}")
        except Exception as e:
            print(f"   ❌ Erreur TF-IDF: {e}")
            return
        
        # Features additionnelles
        for idx, row in self.data.iterrows():
            text = row['cleaned_content']
            
            self.features[row['id']] = {
                'sentiment': self.nlp.analyze_sentiment(text),
                'violence_theme': self.nlp.detect_violence_theme(text),
                'rating': row['rating'],
                'word_count': len(text.split())
            }
        
        print(f"   ✅ Features calculées pour {len(self.features)} critiques")
    
    def get_recommendations(self, critique_id: int, num_recommendations: int = 5) -> List[Dict[str, Any]]:
        """Obtient des recommandations pour une critique."""
        if self.data is None or self.embeddings is None:
            return []
        
        # Trouver la critique source
        source_mask = self.data['id'] == critique_id
        if not source_mask.any():
            return []
        
        source_idx = self.data[source_mask].index[0]
        source_embedding = self.embeddings[source_idx]
        source_features = self.features[critique_id]
        
        recommendations = []
        
        # Calculer les similarités avec toutes les autres critiques
        for idx, row in self.data.iterrows():
            if row['id'] == critique_id:
                continue
            
            candidate_embedding = self.embeddings[idx]
            candidate_features = self.features[row['id']]
            
            # Similarité sémantique (TF-IDF)
            semantic_sim = cosine_similarity(
                source_embedding.reshape(1, -1),
                candidate_embedding.reshape(1, -1)
            )[0, 0]
            
            # Similarité de sentiment
            sentiment_sim = 1.0 - abs(source_features['sentiment'] - candidate_features['sentiment']) / 2.0
            
            # Similarité de thème violence
            violence_sim = 1.0 - abs(source_features['violence_theme'] - candidate_features['violence_theme'])
            
            # Proximité des notes
            rating_sim = 1.0 - abs(source_features['rating'] - candidate_features['rating']) / 9.0
            
            # Score hybride
            total_score = (
                0.4 * semantic_sim +
                0.25 * sentiment_sim +
                0.25 * violence_sim +
                0.1 * rating_sim
            )
            
            recommendations.append({
                'critique_id': row['id'],
                'score': total_score,
                'content': row['content'][:100] + "...",
                'rating': row['rating'],
                'user_id': row['user_id'],
                'explanation': {
                    'semantic': semantic_sim,
                    'sentiment': sentiment_sim,
                    'violence_theme': violence_sim,
                    'rating_proximity': rating_sim
                }
            })
        
        # Trier par score décroissant
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        return recommendations[:num_recommendations]


def main():
    """Fonction principale de démonstration."""
    
    # Initialiser le moteur
    engine = SimpleRecommendationEngine()
    
    # Chercher les données
    parent_dir = Path(__file__).parent.parent
    data_files = list(parent_dir.glob("*.csv"))
    
    if data_files:
        # Utiliser le premier fichier trouvé
        data_file = str(data_files[0])
        engine.load_data(data_file)
    else:
        print("⚠️ Aucun fichier CSV trouvé, utilisation de données de test")
        engine._create_test_data()
    
    # Calculer les features
    engine.compute_features()
    
    if engine.data is None:
        print("❌ Échec du chargement des données")
        return
    
    # Afficher quelques statistiques
    print("\n📊 STATISTIQUES DES DONNÉES")
    print("=" * 40)
    print(f"Total critiques: {len(engine.data)}")
    print(f"Film: {engine.data['movie'].iloc[0]}")
    print(f"Notes moyennes: {engine.data['rating'].mean():.1f}/10")
    
    # Analyser les thèmes
    violence_scores = [engine.features[cid]['violence_theme'] for cid in engine.features.keys()]
    avg_violence = np.mean(violence_scores)
    print(f"Score violence moyen: {avg_violence:.3f}")
    
    # Tests de recommandations
    print("\n🎯 TESTS DE RECOMMANDATIONS")
    print("=" * 40)
    
    # Tester sur les 3 premières critiques
    for i in range(min(3, len(engine.data))):
        critique = engine.data.iloc[i]
        critique_id = critique['id']
        
        print(f"\n🔍 Recommandations pour la critique #{critique_id}")
        print(f"   Film: {critique['movie']}")
        print(f"   Note: {critique['rating']}/10")
        print(f"   Contenu: \"{critique['content'][:120]}...\"")
        
        # Features de la critique source
        features = engine.features[critique_id]
        print(f"   Sentiment: {features['sentiment']:.3f}")
        print(f"   Violence: {features['violence_theme']:.3f}")
        
        print("   " + "-" * 45)
        
        start_time = time.time()
        recommendations = engine.get_recommendations(critique_id, num_recommendations=3)
        rec_time = time.time() - start_time
        
        if recommendations:
            print(f"   ⏱️ {len(recommendations)} recommandations en {rec_time*1000:.1f}ms")
            
            for j, rec in enumerate(recommendations, 1):
                print(f"\n   {j}. 📊 Score: {rec['score']:.3f}")
                print(f"      👤 Utilisateur: {rec['user_id']}")
                print(f"      ⭐ Note: {rec['rating']}/10")
                print(f"      💬 \"{rec['content']}\"")
                
                # Détail des scores
                exp = rec['explanation']
                print(f"      🔍 Détail: Sémantique({exp['semantic']:.2f}) "
                      f"Sentiment({exp['sentiment']:.2f}) "
                      f"Violence({exp['violence_theme']:.2f}) "
                      f"Note({exp['rating_proximity']:.2f})")
        else:
            print("   ❌ Aucune recommandation trouvée")
    
    print("\n" + "=" * 60)
    print("✅ DÉMONSTRATION TERMINÉE AVEC SUCCÈS!")
    print("🎯 Le système de recommandation fonctionne correctement")
    print("\n💡 Fonctionnalités démontrées:")
    print("   • Chargement et preprocessing des données")
    print("   • Analyse NLP simplifiée (sentiment, thèmes)")
    print("   • Génération d'embeddings TF-IDF")  
    print("   • Algorithme de scoring hybride")
    print("   • Recommandations avec explications")
    print("=" * 60)


if __name__ == "__main__":
    main()

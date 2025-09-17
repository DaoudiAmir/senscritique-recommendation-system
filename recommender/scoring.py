"""
Moteur de scoring hybride pour la recommandation de critiques similaires.
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple
from sklearn.metrics.pairwise import cosine_similarity
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ScoringWeights:
    """Poids pour les différentes composantes du score."""
    semantic: float = 0.40
    sentiment: float = 0.25
    themes: float = 0.20
    genre: float = 0.10
    rating: float = 0.05


class HybridScoringEngine:
    """Moteur de scoring hybride combinant plusieurs métriques de similarité."""
    
    def __init__(self, weights: ScoringWeights = None):
        """
        Initialise le moteur de scoring.
        
        Args:
            weights (ScoringWeights): Poids des composantes (utilise les défauts si None)
        """
        self.weights = weights or ScoringWeights()
        self._validate_weights()
        logger.info(f"Moteur de scoring initialisé avec poids: {self.weights}")
    
    def _validate_weights(self) -> None:
        """Valide que les poids sont cohérents."""
        total_weight = (self.weights.semantic + self.weights.sentiment + 
                       self.weights.themes + self.weights.genre + self.weights.rating)
        
        if abs(total_weight - 1.0) > 0.01:
            logger.warning(f"La somme des poids ({total_weight:.3f}) n'est pas égale à 1.0")
    
    def compute_similarity_score(self, 
                               source_critique: pd.Series,
                               source_features: Dict[str, Any],
                               source_embedding: np.ndarray,
                               candidate_critique: pd.Series,
                               candidate_features: Dict[str, Any],
                               candidate_embedding: np.ndarray) -> Dict[str, Any]:
        """
        Calcule le score de similarité hybride entre deux critiques.
        
        Args:
            source_critique (pd.Series): Critique source
            source_features (Dict[str, Any]): Features NLP de la source
            source_embedding (np.ndarray): Embedding de la source
            candidate_critique (pd.Series): Critique candidate
            candidate_features (Dict[str, Any]): Features NLP du candidat
            candidate_embedding (np.ndarray): Embedding du candidat
            
        Returns:
            Dict[str, Any]: Scores détaillés et score total
        """
        try:
            # Calculer chaque composante de similarité
            semantic_score = self._compute_semantic_similarity(source_embedding, candidate_embedding)
            sentiment_score = self._compute_sentiment_similarity(source_features, candidate_features)
            theme_score = self._compute_theme_similarity(source_features, candidate_features)
            genre_score = self._compute_genre_bonus(source_critique, candidate_critique)
            rating_score = self._compute_rating_proximity(source_critique, candidate_critique)
            
            # Calculer le score final pondéré
            total_score = (
                semantic_score * self.weights.semantic +
                sentiment_score * self.weights.sentiment +
                theme_score * self.weights.themes +
                genre_score * self.weights.genre +
                rating_score * self.weights.rating
            )
            
            return {
                'total_score': float(total_score),
                'component_scores': {
                    'semantic': float(semantic_score),
                    'sentiment': float(sentiment_score),
                    'themes': float(theme_score),
                    'genre': float(genre_score),
                    'rating': float(rating_score)
                },
                'weighted_components': {
                    'semantic': float(semantic_score * self.weights.semantic),
                    'sentiment': float(sentiment_score * self.weights.sentiment),
                    'themes': float(theme_score * self.weights.themes),
                    'genre': float(genre_score * self.weights.genre),
                    'rating': float(rating_score * self.weights.rating)
                }
            }
            
        except Exception as e:
            logger.error(f"Erreur lors du calcul de similarité: {e}")
            return self._empty_score_result()
    
    def _compute_semantic_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Calcule la similarité sémantique basée sur les embeddings.
        
        Args:
            embedding1 (np.ndarray): Premier embedding
            embedding2 (np.ndarray): Deuxième embedding
            
        Returns:
            float: Score de similarité [0, 1]
        """
        try:
            if embedding1.size == 0 or embedding2.size == 0:
                return 0.0
            
            # Reshape pour cosine_similarity
            emb1 = embedding1.reshape(1, -1)
            emb2 = embedding2.reshape(1, -1)
            
            similarity = cosine_similarity(emb1, emb2)[0, 0]
            
            # Normaliser de [-1, 1] vers [0, 1]
            normalized_similarity = (similarity + 1) / 2
            
            return max(0.0, min(1.0, normalized_similarity))
            
        except Exception as e:
            logger.error(f"Erreur calcul similarité sémantique: {e}")
            return 0.0
    
    def _compute_sentiment_similarity(self, features1: Dict[str, Any], features2: Dict[str, Any]) -> float:
        """
        Calcule la similarité de sentiment.
        
        Args:
            features1 (Dict[str, Any]): Features de la première critique
            features2 (Dict[str, Any]): Features de la deuxième critique
            
        Returns:
            float: Score de similarité [0, 1]
        """
        try:
            sentiment1 = features1.get('sentiment', {})
            sentiment2 = features2.get('sentiment', {})
            
            compound1 = sentiment1.get('compound', 0.0)
            compound2 = sentiment2.get('compound', 0.0)
            
            # Calculer la similarité basée sur la différence des scores compound
            difference = abs(compound1 - compound2)
            similarity = 1.0 - (difference / 2.0)  # Normaliser sur [0, 1]
            
            return max(0.0, min(1.0, similarity))
            
        except Exception as e:
            logger.error(f"Erreur calcul similarité sentiment: {e}")
            return 0.0
    
    def _compute_theme_similarity(self, features1: Dict[str, Any], features2: Dict[str, Any]) -> float:
        """
        Calcule la similarité des thèmes.
        
        Args:
            features1 (Dict[str, Any]): Features de la première critique
            features2 (Dict[str, Any]): Features de la deuxième critique
            
        Returns:
            float: Score de similarité [0, 1]
        """
        try:
            themes1 = features1.get('themes', {})
            themes2 = features2.get('themes', {})
            
            if not themes1 or not themes2:
                return 0.0
            
            # Calculer la similarité cosinus des vecteurs de thèmes
            common_themes = set(themes1.keys()) & set(themes2.keys())
            
            if not common_themes:
                return 0.0
            
            # Créer des vecteurs pour les thèmes communs
            vector1 = np.array([themes1.get(theme, 0.0) for theme in common_themes])
            vector2 = np.array([themes2.get(theme, 0.0) for theme in common_themes])
            
            if np.sum(vector1) == 0 or np.sum(vector2) == 0:
                return 0.0
            
            # Similarité cosinus
            similarity = cosine_similarity(vector1.reshape(1, -1), vector2.reshape(1, -1))[0, 0]
            
            return max(0.0, min(1.0, similarity))
            
        except Exception as e:
            logger.error(f"Erreur calcul similarité thèmes: {e}")
            return 0.0
    
    def _compute_genre_bonus(self, critique1: pd.Series, critique2: pd.Series) -> float:
        """
        Calcule le bonus pour le même genre/film.
        
        Args:
            critique1 (pd.Series): Première critique
            critique2 (pd.Series): Deuxième critique
            
        Returns:
            float: Score de bonus [0, 1]
        """
        try:
            # Bonus si même film
            if critique1.get('movie') == critique2.get('movie'):
                return 1.0
            
            # Ici on pourrait ajouter d'autres critères de genre
            # Pour l'instant, seulement le même film donne un bonus
            return 0.0
            
        except Exception as e:
            logger.error(f"Erreur calcul bonus genre: {e}")
            return 0.0
    
    def _compute_rating_proximity(self, critique1: pd.Series, critique2: pd.Series) -> float:
        """
        Calcule la proximité des notes.
        
        Args:
            critique1 (pd.Series): Première critique
            critique2 (pd.Series): Deuxième critique
            
        Returns:
            float: Score de proximité [0, 1]
        """
        try:
            rating1 = critique1.get('rating', 0)
            rating2 = critique2.get('rating', 0)
            
            if rating1 == 0 or rating2 == 0:
                return 0.0
            
            # Calculer la proximité (échelle 1-10)
            difference = abs(rating1 - rating2)
            proximity = 1.0 - (difference / 9.0)  # Normaliser sur [0, 1]
            
            return max(0.0, min(1.0, proximity))
            
        except Exception as e:
            logger.error(f"Erreur calcul proximité notes: {e}")
            return 0.0
    
    def _empty_score_result(self) -> Dict[str, Any]:
        """Retourne un résultat de score vide."""
        return {
            'total_score': 0.0,
            'component_scores': {
                'semantic': 0.0,
                'sentiment': 0.0,
                'themes': 0.0,
                'genre': 0.0,
                'rating': 0.0
            },
            'weighted_components': {
                'semantic': 0.0,
                'sentiment': 0.0,
                'themes': 0.0,
                'genre': 0.0,
                'rating': 0.0
            }
        }
    
    def batch_compute_similarities(self, 
                                 source_critique: pd.Series,
                                 source_features: Dict[str, Any],
                                 source_embedding: np.ndarray,
                                 candidates_df: pd.DataFrame,
                                 candidates_features: Dict[int, Dict[str, Any]],
                                 candidates_embeddings: np.ndarray) -> Dict[int, Dict[str, Any]]:
        """
        Calcule les similarités pour un batch de candidats.
        
        Args:
            source_critique (pd.Series): Critique source
            source_features (Dict[str, Any]): Features de la source
            source_embedding (np.ndarray): Embedding de la source
            candidates_df (pd.DataFrame): DataFrame des candidats
            candidates_features (Dict[int, Dict[str, Any]]): Features des candidats
            candidates_embeddings (np.ndarray): Embeddings des candidats
            
        Returns:
            Dict[int, Dict[str, Any]]: Scores pour chaque candidat
        """
        results = {}
        
        for idx, candidate in candidates_df.iterrows():
            candidate_id = candidate['id']
            
            if candidate_id not in candidates_features:
                continue
            
            candidate_features = candidates_features[candidate_id]
            candidate_embedding_idx = candidates_df.index.get_loc(idx)
            candidate_embedding = candidates_embeddings[candidate_embedding_idx]
            
            score_result = self.compute_similarity_score(
                source_critique, source_features, source_embedding,
                candidate, candidate_features, candidate_embedding
            )
            
            results[candidate_id] = score_result
        
        return results
    
    def update_weights(self, new_weights: Dict[str, float]) -> None:
        """
        Met à jour les poids du scoring.
        
        Args:
            new_weights (Dict[str, float]): Nouveaux poids
        """
        for component, weight in new_weights.items():
            if hasattr(self.weights, component):
                setattr(self.weights, component, weight)
                logger.info(f"Poids {component} mis à jour: {weight}")
        
        self._validate_weights()
    
    def get_explanation(self, score_result: Dict[str, Any]) -> str:
        """
        Génère une explication textuelle du score.
        
        Args:
            score_result (Dict[str, Any]): Résultat du scoring
            
        Returns:
            str: Explication du score
        """
        components = score_result['component_scores']
        
        # Trouver la composante dominante
        max_component = max(components.items(), key=lambda x: x[1])
        
        explanations = {
            'semantic': "contenu similaire",
            'sentiment': "sentiment proche", 
            'themes': "thèmes communs",
            'genre': "même film",
            'rating': "notes similaires"
        }
        
        main_reason = explanations.get(max_component[0], "similarité générale")
        score = score_result['total_score']
        
        if score > 0.8:
            return f"Très similaire - {main_reason}"
        elif score > 0.6:
            return f"Assez similaire - {main_reason}"
        elif score > 0.4:
            return f"Moyennement similaire - {main_reason}"
        else:
            return f"Peu similaire - {main_reason}"


if __name__ == "__main__":
    # Test du moteur de scoring
    logging.basicConfig(level=logging.INFO)
    
    # Créer des données de test
    import pandas as pd
    
    source_critique = pd.Series({
        'id': 1,
        'movie': 'Fight Club',
        'rating': 6,
        'content': 'Film violent avec trop de bagarres'
    })
    
    candidate_critique = pd.Series({
        'id': 2,
        'movie': 'Fight Club', 
        'rating': 5,
        'content': 'Beaucoup de violence, pas aimé'
    })
    
    source_features = {
        'sentiment': {'compound': -0.3},
        'themes': {'violence': 0.8, 'action': 0.4}
    }
    
    candidate_features = {
        'sentiment': {'compound': -0.4},
        'themes': {'violence': 0.9, 'action': 0.3}
    }
    
    # Embeddings factices
    source_embedding = np.random.randn(100)
    candidate_embedding = np.random.randn(100)
    
    # Test du scoring
    engine = HybridScoringEngine()
    result = engine.compute_similarity_score(
        source_critique, source_features, source_embedding,
        candidate_critique, candidate_features, candidate_embedding
    )
    
    print("=== Résultat du scoring ===")
    print(f"Score total: {result['total_score']:.3f}")
    print(f"Composantes: {result['component_scores']}")
    print(f"Explication: {engine.get_explanation(result)}")

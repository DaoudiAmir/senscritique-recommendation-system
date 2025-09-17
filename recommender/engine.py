"""
Moteur principal de recommandation de critiques similaires.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import logging
from dataclasses import dataclass
from pathlib import Path
import json
import time

from data.loader import CritiqueDataLoader
from nlp.processor import CritiqueNLPProcessor
from nlp.embeddings import EmbeddingGenerator
from .scoring import HybridScoringEngine
from .cache import RecommendationCache

logger = logging.getLogger(__name__)


@dataclass
class RecommendationResult:
    """Résultat d'une recommandation."""
    critique_id: int
    similarity_score: float
    content: str
    rating: int
    user_id: int
    movie: str
    explanation: Dict[str, float]
    created_at: str


class RecommendationEngine:
    """Moteur principal de recommandation de critiques similaires."""
    
    def __init__(self, cache_enabled: bool = True, cache_ttl: int = 3600):
        """
        Initialise le moteur de recommandation.
        
        Args:
            cache_enabled (bool): Activer le cache
            cache_ttl (int): Durée de vie du cache en secondes
        """
        self.data_loader = CritiqueDataLoader()
        self.nlp_processor = CritiqueNLPProcessor()
        self.embedding_generator = EmbeddingGenerator()
        self.scoring_engine = HybridScoringEngine()
        
        # Cache
        self.cache_enabled = cache_enabled
        self.cache = RecommendationCache(ttl=cache_ttl) if cache_enabled else None
        
        # Données en mémoire
        self.critiques_df: Optional[pd.DataFrame] = None
        self.embeddings: Optional[np.ndarray] = None
        self.nlp_features: Optional[Dict[int, Dict[str, Any]]] = None
        
        # Configuration
        self.config = {
            'min_similarity_threshold': 0.1,
            'max_recommendations': 50,
            'diversification_enabled': True,
            'max_per_user': 2,
            'boost_recent': True
        }
        
        logger.info("Moteur de recommandation initialisé")
    
    def load_data(self, data_path: str) -> None:
        """
        Charge les données de critiques.
        
        Args:
            data_path (str): Chemin vers le fichier ou dossier de données
        """
        logger.info(f"Chargement des données depuis {data_path}")
        
        path = Path(data_path)
        if path.is_file():
            self.critiques_df = self.data_loader.load_csv(str(path))
        elif path.is_dir():
            csv_files = list(path.glob("*.csv"))
            if not csv_files:
                raise FileNotFoundError(f"Aucun fichier CSV trouvé dans {data_path}")
            self.critiques_df = self.data_loader.load_multiple_files([str(f) for f in csv_files])
        else:
            raise FileNotFoundError(f"Chemin non trouvé: {data_path}")
        
        # Préprocesser les données
        self.critiques_df = self.data_loader.preprocess_data()
        logger.info(f"Données chargées: {len(self.critiques_df)} critiques")
    
    def preprocess_critiques(self, force_recompute: bool = False) -> None:
        """
        Prétraite toutes les critiques (NLP + Embeddings).
        
        Args:
            force_recompute (bool): Forcer le recalcul même si déjà fait
        """
        if self.critiques_df is None:
            raise ValueError("Aucune donnée chargée. Utilisez load_data() d'abord.")
        
        cache_key = "nlp_features"
        if not force_recompute and self.cache and self.cache.get(cache_key):
            logger.info("Chargement des features NLP depuis le cache")
            self.nlp_features = self.cache.get(cache_key)
        else:
            logger.info("Traitement NLP des critiques...")
            self._compute_nlp_features()
        
        cache_key = "embeddings"
        if not force_recompute and self.cache and self.cache.get(cache_key):
            logger.info("Chargement des embeddings depuis le cache")
            self.embeddings = self.cache.get(cache_key)
        else:
            logger.info("Génération des embeddings...")
            self._compute_embeddings()
        
        logger.info("Préprocessing terminé")
    
    def _compute_nlp_features(self) -> None:
        """Calcule les features NLP pour toutes les critiques."""
        texts = self.critiques_df['cleaned_content'].tolist()
        critique_ids = self.critiques_df['id'].tolist()
        
        # Traitement par batch pour optimiser la mémoire
        batch_size = 100
        self.nlp_features = {}
        
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            batch_ids = critique_ids[i:i + batch_size]
            
            logger.info(f"Traitement NLP batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}")
            
            batch_results = self.nlp_processor.batch_process(batch_texts)
            
            for critique_id, result in zip(batch_ids, batch_results):
                self.nlp_features[critique_id] = result
        
        # Mise en cache
        if self.cache:
            self.cache.set("nlp_features", self.nlp_features)
    
    def _compute_embeddings(self) -> None:
        """Calcule les embeddings pour toutes les critiques."""
        texts = self.critiques_df['cleaned_content'].tolist()
        
        self.embeddings = self.embedding_generator.generate_hybrid_embeddings(texts)
        
        # Mise en cache
        if self.cache:
            self.cache.set("embeddings", self.embeddings)
    
    def get_recommendations(self, critique_id: int, 
                          num_recommendations: int = 10,
                          same_movie_only: bool = True) -> List[RecommendationResult]:
        """
        Obtient des recommandations pour une critique donnée.
        
        Args:
            critique_id (int): ID de la critique source
            num_recommendations (int): Nombre de recommandations à retourner
            same_movie_only (bool): Recommander seulement du même film
            
        Returns:
            List[RecommendationResult]: Liste des recommandations
        """
        if self.critiques_df is None or self.embeddings is None or self.nlp_features is None:
            raise ValueError("Données non chargées ou préprocessées")
        
        # Vérification du cache
        cache_key = f"recommendations_{critique_id}_{num_recommendations}_{same_movie_only}"
        if self.cache:
            cached_result = self.cache.get(cache_key)
            if cached_result:
                logger.info(f"Recommandations trouvées en cache pour {critique_id}")
                return cached_result
        
        start_time = time.time()
        
        try:
            # Trouver la critique source
            source_idx = self._get_critique_index(critique_id)
            if source_idx is None:
                logger.warning(f"Critique {critique_id} non trouvée")
                return []
            
            source_critique = self.critiques_df.iloc[source_idx]
            source_features = self.nlp_features[critique_id]
            source_embedding = self.embeddings[source_idx]
            
            # Filtrer les candidats (même film si requis)
            candidates_df = self._get_candidates(source_critique, same_movie_only)
            if len(candidates_df) == 0:
                logger.warning(f"Aucun candidat trouvé pour {critique_id}")
                return []
            
            # Calculer les scores de similarité
            recommendations = self._compute_recommendations(
                source_critique, source_features, source_embedding,
                candidates_df, num_recommendations
            )
            
            # Mise en cache
            if self.cache:
                self.cache.set(cache_key, recommendations)
            
            elapsed = time.time() - start_time
            logger.info(f"Recommandations calculées en {elapsed:.3f}s pour {critique_id}")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Erreur lors du calcul des recommandations: {e}")
            return []
    
    def _get_critique_index(self, critique_id: int) -> Optional[int]:
        """Trouve l'index d'une critique dans le DataFrame."""
        mask = self.critiques_df['id'] == critique_id
        indices = self.critiques_df.index[mask].tolist()
        return indices[0] if indices else None
    
    def _get_candidates(self, source_critique: pd.Series, same_movie_only: bool) -> pd.DataFrame:
        """Filtre les critiques candidates pour la recommandation."""
        candidates_df = self.critiques_df.copy()
        
        # Exclure la critique source
        candidates_df = candidates_df[candidates_df['id'] != source_critique['id']]
        
        # Filtrer par film si requis
        if same_movie_only:
            candidates_df = candidates_df[candidates_df['movie'] == source_critique['movie']]
        
        return candidates_df
    
    def _compute_recommendations(self, source_critique: pd.Series,
                               source_features: Dict[str, Any],
                               source_embedding: np.ndarray,
                               candidates_df: pd.DataFrame,
                               num_recommendations: int) -> List[RecommendationResult]:
        """Calcule les recommandations avec scoring hybride."""
        
        recommendations = []
        
        for _, candidate in candidates_df.iterrows():
            candidate_id = candidate['id']
            candidate_idx = self._get_critique_index(candidate_id)
            
            if candidate_idx is None or candidate_id not in self.nlp_features:
                continue
            
            candidate_features = self.nlp_features[candidate_id]
            candidate_embedding = self.embeddings[candidate_idx]
            
            # Calculer le score de similarité
            score_result = self.scoring_engine.compute_similarity_score(
                source_critique, source_features, source_embedding,
                candidate, candidate_features, candidate_embedding
            )
            
            # Filtrer les scores trop faibles
            if score_result['total_score'] < self.config['min_similarity_threshold']:
                continue
            
            recommendation = RecommendationResult(
                critique_id=candidate_id,
                similarity_score=score_result['total_score'],
                content=candidate['cleaned_content'][:200] + "...",  # Extrait
                rating=candidate['rating'],
                user_id=candidate['user_id'],
                movie=candidate['movie'],
                explanation=score_result['component_scores'],
                created_at=candidate['created_at'].isoformat() if pd.notna(candidate['created_at']) else ""
            )
            
            recommendations.append(recommendation)
        
        # Trier par score décroissant
        recommendations.sort(key=lambda x: x.similarity_score, reverse=True)
        
        # Appliquer la diversification
        if self.config['diversification_enabled']:
            recommendations = self._diversify_recommendations(recommendations)
        
        # Limiter le nombre de résultats
        return recommendations[:num_recommendations]
    
    def _diversify_recommendations(self, recommendations: List[RecommendationResult]) -> List[RecommendationResult]:
        """Applique des règles de diversification aux recommandations."""
        diversified = []
        user_counts = {}
        
        for rec in recommendations:
            # Limiter le nombre de recommandations par utilisateur
            user_count = user_counts.get(rec.user_id, 0)
            if user_count >= self.config['max_per_user']:
                continue
            
            diversified.append(rec)
            user_counts[rec.user_id] = user_count + 1
            
            if len(diversified) >= self.config['max_recommendations']:
                break
        
        return diversified
    
    def get_critique_details(self, critique_id: int) -> Optional[Dict[str, Any]]:
        """
        Retourne les détails d'une critique.
        
        Args:
            critique_id (int): ID de la critique
            
        Returns:
            Optional[Dict[str, Any]]: Détails de la critique ou None
        """
        if self.critiques_df is None:
            return None
        
        mask = self.critiques_df['id'] == critique_id
        if not mask.any():
            return None
        
        critique = self.critiques_df[mask].iloc[0]
        nlp_features = self.nlp_features.get(critique_id, {}) if self.nlp_features else {}
        
        return {
            'id': critique['id'],
            'movie': critique['movie'],
            'rating': critique['rating'],
            'user_id': critique['user_id'],
            'content': critique['cleaned_content'],
            'created_at': critique['created_at'].isoformat() if pd.notna(critique['created_at']) else "",
            'nlp_features': nlp_features
        }
    
    def get_statistics(self) -> Dict[str, Any]:
        """Retourne des statistiques sur le système."""
        if self.critiques_df is None:
            return {}
        
        stats = {
            'total_critiques': len(self.critiques_df),
            'movies': self.critiques_df['movie'].unique().tolist(),
            'critiques_per_movie': self.critiques_df['movie'].value_counts().to_dict(),
            'embeddings_computed': self.embeddings is not None,
            'nlp_features_computed': self.nlp_features is not None,
            'cache_enabled': self.cache_enabled
        }
        
        if self.cache:
            stats['cache_stats'] = self.cache.get_stats()
        
        return stats
    
    def update_config(self, new_config: Dict[str, Any]) -> None:
        """
        Met à jour la configuration du moteur.
        
        Args:
            new_config (Dict[str, Any]): Nouvelle configuration
        """
        self.config.update(new_config)
        logger.info(f"Configuration mise à jour: {new_config}")


if __name__ == "__main__":
    # Test du moteur de recommandation
    logging.basicConfig(level=logging.INFO)
    
    # Initialiser le moteur
    engine = RecommendationEngine(cache_enabled=False)  # Désactiver le cache pour les tests
    
    # Charger des données test (vous devrez adapter le chemin)
    try:
        engine.load_data("../fight_club_critiques.csv")
        engine.preprocess_critiques()
        
        # Obtenir des recommandations pour la première critique
        first_critique_id = engine.critiques_df.iloc[0]['id']
        recommendations = engine.get_recommendations(first_critique_id, num_recommendations=5)
        
        print(f"=== Recommandations pour la critique {first_critique_id} ===")
        for i, rec in enumerate(recommendations, 1):
            print(f"{i}. Score: {rec.similarity_score:.3f}")
            print(f"   Contenu: {rec.content}")
            print(f"   Note: {rec.rating}/10")
            print()
            
    except Exception as e:
        print(f"Erreur lors du test: {e}")

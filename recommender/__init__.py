"""
Module de recommandation pour critiques similaires.
"""

from .engine import RecommendationEngine, RecommendationResult
from .scoring import HybridScoringEngine, ScoringWeights
from .cache import RecommendationCache

__all__ = [
    'RecommendationEngine', 
    'RecommendationResult',
    'HybridScoringEngine', 
    'ScoringWeights',
    'RecommendationCache'
]

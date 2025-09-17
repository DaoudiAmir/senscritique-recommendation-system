"""
Modèles Pydantic pour l'API de recommandation.
"""

from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional
from datetime import datetime


class CritiqueDetails(BaseModel):
    """Détails d'une critique."""
    id: int
    movie: str
    rating: int = Field(..., ge=1, le=10, description="Note de 1 à 10")
    user_id: int
    content: str
    created_at: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": 20761,
                "movie": "Fight Club",
                "rating": 6,
                "user_id": 35796,
                "content": "Film trop violent avec beaucoup de bagarres...",
                "created_at": "2010-03-12T00:00:00"
            }
        }


class RecommendationItem(BaseModel):
    """Item de recommandation."""
    critique_id: int
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    content: str
    rating: int = Field(..., ge=1, le=10)
    user_id: int
    movie: str
    explanation: Dict[str, float]
    created_at: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "critique_id": 12345,
                "similarity_score": 0.87,
                "content": "Ce film m'a également déçu par sa violence...",
                "rating": 5,
                "user_id": 67890, 
                "movie": "Fight Club",
                "explanation": {
                    "semantic": 0.85,
                    "sentiment": 0.92,
                    "themes": 0.78,
                    "genre": 1.0,
                    "rating": 0.89
                },
                "created_at": "2010-04-15T00:00:00"
            }
        }


class RecommendationResponse(BaseModel):
    """Réponse complète de recommandation."""
    source_critique_id: int
    num_recommendations: int
    same_movie_only: bool
    processing_time_ms: float
    recommendations: List[RecommendationItem]
    
    class Config:
        json_schema_extra = {
            "example": {
                "source_critique_id": 20761,
                "num_recommendations": 5,
                "same_movie_only": True,
                "processing_time_ms": 150.5,
                "recommendations": [
                    {
                        "critique_id": 12345,
                        "similarity_score": 0.87,
                        "content": "Ce film m'a également déçu...",
                        "rating": 5,
                        "user_id": 67890,
                        "movie": "Fight Club",
                        "explanation": {
                            "semantic": 0.85,
                            "sentiment": 0.92,
                            "themes": 0.78,
                            "genre": 1.0,
                            "rating": 0.89
                        }
                    }
                ]
            }
        }


class RecommendationRequest(BaseModel):
    """Requête de recommandation."""
    critique_id: int = Field(..., gt=0, description="ID de la critique source")
    num_recommendations: int = Field(10, ge=1, le=50, description="Nombre de recommandations")
    same_movie_only: bool = Field(True, description="Recommander seulement le même film")
    min_similarity: float = Field(0.1, ge=0.0, le=1.0, description="Score minimal de similarité")
    
    class Config:
        json_schema_extra = {
            "example": {
                "critique_id": 20761,
                "num_recommendations": 10,
                "same_movie_only": True,
                "min_similarity": 0.1
            }
        }


class SystemStats(BaseModel):
    """Statistiques du système."""
    total_critiques: int
    movies: List[str]
    critiques_per_movie: Dict[str, int]
    embeddings_computed: bool
    nlp_features_computed: bool
    cache_enabled: bool
    cache_stats: Optional[Dict[str, Any]] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "total_critiques": 1500,
                "movies": ["Fight Club", "Interstellar"],
                "critiques_per_movie": {
                    "Fight Club": 800,
                    "Interstellar": 700
                },
                "embeddings_computed": True,
                "nlp_features_computed": True,
                "cache_enabled": True,
                "cache_stats": {
                    "hit_rate": 0.85,
                    "total_requests": 1000
                }
            }
        }


class NLPFeatures(BaseModel):
    """Features NLP d'une critique."""
    text_stats: Dict[str, int]
    sentiment: Dict[str, float]
    themes: Dict[str, float]
    entities: List[Dict[str, str]]
    key_phrases: List[str]
    
    class Config:
        json_schema_extra = {
            "example": {
                "text_stats": {
                    "original_length": 500,
                    "cleaned_length": 480,
                    "word_count": 85
                },
                "sentiment": {
                    "positive": 0.1,
                    "negative": 0.7,
                    "neutral": 0.2,
                    "compound": -0.3
                },
                "themes": {
                    "violence": 0.8,
                    "action": 0.4,
                    "romance": 0.0
                },
                "entities": [
                    {"text": "Fight Club", "label": "WORK_OF_ART", "description": "Œuvre artistique"}
                ],
                "key_phrases": ["film violent", "trop de bagarres", "scènes dérangeantes"]
            }
        }


class ErrorResponse(BaseModel):
    """Réponse d'erreur standardisée."""
    error: str
    detail: Optional[str] = None
    error_code: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "Critique not found",
                "detail": "La critique avec l'ID 99999 n'existe pas",
                "error_code": "CRITIQUE_NOT_FOUND",
                "timestamp": "2024-01-15T10:30:00"
            }
        }


class HealthCheck(BaseModel):
    """Réponse de health check."""
    status: str
    version: str
    uptime_seconds: float
    system_ready: bool
    components: Dict[str, str]
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "uptime_seconds": 3600.0,
                "system_ready": True,
                "components": {
                    "nlp_processor": "ready",
                    "embedding_generator": "ready",
                    "recommendation_engine": "ready",
                    "cache": "ready"
                }
            }
        }


class BatchRecommendationRequest(BaseModel):
    """Requête de recommandations en batch."""
    critique_ids: List[int] = Field(..., min_items=1, max_items=10)
    num_recommendations: int = Field(5, ge=1, le=20)
    same_movie_only: bool = Field(True)
    
    @validator('critique_ids')
    def validate_critique_ids(cls, v):
        if len(set(v)) != len(v):
            raise ValueError('Les IDs de critiques doivent être uniques')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "critique_ids": [20761, 20762, 20763],
                "num_recommendations": 5,
                "same_movie_only": True
            }
        }


class BatchRecommendationResponse(BaseModel):
    """Réponse de recommandations en batch."""
    results: Dict[int, List[RecommendationItem]]
    processing_time_ms: float
    total_processed: int
    errors: Dict[int, str] = Field(default_factory=dict)
    
    class Config:
        json_schema_extra = {
            "example": {
                "results": {
                    20761: [
                        {
                            "critique_id": 12345,
                            "similarity_score": 0.87,
                            "content": "Film également décevant...",
                            "rating": 5,
                            "user_id": 67890,
                            "movie": "Fight Club",
                            "explanation": {"semantic": 0.85}
                        }
                    ]
                },
                "processing_time_ms": 450.2,
                "total_processed": 3,
                "errors": {
                    20764: "Critique non trouvée"
                }
            }
        }


class ScoringWeightsUpdate(BaseModel):
    """Modèle pour mettre à jour les poids de scoring."""
    semantic: Optional[float] = Field(None, ge=0.0, le=1.0)
    sentiment: Optional[float] = Field(None, ge=0.0, le=1.0)
    themes: Optional[float] = Field(None, ge=0.0, le=1.0)
    genre: Optional[float] = Field(None, ge=0.0, le=1.0)
    rating: Optional[float] = Field(None, ge=0.0, le=1.0)
    
    @validator('*', pre=True)
    def validate_weights_sum(cls, v, values):
        """Valide que la somme des poids ne dépasse pas 1.0."""
        if v is not None:
            non_none_values = [val for val in values.values() if val is not None] + [v]
            if sum(non_none_values) > 1.0:
                raise ValueError('La somme des poids ne peut pas dépasser 1.0')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "semantic": 0.45,
                "sentiment": 0.25,
                "themes": 0.20,
                "genre": 0.05,
                "rating": 0.05
            }
        }

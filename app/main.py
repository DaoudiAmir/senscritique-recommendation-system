"""
API FastAPI principale pour le système de recommandation SensCritique.
"""

import time
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from .models import (
    RecommendationRequest, RecommendationResponse, RecommendationItem,
    CritiqueDetails, SystemStats, NLPFeatures, ErrorResponse, HealthCheck,
    BatchRecommendationRequest, BatchRecommendationResponse, ScoringWeightsUpdate
)
from recommender.engine import RecommendationEngine, RecommendationResult

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Configuration globale
APP_VERSION = "1.0.0"
app_start_time = time.time()

# Instance globale du moteur de recommandation
recommendation_engine: Optional[RecommendationEngine] = None

# Création de l'application FastAPI
app = FastAPI(
    title="SensCritique Recommendation API",
    description="API de recommandation de critiques similaires basée sur l'analyse NLP et la similarité sémantique",
    version=APP_VERSION,
    contact={
        "name": "Équipe SensCritique",
        "email": "dev@senscritique.com",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    }
)

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En production, spécifier les domaines autorisés
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def get_recommendation_engine() -> RecommendationEngine:
    """Dependency pour obtenir l'instance du moteur de recommandation."""
    global recommendation_engine
    
    if recommendation_engine is None:
        raise HTTPException(
            status_code=503,
            detail="Le moteur de recommandation n'est pas initialisé. Appelez /initialize d'abord."
        )
    
    return recommendation_engine


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Gestionnaire global d'exceptions."""
    logger.error(f"Erreur non gérée: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal Server Error",
            detail=str(exc),
            error_code="INTERNAL_ERROR"
        ).dict()
    )


@app.get("/", summary="Page d'accueil de l'API")
async def root():
    """Point d'entrée de l'API."""
    return {
        "message": "SensCritique Recommendation API",
        "version": APP_VERSION,
        "docs": "/docs",
        "health": "/health",
        "status": "running"
    }


@app.get("/health", response_model=HealthCheck, summary="Vérification de l'état du système")
async def health_check():
    """Vérifie l'état de santé du système."""
    uptime = time.time() - app_start_time
    
    components = {
        "api": "ready",
        "recommendation_engine": "ready" if recommendation_engine else "not_initialized",
    }
    
    if recommendation_engine:
        try:
            stats = recommendation_engine.get_statistics()
            components.update({
                "nlp_processor": "ready" if stats.get('nlp_features_computed') else "not_ready",
                "embedding_generator": "ready" if stats.get('embeddings_computed') else "not_ready",
                "cache": "ready" if stats.get('cache_enabled') else "disabled"
            })
        except Exception as e:
            logger.error(f"Erreur lors de la vérification des composants: {e}")
            components["recommendation_engine"] = "error"
    
    system_ready = all(status in ["ready", "disabled"] for status in components.values())
    
    return HealthCheck(
        status="healthy" if system_ready else "degraded",
        version=APP_VERSION,
        uptime_seconds=uptime,
        system_ready=system_ready,
        components=components
    )


@app.post("/initialize", summary="Initialise le système avec des données")
async def initialize_system(
    background_tasks: BackgroundTasks,
    data_path: str = Query(..., description="Chemin vers les données (fichier ou dossier)"),
    force_recompute: bool = Query(False, description="Forcer le recalcul des features"),
    cache_enabled: bool = Query(True, description="Activer le cache")
):
    """
    Initialise le système de recommandation avec des données.
    
    Cette opération peut prendre plusieurs minutes selon la taille des données.
    """
    global recommendation_engine
    
    def initialize_engine():
        global recommendation_engine
        try:
            logger.info(f"Initialisation du moteur avec les données: {data_path}")
            
            # Créer une nouvelle instance
            recommendation_engine = RecommendationEngine(cache_enabled=cache_enabled)
            
            # Charger les données
            recommendation_engine.load_data(data_path)
            
            # Préprocesser (NLP + Embeddings)
            recommendation_engine.preprocess_critiques(force_recompute=force_recompute)
            
            logger.info("Initialisation terminée avec succès")
            
        except Exception as e:
            logger.error(f"Erreur lors de l'initialisation: {e}")
            recommendation_engine = None
            raise
    
    # Lancer l'initialisation en arrière-plan pour les gros datasets
    background_tasks.add_task(initialize_engine)
    
    return {
        "message": "Initialisation démarrée en arrière-plan",
        "data_path": data_path,
        "force_recompute": force_recompute,
        "cache_enabled": cache_enabled,
        "status": "processing"
    }


@app.get("/recommendations/{critique_id}", response_model=RecommendationResponse,
         summary="Obtient des recommandations pour une critique")
async def get_recommendations(
    critique_id: int,
    limit: int = Query(10, ge=1, le=50, description="Nombre de recommandations"),
    same_movie_only: bool = Query(True, description="Recommander seulement le même film"),
    min_similarity: float = Query(0.1, ge=0.0, le=1.0, description="Score minimal de similarité"),
    engine: RecommendationEngine = Depends(get_recommendation_engine)
):
    """
    Obtient des recommandations de critiques similaires.
    
    - **critique_id**: ID de la critique source
    - **limit**: Nombre de recommandations à retourner (1-50)
    - **same_movie_only**: Si True, recommande seulement des critiques du même film
    - **min_similarity**: Score minimal de similarité requis
    """
    start_time = time.time()
    
    try:
        # Vérifier que la critique existe
        critique_details = engine.get_critique_details(critique_id)
        if not critique_details:
            raise HTTPException(
                status_code=404,
                detail=f"Critique {critique_id} non trouvée"
            )
        
        # Obtenir les recommandations
        recommendations = engine.get_recommendations(
            critique_id=critique_id,
            num_recommendations=limit,
            same_movie_only=same_movie_only
        )
        
        # Filtrer par score minimal
        filtered_recommendations = [
            rec for rec in recommendations 
            if rec.similarity_score >= min_similarity
        ]
        
        # Convertir en format API
        recommendation_items = [
            RecommendationItem(
                critique_id=rec.critique_id,
                similarity_score=rec.similarity_score,
                content=rec.content,
                rating=rec.rating,
                user_id=rec.user_id,
                movie=rec.movie,
                explanation=rec.explanation,
                created_at=rec.created_at
            )
            for rec in filtered_recommendations
        ]
        
        processing_time = (time.time() - start_time) * 1000
        
        return RecommendationResponse(
            source_critique_id=critique_id,
            num_recommendations=len(recommendation_items),
            same_movie_only=same_movie_only,
            processing_time_ms=processing_time,
            recommendations=recommendation_items
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la recommandation pour {critique_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/recommendations/batch", response_model=BatchRecommendationResponse,
          summary="Obtient des recommandations en batch")
async def get_batch_recommendations(
    request: BatchRecommendationRequest,
    engine: RecommendationEngine = Depends(get_recommendation_engine)
):
    """
    Obtient des recommandations pour plusieurs critiques en une seule requête.
    
    Utile pour optimiser les performances lors du traitement de plusieurs critiques.
    """
    start_time = time.time()
    results = {}
    errors = {}
    
    for critique_id in request.critique_ids:
        try:
            recommendations = engine.get_recommendations(
                critique_id=critique_id,
                num_recommendations=request.num_recommendations,
                same_movie_only=request.same_movie_only
            )
            
            recommendation_items = [
                RecommendationItem(
                    critique_id=rec.critique_id,
                    similarity_score=rec.similarity_score,
                    content=rec.content,
                    rating=rec.rating,
                    user_id=rec.user_id,
                    movie=rec.movie,
                    explanation=rec.explanation,
                    created_at=rec.created_at
                )
                for rec in recommendations
            ]
            
            results[critique_id] = recommendation_items
            
        except Exception as e:
            logger.error(f"Erreur pour critique {critique_id}: {e}")
            errors[critique_id] = str(e)
    
    processing_time = (time.time() - start_time) * 1000
    
    return BatchRecommendationResponse(
        results=results,
        processing_time_ms=processing_time,
        total_processed=len(results),
        errors=errors
    )


@app.get("/critiques/{critique_id}", response_model=CritiqueDetails,
         summary="Obtient les détails d'une critique")
async def get_critique_details(
    critique_id: int,
    engine: RecommendationEngine = Depends(get_recommendation_engine)
):
    """Récupère les détails complets d'une critique."""
    details = engine.get_critique_details(critique_id)
    
    if not details:
        raise HTTPException(
            status_code=404,
            detail=f"Critique {critique_id} non trouvée"
        )
    
    return CritiqueDetails(
        id=details['id'],
        movie=details['movie'],
        rating=details['rating'],
        user_id=details['user_id'],
        content=details['content'],
        created_at=details.get('created_at')
    )


@app.get("/critiques/{critique_id}/nlp", response_model=NLPFeatures,
         summary="Obtient les features NLP d'une critique")
async def get_critique_nlp_features(
    critique_id: int,
    engine: RecommendationEngine = Depends(get_recommendation_engine)
):
    """Récupère les features NLP calculées pour une critique."""
    details = engine.get_critique_details(critique_id)
    
    if not details:
        raise HTTPException(
            status_code=404,
            detail=f"Critique {critique_id} non trouvée"
        )
    
    nlp_features = details.get('nlp_features', {})
    
    if not nlp_features:
        raise HTTPException(
            status_code=404,
            detail=f"Features NLP non calculées pour la critique {critique_id}"
        )
    
    return NLPFeatures(**nlp_features)


@app.get("/statistics", response_model=SystemStats, summary="Statistiques du système")
async def get_system_statistics(
    engine: RecommendationEngine = Depends(get_recommendation_engine)
):
    """Récupère les statistiques complètes du système."""
    stats = engine.get_statistics()
    return SystemStats(**stats)


@app.post("/config/scoring-weights", summary="Met à jour les poids de scoring")
async def update_scoring_weights(
    weights: ScoringWeightsUpdate,
    engine: RecommendationEngine = Depends(get_recommendation_engine)
):
    """
    Met à jour les poids de l'algorithme de scoring hybride.
    
    Permet d'ajuster l'importance relative de chaque composante:
    - semantic: Similarité sémantique des embeddings
    - sentiment: Proximité du sentiment
    - themes: Similarité des thèmes détectés
    - genre: Bonus pour le même film/genre
    - rating: Proximité des notes
    """
    try:
        # Convertir en dictionnaire et filtrer les valeurs None
        weight_updates = {k: v for k, v in weights.dict().items() if v is not None}
        
        if not weight_updates:
            raise HTTPException(
                status_code=400,
                detail="Aucun poids à mettre à jour"
            )
        
        # Mettre à jour les poids
        engine.scoring_engine.update_weights(weight_updates)
        
        return {
            "message": "Poids mis à jour avec succès",
            "updated_weights": weight_updates,
            "current_weights": engine.scoring_engine.weights.__dict__
        }
        
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour des poids: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/cache", summary="Vide le cache")
async def clear_cache(
    engine: RecommendationEngine = Depends(get_recommendation_engine)
):
    """Vide complètement le cache du système."""
    if engine.cache:
        engine.cache.clear()
        return {"message": "Cache vidé avec succès"}
    else:
        return {"message": "Cache non activé"}


if __name__ == "__main__":
    # Configuration pour le développement
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

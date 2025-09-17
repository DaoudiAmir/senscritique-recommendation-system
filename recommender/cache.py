"""
Système de cache pour les recommandations.
"""

import time
import json
import logging
from typing import Any, Optional, Dict
from dataclasses import dataclass, asdict
import hashlib

logger = logging.getLogger(__name__)

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis non disponible, utilisation du cache en mémoire")


@dataclass
class CacheEntry:
    """Entrée de cache avec métadonnées."""
    data: Any
    created_at: float
    expires_at: float
    access_count: int = 0
    last_accessed: float = 0.0


class InMemoryCache:
    """Cache en mémoire simple avec TTL."""
    
    def __init__(self, ttl: int = 3600, max_size: int = 1000):
        """
        Initialise le cache en mémoire.
        
        Args:
            ttl (int): Durée de vie en secondes
            max_size (int): Taille maximale du cache
        """
        self.ttl = ttl
        self.max_size = max_size
        self._cache: Dict[str, CacheEntry] = {}
        self._access_order = []  # Pour LRU
        
    def get(self, key: str) -> Optional[Any]:
        """Récupère une valeur du cache."""
        if key not in self._cache:
            return None
        
        entry = self._cache[key]
        current_time = time.time()
        
        # Vérifier l'expiration
        if current_time > entry.expires_at:
            self._remove(key)
            return None
        
        # Mettre à jour les stats d'accès
        entry.access_count += 1
        entry.last_accessed = current_time
        
        # Mettre à jour l'ordre LRU
        if key in self._access_order:
            self._access_order.remove(key)
        self._access_order.append(key)
        
        return entry.data
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Stocke une valeur dans le cache."""
        current_time = time.time()
        effective_ttl = ttl or self.ttl
        
        # Nettoyer le cache si nécessaire
        self._cleanup()
        
        # Eviction LRU si le cache est plein
        if len(self._cache) >= self.max_size and key not in self._cache:
            self._evict_lru()
        
        entry = CacheEntry(
            data=value,
            created_at=current_time,
            expires_at=current_time + effective_ttl,
            access_count=0,
            last_accessed=current_time
        )
        
        self._cache[key] = entry
        
        if key in self._access_order:
            self._access_order.remove(key)
        self._access_order.append(key)
    
    def delete(self, key: str) -> bool:
        """Supprime une clé du cache."""
        if key in self._cache:
            self._remove(key)
            return True
        return False
    
    def clear(self) -> None:
        """Vide le cache."""
        self._cache.clear()
        self._access_order.clear()
    
    def _remove(self, key: str) -> None:
        """Supprime une entrée du cache."""
        if key in self._cache:
            del self._cache[key]
        if key in self._access_order:
            self._access_order.remove(key)
    
    def _cleanup(self) -> None:
        """Nettoie les entrées expirées."""
        current_time = time.time()
        expired_keys = [
            key for key, entry in self._cache.items()
            if current_time > entry.expires_at
        ]
        
        for key in expired_keys:
            self._remove(key)
    
    def _evict_lru(self) -> None:
        """Évince l'entrée la moins récemment utilisée."""
        if self._access_order:
            lru_key = self._access_order[0]
            self._remove(lru_key)
    
    def get_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques du cache."""
        current_time = time.time()
        active_entries = [
            entry for entry in self._cache.values()
            if current_time <= entry.expires_at
        ]
        
        total_accesses = sum(entry.access_count for entry in active_entries)
        
        return {
            'type': 'memory',
            'total_entries': len(self._cache),
            'active_entries': len(active_entries),
            'total_accesses': total_accesses,
            'max_size': self.max_size,
            'hit_rate': 0.0  # Calculé ailleurs
        }


class RedisCache:
    """Cache Redis avec sérialisation JSON."""
    
    def __init__(self, host: str = 'localhost', port: int = 6379, 
                 db: int = 0, ttl: int = 3600, prefix: str = 'senscritique:'):
        """
        Initialise le cache Redis.
        
        Args:
            host (str): Host Redis
            port (int): Port Redis  
            db (int): Numéro de base de données
            ttl (int): Durée de vie par défaut
            prefix (str): Préfixe pour les clés
        """
        if not REDIS_AVAILABLE:
            raise ImportError("Redis n'est pas installé")
        
        self.ttl = ttl
        self.prefix = prefix
        
        try:
            self.redis_client = redis.Redis(
                host=host, port=port, db=db,
                decode_responses=True, 
                socket_connect_timeout=2,
                socket_timeout=2
            )
            # Test de connexion
            self.redis_client.ping()
            logger.info(f"Connexion Redis établie: {host}:{port}/{db}")
            
        except Exception as e:
            logger.error(f"Impossible de se connecter à Redis: {e}")
            raise
    
    def _make_key(self, key: str) -> str:
        """Génère une clé Redis avec préfixe."""
        return f"{self.prefix}{key}"
    
    def get(self, key: str) -> Optional[Any]:
        """Récupère une valeur du cache Redis."""
        try:
            redis_key = self._make_key(key)
            value = self.redis_client.get(redis_key)
            
            if value is None:
                return None
                
            # Désérialiser
            return json.loads(value)
            
        except Exception as e:
            logger.error(f"Erreur lors de la lecture Redis: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Stocke une valeur dans Redis."""
        try:
            redis_key = self._make_key(key)
            effective_ttl = ttl or self.ttl
            
            # Sérialiser
            serialized_value = json.dumps(value, default=str)
            
            self.redis_client.setex(redis_key, effective_ttl, serialized_value)
            
        except Exception as e:
            logger.error(f"Erreur lors de l'écriture Redis: {e}")
    
    def delete(self, key: str) -> bool:
        """Supprime une clé de Redis."""
        try:
            redis_key = self._make_key(key)
            result = self.redis_client.delete(redis_key)
            return result > 0
            
        except Exception as e:
            logger.error(f"Erreur lors de la suppression Redis: {e}")
            return False
    
    def clear(self) -> None:
        """Vide toutes les clés avec le préfixe."""
        try:
            pattern = f"{self.prefix}*"
            keys = self.redis_client.keys(pattern)
            if keys:
                self.redis_client.delete(*keys)
                logger.info(f"Supprimé {len(keys)} clés du cache Redis")
                
        except Exception as e:
            logger.error(f"Erreur lors du nettoyage Redis: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques Redis."""
        try:
            info = self.redis_client.info('memory')
            pattern = f"{self.prefix}*"
            key_count = len(self.redis_client.keys(pattern))
            
            return {
                'type': 'redis',
                'total_keys': key_count,
                'memory_usage': info.get('used_memory_human', 'Unknown'),
                'connected_clients': self.redis_client.info().get('connected_clients', 0),
                'hit_rate': 0.0  # Calculé ailleurs
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des stats Redis: {e}")
            return {'type': 'redis', 'error': str(e)}


class RecommendationCache:
    """Cache adapté aux recommandations avec fallback automatique."""
    
    def __init__(self, ttl: int = 3600, use_redis: bool = True, 
                 redis_config: Optional[Dict[str, Any]] = None):
        """
        Initialise le système de cache.
        
        Args:
            ttl (int): Durée de vie par défaut
            use_redis (bool): Essayer d'utiliser Redis
            redis_config (Optional[Dict[str, Any]]): Configuration Redis
        """
        self.ttl = ttl
        self.hit_count = 0
        self.miss_count = 0
        
        # Tenter d'initialiser Redis
        self.cache = None
        if use_redis and REDIS_AVAILABLE:
            try:
                config = redis_config or {}
                self.cache = RedisCache(ttl=ttl, **config)
                logger.info("Cache Redis initialisé")
            except Exception as e:
                logger.warning(f"Impossible d'utiliser Redis: {e}")
        
        # Fallback vers le cache mémoire
        if self.cache is None:
            self.cache = InMemoryCache(ttl=ttl)
            logger.info("Cache mémoire initialisé")
    
    def generate_cache_key(self, *args, **kwargs) -> str:
        """
        Génère une clé de cache déterministe.
        
        Args:
            *args: Arguments positionnels
            **kwargs: Arguments nommés
            
        Returns:
            str: Clé de cache hashée
        """
        # Créer une représentation stable des arguments
        key_data = {
            'args': args,
            'kwargs': sorted(kwargs.items())
        }
        
        # Hasher pour créer une clé courte et unique
        key_str = json.dumps(key_data, sort_keys=True, default=str)
        hash_key = hashlib.md5(key_str.encode()).hexdigest()
        
        return hash_key
    
    def get(self, key: str) -> Optional[Any]:
        """Récupère une valeur du cache."""
        value = self.cache.get(key)
        
        if value is not None:
            self.hit_count += 1
        else:
            self.miss_count += 1
            
        return value
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Stocke une valeur dans le cache."""
        self.cache.set(key, value, ttl)
    
    def delete(self, key: str) -> bool:
        """Supprime une clé du cache."""
        return self.cache.delete(key)
    
    def clear(self) -> None:
        """Vide le cache."""
        self.cache.clear()
        self.hit_count = 0
        self.miss_count = 0
    
    def get_hit_rate(self) -> float:
        """Calcule le taux de hit du cache."""
        total = self.hit_count + self.miss_count
        return self.hit_count / total if total > 0 else 0.0
    
    def get_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques complètes du cache."""
        base_stats = self.cache.get_stats()
        base_stats.update({
            'hit_count': self.hit_count,
            'miss_count': self.miss_count,
            'hit_rate': self.get_hit_rate(),
            'total_requests': self.hit_count + self.miss_count
        })
        
        return base_stats
    
    def cache_recommendations(self, critique_id: int, recommendations: list, 
                            params: Dict[str, Any] = None) -> str:
        """
        Met en cache des recommandations avec une clé optimisée.
        
        Args:
            critique_id (int): ID de la critique source
            recommendations (list): Liste des recommandations
            params (Dict[str, Any]): Paramètres de la requête
            
        Returns:
            str: Clé de cache utilisée
        """
        params = params or {}
        cache_key = self.generate_cache_key(
            'recommendations', critique_id, **params
        )
        
        # Préparer les données pour le cache
        cache_data = {
            'critique_id': critique_id,
            'recommendations': recommendations,
            'params': params,
            'cached_at': time.time()
        }
        
        self.set(cache_key, cache_data)
        return cache_key
    
    def get_cached_recommendations(self, critique_id: int, 
                                 params: Dict[str, Any] = None) -> Optional[list]:
        """
        Récupère des recommandations mises en cache.
        
        Args:
            critique_id (int): ID de la critique source
            params (Dict[str, Any]): Paramètres de la requête
            
        Returns:
            Optional[list]: Recommandations ou None
        """
        params = params or {}
        cache_key = self.generate_cache_key(
            'recommendations', critique_id, **params
        )
        
        cached_data = self.get(cache_key)
        if cached_data:
            return cached_data.get('recommendations')
        
        return None


if __name__ == "__main__":
    # Test du système de cache
    logging.basicConfig(level=logging.INFO)
    
    # Test cache mémoire
    print("=== Test Cache Mémoire ===")
    memory_cache = RecommendationCache(use_redis=False)
    
    memory_cache.set("test_key", {"data": "test_value"})
    result = memory_cache.get("test_key")
    print(f"Résultat: {result}")
    print(f"Stats: {memory_cache.get_stats()}")
    
    # Test cache Redis (si disponible)
    if REDIS_AVAILABLE:
        print("\n=== Test Cache Redis ===")
        try:
            redis_cache = RecommendationCache(use_redis=True)
            redis_cache.set("test_redis", {"data": "redis_value"})
            result = redis_cache.get("test_redis")
            print(f"Résultat Redis: {result}")
            print(f"Stats Redis: {redis_cache.get_stats()}")
        except Exception as e:
            print(f"Erreur Redis: {e}")
    
    # Test génération de clés
    print("\n=== Test Génération Clés ===")
    cache = RecommendationCache(use_redis=False)
    key1 = cache.generate_cache_key("critique", 123, limit=10, same_movie=True)
    key2 = cache.generate_cache_key("critique", 123, same_movie=True, limit=10)
    print(f"Clé 1: {key1}")
    print(f"Clé 2: {key2}")
    print(f"Identiques: {key1 == key2}")  # Devrait être True

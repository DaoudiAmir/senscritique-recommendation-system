"""
Module de génération d'embeddings pour les critiques de films.
"""

import numpy as np
from typing import List, Dict, Any, Optional, Union
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import logging
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Générateur d'embeddings pour les critiques de films."""
    
    def __init__(self, model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"):
        """
        Initialise le générateur d'embeddings.
        
        Args:
            model_name (str): Nom du modèle Sentence Transformers à utiliser
        """
        self.model_name = model_name
        self.sentence_model = None
        self.tfidf_vectorizer = None
        self.embeddings_cache = {}
        self._load_model()
    
    def _load_model(self) -> None:
        """Charge le modèle Sentence Transformers."""
        try:
            self.sentence_model = SentenceTransformer(self.model_name)
            logger.info(f"Modèle '{self.model_name}' chargé avec succès")
        except Exception as e:
            logger.warning(f"Impossible de charger '{self.model_name}': {e}")
            # Fallback vers un modèle plus léger
            try:
                fallback_model = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
                self.sentence_model = SentenceTransformer(fallback_model)
                logger.info(f"Modèle de secours '{fallback_model}' chargé")
            except Exception as e2:
                logger.error(f"Impossible de charger un modèle d'embeddings: {e2}")
                raise
    
    def generate_sentence_embeddings(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """
        Génère les embeddings BERT/Sentence Transformers.
        
        Args:
            texts (List[str]): Liste des textes à vectoriser
            batch_size (int): Taille des batches pour le traitement
            
        Returns:
            np.ndarray: Matrice d'embeddings (n_texts, embedding_dim)
        """
        if not self.sentence_model:
            raise ValueError("Modèle Sentence Transformers non chargé")
        
        if not texts:
            return np.array([])
        
        # Nettoyer et préparer les textes
        clean_texts = [text.strip() if text else "" for text in texts]
        
        try:
            embeddings = self.sentence_model.encode(
                clean_texts,
                batch_size=batch_size,
                show_progress_bar=len(texts) > 100,
                convert_to_numpy=True
            )
            
            logger.info(f"Généré {embeddings.shape[0]} embeddings de dimension {embeddings.shape[1]}")
            return embeddings
            
        except Exception as e:
            logger.error(f"Erreur lors de la génération d'embeddings: {e}")
            raise
    
    def generate_tfidf_features(self, texts: List[str], max_features: int = 5000) -> np.ndarray:
        """
        Génère les features TF-IDF.
        
        Args:
            texts (List[str]): Liste des textes à vectoriser
            max_features (int): Nombre maximum de features TF-IDF
            
        Returns:
            np.ndarray: Matrice TF-IDF sparse
        """
        if not texts:
            return np.array([])
        
        # Initialiser le vectorizer si nécessaire
        if self.tfidf_vectorizer is None:
            self.tfidf_vectorizer = TfidfVectorizer(
                max_features=max_features,
                ngram_range=(1, 3),  # Uni, bi et trigrammes
                stop_words=None,     # Géré au niveau du preprocessing
                lowercase=True,
                min_df=2,           # Ignore les termes très rares
                max_df=0.95         # Ignore les termes très fréquents
            )
            
            # Fit sur le corpus
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(texts)
            logger.info(f"TF-IDF vectorizer entraîné avec {len(self.tfidf_vectorizer.vocabulary_)} features")
        else:
            # Transform seulement
            tfidf_matrix = self.tfidf_vectorizer.transform(texts)
        
        return tfidf_matrix.toarray()
    
    def generate_hybrid_embeddings(self, texts: List[str], 
                                 sentence_weight: float = 0.7,
                                 tfidf_weight: float = 0.3) -> np.ndarray:
        """
        Génère des embeddings hybrides combinant Sentence Transformers et TF-IDF.
        
        Args:
            texts (List[str]): Liste des textes
            sentence_weight (float): Poids des embeddings Sentence Transformers
            tfidf_weight (float): Poids des features TF-IDF
            
        Returns:
            np.ndarray: Embeddings hybrides
        """
        if not texts:
            return np.array([])
        
        # Générer les deux types d'embeddings
        sentence_embeddings = self.generate_sentence_embeddings(texts)
        tfidf_features = self.generate_tfidf_features(texts)
        
        # Normaliser les embeddings pour la combinaison
        from sklearn.preprocessing import StandardScaler
        
        scaler_sentence = StandardScaler()
        scaler_tfidf = StandardScaler()
        
        sentence_norm = scaler_sentence.fit_transform(sentence_embeddings)
        tfidf_norm = scaler_tfidf.fit_transform(tfidf_features)
        
        # Combiner avec les poids
        hybrid_embeddings = np.concatenate([
            sentence_norm * sentence_weight,
            tfidf_norm * tfidf_weight
        ], axis=1)
        
        logger.info(f"Embeddings hybrides générés: {hybrid_embeddings.shape}")
        return hybrid_embeddings
    
    def compute_similarity_matrix(self, embeddings: np.ndarray) -> np.ndarray:
        """
        Calcule la matrice de similarité cosinus.
        
        Args:
            embeddings (np.ndarray): Matrice d'embeddings
            
        Returns:
            np.ndarray: Matrice de similarité (n_samples, n_samples)
        """
        if embeddings.size == 0:
            return np.array([])
        
        similarity_matrix = cosine_similarity(embeddings)
        logger.info(f"Matrice de similarité calculée: {similarity_matrix.shape}")
        
        return similarity_matrix
    
    def find_most_similar(self, query_embedding: np.ndarray, 
                         corpus_embeddings: np.ndarray,
                         top_k: int = 10) -> List[Dict[str, Any]]:
        """
        Trouve les embeddings les plus similaires à la requête.
        
        Args:
            query_embedding (np.ndarray): Embedding de la requête
            corpus_embeddings (np.ndarray): Embeddings du corpus
            top_k (int): Nombre de résultats à retourner
            
        Returns:
            List[Dict[str, Any]]: Liste des résultats avec scores de similarité
        """
        if query_embedding.size == 0 or corpus_embeddings.size == 0:
            return []
        
        # Calculer les similarités
        similarities = cosine_similarity(
            query_embedding.reshape(1, -1), 
            corpus_embeddings
        )[0]
        
        # Trier et récupérer les top_k
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            results.append({
                'index': int(idx),
                'similarity': float(similarities[idx])
            })
        
        return results
    
    def cache_embeddings(self, cache_key: str, embeddings: np.ndarray) -> None:
        """
        Met en cache les embeddings calculés.
        
        Args:
            cache_key (str): Clé de cache
            embeddings (np.ndarray): Embeddings à cacher
        """
        self.embeddings_cache[cache_key] = embeddings
        logger.info(f"Embeddings mis en cache avec la clé '{cache_key}'")
    
    def get_cached_embeddings(self, cache_key: str) -> Optional[np.ndarray]:
        """
        Récupère les embeddings depuis le cache.
        
        Args:
            cache_key (str): Clé de cache
            
        Returns:
            Optional[np.ndarray]: Embeddings ou None si non trouvé
        """
        return self.embeddings_cache.get(cache_key)
    
    def save_embeddings(self, embeddings: np.ndarray, file_path: str) -> None:
        """
        Sauvegarde les embeddings sur disque.
        
        Args:
            embeddings (np.ndarray): Embeddings à sauvegarder
            file_path (str): Chemin du fichier de sauvegarde
        """
        try:
            np.save(file_path, embeddings)
            logger.info(f"Embeddings sauvegardés dans {file_path}")
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde: {e}")
            raise
    
    def load_embeddings(self, file_path: str) -> np.ndarray:
        """
        Charge les embeddings depuis le disque.
        
        Args:
            file_path (str): Chemin du fichier à charger
            
        Returns:
            np.ndarray: Embeddings chargés
        """
        try:
            embeddings = np.load(file_path)
            logger.info(f"Embeddings chargés depuis {file_path}")
            return embeddings
        except Exception as e:
            logger.error(f"Erreur lors du chargement: {e}")
            raise
    
    def save_vectorizer(self, file_path: str) -> None:
        """
        Sauvegarde le vectorizer TF-IDF.
        
        Args:
            file_path (str): Chemin de sauvegarde
        """
        if self.tfidf_vectorizer is None:
            logger.warning("Aucun vectorizer TF-IDF à sauvegarder")
            return
        
        try:
            with open(file_path, 'wb') as f:
                pickle.dump(self.tfidf_vectorizer, f)
            logger.info(f"Vectorizer TF-IDF sauvegardé dans {file_path}")
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde du vectorizer: {e}")
            raise
    
    def load_vectorizer(self, file_path: str) -> None:
        """
        Charge le vectorizer TF-IDF.
        
        Args:
            file_path (str): Chemin du fichier
        """
        try:
            with open(file_path, 'rb') as f:
                self.tfidf_vectorizer = pickle.load(f)
            logger.info(f"Vectorizer TF-IDF chargé depuis {file_path}")
        except Exception as e:
            logger.error(f"Erreur lors du chargement du vectorizer: {e}")
            raise


def create_embeddings_for_dataset(texts: List[str], 
                                save_path: Optional[str] = None) -> np.ndarray:
    """
    Fonction utilitaire pour créer des embeddings pour un dataset.
    
    Args:
        texts (List[str]): Liste des textes
        save_path (Optional[str]): Chemin de sauvegarde optionnel
        
    Returns:
        np.ndarray: Embeddings générés
    """
    generator = EmbeddingGenerator()
    embeddings = generator.generate_hybrid_embeddings(texts)
    
    if save_path:
        generator.save_embeddings(embeddings, save_path)
    
    return embeddings


if __name__ == "__main__":
    # Test du générateur d'embeddings
    logging.basicConfig(level=logging.INFO)
    
    generator = EmbeddingGenerator()
    
    # Textes de test
    test_texts = [
        "Fight Club est un film violent avec beaucoup de bagarres",
        "J'ai adoré ce film romantique, très émouvant",
        "Film d'action spectaculaire avec des explosions",
        "Comédie hilarante qui m'a fait beaucoup rire"
    ]
    
    # Générer les embeddings
    embeddings = generator.generate_hybrid_embeddings(test_texts)
    print(f"Embeddings générés: {embeddings.shape}")
    
    # Calculer les similarités
    similarity_matrix = generator.compute_similarity_matrix(embeddings)
    print(f"Matrice de similarité: {similarity_matrix.shape}")
    
    # Trouver les plus similaires au premier texte
    similar = generator.find_most_similar(embeddings[0], embeddings, top_k=3)
    print(f"Textes similaires: {similar}")

"""
Module de traitement NLP pour l'analyse des critiques de films.
"""

import spacy
import re
from typing import List, Dict, Any, Optional, Tuple
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import logging
from functools import lru_cache

logger = logging.getLogger(__name__)


class CritiqueNLPProcessor:
    """Classe pour le traitement NLP des critiques de films."""
    
    def __init__(self, model_name: str = "fr_core_news_md"):
        """
        Initialise le processeur NLP.
        
        Args:
            model_name (str): Nom du modèle spaCy à utiliser
        """
        self.model_name = model_name
        self.nlp = None
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
        self._load_model()
        
        # Dictionnaire de thèmes spécifiques au cinéma
        self.cinema_themes = {
            'violence': [
                'violence', 'violent', 'bagarre', 'bagarres', 'combat', 'combats',
                'guerre', 'meurtre', 'tuer', 'mort', 'sang', 'brutal', 'agression'
            ],
            'romance': [
                'amour', 'romance', 'romantique', 'couple', 'mariage', 'baiser',
                'passion', 'séduction', 'relation', 'sentiment', 'cœur'
            ],
            'action': [
                'action', 'aventure', 'poursuite', 'course', 'explosion', 'arme',
                'pistolet', 'fusil', 'bataille', 'héros', 'cascade'
            ],
            'comedie': [
                'drôle', 'drole', 'comique', 'humour', 'rire', 'blague', 'marrant',
                'amusant', 'hilarant', 'comique', 'gag', 'farce'
            ],
            'drame': [
                'drame', 'dramatique', 'émotion', 'émouvant', 'triste', 'larme',
                'pleur', 'mélancolie', 'souffrance', 'douleur', 'peine'
            ],
            'horreur': [
                'peur', 'effrayant', 'terrifiant', 'horreur', 'épouvante', 'angoisse',
                'cauchemar', 'monstre', 'zombie', 'fantôme', 'suspense'
            ],
            'science_fiction': [
                'science-fiction', 'sci-fi', 'futur', 'technologie', 'robot', 'alien',
                'espace', 'vaisseau', 'planète', 'temps', 'voyage temporel'
            ]
        }
    
    def _load_model(self) -> None:
        """Charge le modèle spaCy."""
        try:
            self.nlp = spacy.load(self.model_name)
            logger.info(f"Modèle spaCy '{self.model_name}' chargé avec succès")
        except OSError:
            logger.warning(f"Modèle '{self.model_name}' non trouvé. Tentative avec modèle de base...")
            try:
                self.nlp = spacy.load("fr_core_news_sm")
                logger.info("Modèle spaCy 'fr_core_news_sm' chargé")
            except OSError:
                logger.error("Aucun modèle français trouvé. Installez avec: python -m spacy download fr_core_news_md")
                raise
    
    def preprocess_text(self, text: str) -> str:
        """
        Préprocesse un texte pour l'analyse NLP.
        
        Args:
            text (str): Texte brut
            
        Returns:
            str: Texte préprocessé
        """
        if not text or not isinstance(text, str):
            return ""
        
        # Normalisation basique
        text = text.lower().strip()
        
        # Supprimer les caractères spéciaux en excès
        text = re.sub(r'[^\w\s\.,!?;:\-\'\"()]', ' ', text)
        
        # Normaliser les espaces
        text = re.sub(r'\s+', ' ', text)
        
        return text
    
    def extract_tokens(self, text: str) -> List[Dict[str, Any]]:
        """
        Extrait et analyse les tokens du texte.
        
        Args:
            text (str): Texte à analyser
            
        Returns:
            List[Dict[str, Any]]: Liste des tokens avec leurs propriétés
        """
        if not self.nlp:
            raise ValueError("Modèle NLP non chargé")
        
        doc = self.nlp(text)
        tokens = []
        
        for token in doc:
            if not token.is_space and not token.is_punct and len(token.text) > 2:
                token_info = {
                    'text': token.text,
                    'lemma': token.lemma_,
                    'pos': token.pos_,
                    'is_stop': token.is_stop,
                    'is_alpha': token.is_alpha
                }
                tokens.append(token_info)
        
        return tokens
    
    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        """
        Analyse le sentiment d'un texte.
        
        Args:
            text (str): Texte à analyser
            
        Returns:
            Dict[str, float]: Scores de sentiment
        """
        # VADER pour l'analyse de sentiment (adapté aux textes informels)
        scores = self.sentiment_analyzer.polarity_scores(text)
        
        # Conversion en format standardisé
        sentiment_result = {
            'positive': scores['pos'],
            'negative': scores['neg'],
            'neutral': scores['neu'],
            'compound': scores['compound']  # Score global [-1, 1]
        }
        
        return sentiment_result
    
    def extract_themes(self, text: str) -> Dict[str, float]:
        """
        Extrait les thèmes cinématographiques du texte.
        
        Args:
            text (str): Texte à analyser
            
        Returns:
            Dict[str, float]: Scores de thèmes [0, 1]
        """
        text_lower = text.lower()
        theme_scores = {}
        
        for theme, keywords in self.cinema_themes.items():
            # Compter les occurrences des mots-clés
            matches = sum(1 for keyword in keywords if keyword in text_lower)
            
            # Normaliser par la longueur du texte et le nombre de mots-clés
            text_words = len(text_lower.split())
            if text_words > 0:
                score = min(matches / (text_words / 100), 1.0)  # Cap à 1.0
            else:
                score = 0.0
            
            theme_scores[theme] = score
        
        return theme_scores
    
    def extract_entities(self, text: str) -> List[Dict[str, str]]:
        """
        Extrait les entités nommées du texte.
        
        Args:
            text (str): Texte à analyser
            
        Returns:
            List[Dict[str, str]]: Entités trouvées
        """
        if not self.nlp:
            raise ValueError("Modèle NLP non chargé")
        
        doc = self.nlp(text)
        entities = []
        
        for ent in doc.ents:
            entity_info = {
                'text': ent.text,
                'label': ent.label_,
                'description': spacy.explain(ent.label_) or ent.label_
            }
            entities.append(entity_info)
        
        return entities
    
    @lru_cache(maxsize=1000)
    def get_key_phrases(self, text: str, max_phrases: int = 10) -> List[str]:
        """
        Extrait les phrases clés du texte.
        
        Args:
            text (str): Texte à analyser
            max_phrases (int): Nombre maximum de phrases à retourner
            
        Returns:
            List[str]: Phrases clés
        """
        if not self.nlp:
            raise ValueError("Modèle NLP non chargé")
        
        doc = self.nlp(text)
        
        # Extraire les syntagmes nominaux
        noun_phrases = [chunk.text.strip() for chunk in doc.noun_chunks
                       if len(chunk.text.strip()) > 3 and not chunk.root.is_stop]
        
        # Déduplication et tri par longueur
        unique_phrases = list(set(noun_phrases))
        unique_phrases.sort(key=len, reverse=True)
        
        return unique_phrases[:max_phrases]
    
    def process_critique(self, text: str) -> Dict[str, Any]:
        """
        Traite complètement une critique de film.
        
        Args:
            text (str): Texte de la critique
            
        Returns:
            Dict[str, Any]: Résultats complets de l'analyse NLP
        """
        if not text:
            return self._empty_result()
        
        # Préprocessing
        cleaned_text = self.preprocess_text(text)
        
        if len(cleaned_text) < 10:
            return self._empty_result()
        
        try:
            # Analyses principales
            sentiment = self.analyze_sentiment(cleaned_text)
            themes = self.extract_themes(cleaned_text)
            entities = self.extract_entities(cleaned_text)
            key_phrases = self.get_key_phrases(cleaned_text)
            tokens = self.extract_tokens(cleaned_text)
            
            # Statistiques du texte
            word_count = len(cleaned_text.split())
            char_count = len(cleaned_text)
            
            result = {
                'text_stats': {
                    'original_length': len(text),
                    'cleaned_length': char_count,
                    'word_count': word_count
                },
                'sentiment': sentiment,
                'themes': themes,
                'entities': entities,
                'key_phrases': key_phrases,
                'tokens': tokens,
                'processed_text': cleaned_text
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Erreur lors du traitement NLP: {e}")
            return self._empty_result()
    
    def _empty_result(self) -> Dict[str, Any]:
        """Retourne un résultat vide en cas d'erreur."""
        return {
            'text_stats': {'original_length': 0, 'cleaned_length': 0, 'word_count': 0},
            'sentiment': {'positive': 0.0, 'negative': 0.0, 'neutral': 1.0, 'compound': 0.0},
            'themes': {theme: 0.0 for theme in self.cinema_themes.keys()},
            'entities': [],
            'key_phrases': [],
            'tokens': [],
            'processed_text': ""
        }
    
    def batch_process(self, texts: List[str], batch_size: int = 100) -> List[Dict[str, Any]]:
        """
        Traite une liste de textes par batch.
        
        Args:
            texts (List[str]): Liste des textes à traiter
            batch_size (int): Taille des batches
            
        Returns:
            List[Dict[str, Any]]: Résultats pour chaque texte
        """
        results = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            logger.info(f"Traitement du batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}")
            
            batch_results = [self.process_critique(text) for text in batch]
            results.extend(batch_results)
        
        return results


if __name__ == "__main__":
    # Test du processeur NLP
    logging.basicConfig(level=logging.INFO)
    
    processor = CritiqueNLPProcessor()
    
    # Texte de test
    test_text = """
    Fight Club est un film trop violent pour moi. Les scènes de bagarre sont 
    dérangeantes et la violence gratuite m'a vraiment déçu. Le message du film 
    est intéressant mais noyé dans cette brutalité inutile.
    """
    
    result = processor.process_critique(test_text)
    
    print("=== Résultats du traitement NLP ===")
    print(f"Sentiment: {result['sentiment']}")
    print(f"Thèmes: {result['themes']}")
    print(f"Phrases clés: {result['key_phrases']}")
    print(f"Entités: {result['entities']}")

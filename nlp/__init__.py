"""
Module NLP pour l'analyse et le traitement des critiques de films.
"""

from .processor import CritiqueNLPProcessor
from .embeddings import EmbeddingGenerator, create_embeddings_for_dataset

__all__ = ['CritiqueNLPProcessor', 'EmbeddingGenerator', 'create_embeddings_for_dataset']

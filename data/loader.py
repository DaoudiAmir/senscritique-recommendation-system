"""
Module de chargement et preprocessing des données de critiques SensCritique.
"""

import pandas as pd
import re
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class CritiqueDataLoader:
    """Classe pour charger et préprocesser les données de critiques."""
    
    def __init__(self):
        self.data: Optional[pd.DataFrame] = None
        self.processed_data: Optional[pd.DataFrame] = None
    
    def load_csv(self, file_path: str) -> pd.DataFrame:
        """
        Charge un fichier CSV de critiques.
        
        Args:
            file_path (str): Chemin vers le fichier CSV
            
        Returns:
            pd.DataFrame: DataFrame avec les critiques chargées
        """
        try:
            # Format attendu: id,url,note,date_creation,date_maj,user_id,contenu
            df = pd.read_csv(
                file_path,
                names=['id', 'url', 'rating', 'created_at', 'updated_at', 'user_id', 'content'],
                dtype={
                    'id': 'int64',
                    'url': 'str', 
                    'rating': 'int8',
                    'user_id': 'int64',
                    'content': 'str'
                },
                parse_dates=['created_at', 'updated_at']
            )
            
            # Extraire le nom du film à partir du chemin de fichier
            movie_name = self._extract_movie_name(file_path)
            df['movie'] = movie_name
            
            logger.info(f"Chargé {len(df)} critiques pour {movie_name}")
            return df
            
        except Exception as e:
            logger.error(f"Erreur lors du chargement du fichier {file_path}: {e}")
            raise
    
    def load_multiple_files(self, file_paths: List[str]) -> pd.DataFrame:
        """
        Charge plusieurs fichiers CSV et les combine.
        
        Args:
            file_paths (List[str]): Liste des chemins vers les fichiers CSV
            
        Returns:
            pd.DataFrame: DataFrame combiné avec toutes les critiques
        """
        dataframes = []
        
        for file_path in file_paths:
            df = self.load_csv(file_path)
            dataframes.append(df)
        
        combined_df = pd.concat(dataframes, ignore_index=True)
        self.data = combined_df
        
        logger.info(f"Chargé au total {len(combined_df)} critiques de {len(file_paths)} fichiers")
        return combined_df
    
    def clean_content(self, text: str) -> str:
        """
        Nettoie le contenu textuel d'une critique.
        
        Args:
            text (str): Texte brut de la critique
            
        Returns:
            str: Texte nettoyé
        """
        if pd.isna(text) or not isinstance(text, str):
            return ""
        
        # Supprimer les balises HTML/Markdown basiques
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)  # **bold**
        text = re.sub(r'\*(.*?)\*', r'\1', text)      # *italic*
        
        # Normaliser les espaces
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Supprimer les caractères de contrôle
        text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
        
        return text
    
    def preprocess_data(self, min_content_length: int = 50) -> pd.DataFrame:
        """
        Préprocesse les données chargées.
        
        Args:
            min_content_length (int): Longueur minimale du contenu pour garder la critique
            
        Returns:
            pd.DataFrame: DataFrame préprocessé
        """
        if self.data is None:
            raise ValueError("Aucune donnée chargée. Utilisez load_csv() ou load_multiple_files() d'abord.")
        
        df = self.data.copy()
        
        # Nettoyer le contenu
        logger.info("Nettoyage du contenu textuel...")
        df['cleaned_content'] = df['content'].apply(self.clean_content)
        
        # Filtrer les critiques trop courtes
        initial_count = len(df)
        df = df[df['cleaned_content'].str.len() >= min_content_length]
        logger.info(f"Filtré {initial_count - len(df)} critiques trop courtes (< {min_content_length} caractères)")
        
        # Supprimer les doublons basés sur le contenu
        initial_count = len(df)
        df = df.drop_duplicates(subset=['cleaned_content'], keep='first')
        logger.info(f"Supprimé {initial_count - len(df)} critiques dupliquées")
        
        # Calculer des statistiques de base
        df['content_length'] = df['cleaned_content'].str.len()
        df['word_count'] = df['cleaned_content'].str.split().str.len()
        
        # Trier par date de création
        df = df.sort_values('created_at').reset_index(drop=True)
        
        self.processed_data = df
        logger.info(f"Preprocessing terminé. {len(df)} critiques prêtes pour l'analyse NLP")
        
        return df
    
    def get_movie_stats(self) -> Dict[str, Any]:
        """
        Retourne des statistiques sur les données chargées.
        
        Returns:
            Dict[str, Any]: Statistiques des données
        """
        if self.processed_data is None:
            raise ValueError("Aucune donnée préprocessée disponible.")
        
        df = self.processed_data
        
        stats = {
            'total_critiques': len(df),
            'movies': df['movie'].unique().tolist(),
            'critiques_per_movie': df['movie'].value_counts().to_dict(),
            'avg_content_length': df['content_length'].mean(),
            'avg_word_count': df['word_count'].mean(),
            'rating_distribution': df['rating'].value_counts().sort_index().to_dict(),
            'date_range': {
                'earliest': df['created_at'].min().isoformat() if pd.notna(df['created_at'].min()) else None,
                'latest': df['created_at'].max().isoformat() if pd.notna(df['created_at'].max()) else None
            }
        }
        
        return stats
    
    def get_critiques_by_movie(self, movie_name: str) -> pd.DataFrame:
        """
        Retourne les critiques pour un film spécifique.
        
        Args:
            movie_name (str): Nom du film
            
        Returns:
            pd.DataFrame: Critiques du film demandé
        """
        if self.processed_data is None:
            raise ValueError("Aucune donnée préprocessée disponible.")
        
        return self.processed_data[self.processed_data['movie'] == movie_name].copy()
    
    def _extract_movie_name(self, file_path: str) -> str:
        """
        Extrait le nom du film à partir du nom de fichier.
        
        Args:
            file_path (str): Chemin vers le fichier
            
        Returns:
            str: Nom du film extrait
        """
        file_name = Path(file_path).stem
        
        # Mapping des noms de fichiers vers les noms de films
        movie_mapping = {
            'fight_club_critiques': 'Fight Club',
            'interstellar_critique': 'Interstellar'
        }
        
        return movie_mapping.get(file_name, file_name.replace('_', ' ').title())
    
    def save_processed_data(self, output_path: str) -> None:
        """
        Sauvegarde les données préprocessées.
        
        Args:
            output_path (str): Chemin de sortie pour le fichier
        """
        if self.processed_data is None:
            raise ValueError("Aucune donnée préprocessée disponible.")
        
        self.processed_data.to_csv(output_path, index=False)
        logger.info(f"Données sauvegardées dans {output_path}")


def load_senscritique_data(data_dir: str = "data/") -> CritiqueDataLoader:
    """
    Fonction utilitaire pour charger rapidement les données SensCritique.
    
    Args:
        data_dir (str): Répertoire contenant les fichiers CSV
        
    Returns:
        CritiqueDataLoader: Instance avec les données chargées et préprocessées
    """
    loader = CritiqueDataLoader()
    
    # Chercher les fichiers CSV dans le répertoire
    data_path = Path(data_dir)
    csv_files = list(data_path.glob("*.csv"))
    
    if not csv_files:
        raise FileNotFoundError(f"Aucun fichier CSV trouvé dans {data_dir}")
    
    # Charger et préprocesser
    csv_paths = [str(f) for f in csv_files]
    loader.load_multiple_files(csv_paths)
    loader.preprocess_data()
    
    return loader


if __name__ == "__main__":
    # Test de la fonctionnalité
    logging.basicConfig(level=logging.INFO)
    
    # Exemple d'utilisation
    try:
        loader = load_senscritique_data("../")
        stats = loader.get_movie_stats()
        
        print("=== Statistiques des données ===")
        for key, value in stats.items():
            print(f"{key}: {value}")
            
    except Exception as e:
        print(f"Erreur: {e}")

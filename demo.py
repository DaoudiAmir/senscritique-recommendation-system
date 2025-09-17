"""
Script de démonstration du système de recommandation SensCritique.
"""

import os
import sys
import logging
import pandas as pd
import time
from pathlib import Path

# Ajouter le répertoire parent au path pour les imports
sys.path.append(str(Path(__file__).parent))

from recommender.engine import RecommendationEngine
from data.loader import CritiqueDataLoader

# Configuration du logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def main():
    """Démonstration complète du système de recommandation."""
    
    print("=" * 60)
    print("🎬 DÉMONSTRATION SYSTÈME DE RECOMMANDATION SENSCRITIQUE")
    print("=" * 60)
    
    # Chemins vers les données
    data_dir = Path(__file__).parent.parent
    fight_club_file = data_dir / "fight_club_critiques.csv"
    interstellar_file = data_dir / "interstellar_critique.csv"
    
    # Vérifier que les fichiers existent
    available_files = []
    if fight_club_file.exists():
        available_files.append(str(fight_club_file))
        print(f"✅ Fichier Fight Club trouvé: {fight_club_file}")
    else:
        print(f"❌ Fichier Fight Club non trouvé: {fight_club_file}")
    
    if interstellar_file.exists():
        available_files.append(str(interstellar_file))
        print(f"✅ Fichier Interstellar trouvé: {interstellar_file}")
    else:
        print(f"❌ Fichier Interstellar non trouvé: {interstellar_file}")
    
    if not available_files:
        print("❌ Aucun fichier de données trouvé. Veuillez placer les fichiers CSV dans le répertoire parent.")
        return
    
    print(f"\n📁 Fichiers à traiter: {len(available_files)}")
    
    try:
        # 1. Initialisation du système
        print("\n" + "="*50)
        print("🔧 ÉTAPE 1: INITIALISATION DU SYSTÈME")
        print("="*50)
        
        start_time = time.time()
        engine = RecommendationEngine(cache_enabled=False)  # Désactiver le cache pour la démo
        
        # Charger les données
        if len(available_files) == 1:
            engine.load_data(available_files[0])
        else:
            # Charger plusieurs fichiers
            loader = CritiqueDataLoader()
            combined_df = loader.load_multiple_files(available_files)
            processed_df = loader.preprocess_data()
            engine.critiques_df = processed_df
            engine.data_loader = loader
        
        init_time = time.time() - start_time
        print(f"⏱️  Chargement des données terminé en {init_time:.2f}s")
        
        # 2. Préprocessement NLP
        print("\n" + "="*50)
        print("🧠 ÉTAPE 2: TRAITEMENT NLP ET EMBEDDINGS")
        print("="*50)
        
        start_time = time.time()
        engine.preprocess_critiques(force_recompute=True)
        preprocess_time = time.time() - start_time
        print(f"⏱️  Préprocessement terminé en {preprocess_time:.2f}s")
        
        # 3. Statistiques du système
        print("\n" + "="*50)
        print("📊 ÉTAPE 3: STATISTIQUES DU SYSTÈME")
        print("="*50)
        
        stats = engine.get_statistics()
        print(f"📈 Total critiques: {stats['total_critiques']}")
        print(f"🎬 Films disponibles: {', '.join(stats['movies'])}")
        print(f"📝 Critiques par film:")
        for movie, count in stats['critiques_per_movie'].items():
            print(f"   - {movie}: {count} critiques")
        print(f"🤖 Embeddings calculés: {'✅' if stats['embeddings_computed'] else '❌'}")
        print(f"🧠 Features NLP calculées: {'✅' if stats['nlp_features_computed'] else '❌'}")
        
        # 4. Tests de recommandations
        print("\n" + "="*50)
        print("🎯 ÉTAPE 4: TESTS DE RECOMMANDATIONS")
        print("="*50)
        
        # Prendre les 3 premières critiques comme exemples
        sample_critiques = engine.critiques_df.head(3)
        
        for idx, critique in sample_critiques.iterrows():
            critique_id = critique['id']
            movie = critique['movie']
            rating = critique['rating']
            content_preview = critique['cleaned_content'][:150] + "..."
            
            print(f"\n🔍 RECOMMANDATIONS POUR CRITIQUE #{critique_id}")
            print(f"   Film: {movie}")
            print(f"   Note: {rating}/10")
            print(f"   Extrait: \"{content_preview}\"")
            print("-" * 50)
            
            try:
                start_time = time.time()
                recommendations = engine.get_recommendations(
                    critique_id=critique_id,
                    num_recommendations=5,
                    same_movie_only=True
                )
                rec_time = time.time() - start_time
                
                if recommendations:
                    print(f"⏱️  {len(recommendations)} recommandations trouvées en {rec_time*1000:.1f}ms")
                    print()
                    
                    for i, rec in enumerate(recommendations, 1):
                        print(f"   {i}. 📊 Score: {rec.similarity_score:.3f}")
                        print(f"      👤 Utilisateur: {rec.user_id}")
                        print(f"      ⭐ Note: {rec.rating}/10")
                        print(f"      💬 Extrait: \"{rec.content[:100]}...\"")
                        
                        # Explication du score
                        main_component = max(rec.explanation.items(), key=lambda x: x[1])
                        print(f"      🔍 Raison principale: {main_component[0]} ({main_component[1]:.3f})")
                        print()
                else:
                    print("   ❌ Aucune recommandation trouvée")
                
            except Exception as e:
                print(f"   ❌ Erreur: {e}")
        
        # 5. Test des features NLP sur un exemple
        print("\n" + "="*50)
        print("🧠 ÉTAPE 5: ANALYSE NLP DÉTAILLÉE")
        print("="*50)
        
        first_critique = sample_critiques.iloc[0]
        critique_id = first_critique['id']
        
        details = engine.get_critique_details(critique_id)
        if details and 'nlp_features' in details:
            nlp_features = details['nlp_features']
            
            print(f"📝 Analyse NLP pour la critique #{critique_id}:")
            print(f"   📊 Statistiques du texte:")
            text_stats = nlp_features.get('text_stats', {})
            for key, value in text_stats.items():
                print(f"      - {key}: {value}")
            
            print(f"   😊 Analyse de sentiment:")
            sentiment = nlp_features.get('sentiment', {})
            for key, value in sentiment.items():
                print(f"      - {key}: {value:.3f}")
            
            print(f"   🎭 Thèmes détectés:")
            themes = nlp_features.get('themes', {})
            sorted_themes = sorted(themes.items(), key=lambda x: x[1], reverse=True)
            for theme, score in sorted_themes[:5]:  # Top 5 thèmes
                if score > 0:
                    print(f"      - {theme}: {score:.3f}")
            
            print(f"   🔑 Phrases clés:")
            key_phrases = nlp_features.get('key_phrases', [])
            for phrase in key_phrases[:5]:  # Top 5 phrases
                print(f"      - \"{phrase}\"")
        
        # 6. Performance finale
        print("\n" + "="*50)
        print("⚡ RÉSUMÉ PERFORMANCE")
        print("="*50)
        
        total_time = init_time + preprocess_time
        print(f"⏱️  Temps total d'initialisation: {total_time:.2f}s")
        print(f"📊 Critiques traitées: {stats['total_critiques']}")
        print(f"🚀 Vitesse de traitement: {stats['total_critiques']/total_time:.1f} critiques/seconde")
        
        print("\n" + "="*60)
        print("✅ DÉMONSTRATION TERMINÉE AVEC SUCCÈS!")
        print("🚀 Le système est prêt pour l'utilisation en production.")
        print("📖 Consultez le README.md pour plus d'informations.")
        print("="*60)
        
    except Exception as e:
        logger.error(f"Erreur durant la démonstration: {e}", exc_info=True)
        print(f"\n❌ ERREUR: {e}")
        print("Vérifiez que les fichiers de données sont présents et le format est correct.")


if __name__ == "__main__":
    main()

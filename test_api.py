"""
Script de test de l'API de recommandation.
"""

import requests
import json
import time
from typing import Dict, Any


class RecommendationAPITester:
    """Testeur pour l'API de recommandation."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialise le testeur d'API.
        
        Args:
            base_url (str): URL de base de l'API
        """
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
    
    def test_health(self) -> Dict[str, Any]:
        """Test de santé de l'API."""
        print("🏥 Test de santé de l'API...")
        try:
            response = self.session.get(f"{self.base_url}/health")
            response.raise_for_status()
            
            health_data = response.json()
            print(f"   Status: {health_data['status']}")
            print(f"   Version: {health_data['version']}")
            print(f"   Uptime: {health_data['uptime_seconds']:.1f}s")
            print(f"   System Ready: {health_data['system_ready']}")
            
            return health_data
            
        except Exception as e:
            print(f"   ❌ Erreur: {e}")
            return {}
    
    def initialize_system(self, data_path: str) -> bool:
        """
        Initialise le système avec des données.
        
        Args:
            data_path (str): Chemin vers les données
            
        Returns:
            bool: True si succès
        """
        print(f"🔧 Initialisation du système avec {data_path}...")
        try:
            response = self.session.post(
                f"{self.base_url}/initialize",
                params={
                    "data_path": data_path,
                    "force_recompute": True,
                    "cache_enabled": True
                }
            )
            response.raise_for_status()
            
            init_data = response.json()
            print(f"   ✅ {init_data['message']}")
            
            # Attendre que l'initialisation soit terminée
            print("   ⏳ Attente de la fin de l'initialisation...")
            max_wait = 300  # 5 minutes max
            waited = 0
            
            while waited < max_wait:
                time.sleep(5)
                waited += 5
                
                health = self.test_health()
                if health.get('system_ready'):
                    print(f"   ✅ Système initialisé en {waited}s")
                    return True
                
                print(f"   ⏳ Attente... ({waited}s/{max_wait}s)")
            
            print(f"   ⚠️ Timeout après {max_wait}s")
            return False
            
        except Exception as e:
            print(f"   ❌ Erreur: {e}")
            return False
    
    def test_statistics(self) -> Dict[str, Any]:
        """Test des statistiques système."""
        print("📊 Test des statistiques...")
        try:
            response = self.session.get(f"{self.base_url}/statistics")
            response.raise_for_status()
            
            stats = response.json()
            print(f"   Total critiques: {stats['total_critiques']}")
            print(f"   Films: {', '.join(stats['movies'])}")
            print(f"   Embeddings: {'✅' if stats['embeddings_computed'] else '❌'}")
            print(f"   NLP Features: {'✅' if stats['nlp_features_computed'] else '❌'}")
            
            return stats
            
        except Exception as e:
            print(f"   ❌ Erreur: {e}")
            return {}
    
    def test_critique_details(self, critique_id: int) -> Dict[str, Any]:
        """
        Test des détails d'une critique.
        
        Args:
            critique_id (int): ID de la critique
            
        Returns:
            Dict[str, Any]: Détails de la critique
        """
        print(f"📝 Test des détails de la critique {critique_id}...")
        try:
            response = self.session.get(f"{self.base_url}/critiques/{critique_id}")
            response.raise_for_status()
            
            critique = response.json()
            print(f"   Film: {critique['movie']}")
            print(f"   Note: {critique['rating']}/10")
            print(f"   Utilisateur: {critique['user_id']}")
            print(f"   Contenu: {critique['content'][:100]}...")
            
            return critique
            
        except Exception as e:
            print(f"   ❌ Erreur: {e}")
            return {}
    
    def test_recommendations(self, critique_id: int, limit: int = 5) -> Dict[str, Any]:
        """
        Test des recommandations.
        
        Args:
            critique_id (int): ID de la critique source
            limit (int): Nombre de recommandations
            
        Returns:
            Dict[str, Any]: Réponse de recommandation
        """
        print(f"🎯 Test des recommandations pour {critique_id}...")
        try:
            response = self.session.get(
                f"{self.base_url}/recommendations/{critique_id}",
                params={
                    "limit": limit,
                    "same_movie_only": True,
                    "min_similarity": 0.1
                }
            )
            response.raise_for_status()
            
            recs_data = response.json()
            print(f"   ⏱️ Temps de traitement: {recs_data['processing_time_ms']:.1f}ms")
            print(f"   📊 Recommandations trouvées: {recs_data['num_recommendations']}")
            
            for i, rec in enumerate(recs_data['recommendations'][:3], 1):
                print(f"   {i}. Score: {rec['similarity_score']:.3f}")
                print(f"      Note: {rec['rating']}/10")
                print(f"      Contenu: {rec['content'][:80]}...")
                
                # Composante principale
                main_component = max(rec['explanation'].items(), key=lambda x: x[1])
                print(f"      Raison: {main_component[0]} ({main_component[1]:.3f})")
                print()
            
            return recs_data
            
        except Exception as e:
            print(f"   ❌ Erreur: {e}")
            return {}
    
    def test_batch_recommendations(self, critique_ids: list) -> Dict[str, Any]:
        """
        Test des recommandations en batch.
        
        Args:
            critique_ids (list): Liste des IDs de critiques
            
        Returns:
            Dict[str, Any]: Réponse batch
        """
        print(f"📦 Test des recommandations en batch pour {len(critique_ids)} critiques...")
        try:
            payload = {
                "critique_ids": critique_ids,
                "num_recommendations": 3,
                "same_movie_only": True
            }
            
            response = self.session.post(
                f"{self.base_url}/recommendations/batch",
                json=payload
            )
            response.raise_for_status()
            
            batch_data = response.json()
            print(f"   ⏱️ Temps de traitement: {batch_data['processing_time_ms']:.1f}ms")
            print(f"   ✅ Critiques traitées: {batch_data['total_processed']}")
            print(f"   ❌ Erreurs: {len(batch_data['errors'])}")
            
            return batch_data
            
        except Exception as e:
            print(f"   ❌ Erreur: {e}")
            return {}
    
    def test_nlp_features(self, critique_id: int) -> Dict[str, Any]:
        """
        Test des features NLP.
        
        Args:
            critique_id (int): ID de la critique
            
        Returns:
            Dict[str, Any]: Features NLP
        """
        print(f"🧠 Test des features NLP pour {critique_id}...")
        try:
            response = self.session.get(f"{self.base_url}/critiques/{critique_id}/nlp")
            response.raise_for_status()
            
            nlp_data = response.json()
            
            print(f"   📊 Stats: {nlp_data['text_stats']}")
            print(f"   😊 Sentiment: {nlp_data['sentiment']['compound']:.3f}")
            
            # Top thèmes
            themes = nlp_data['themes']
            top_themes = sorted(themes.items(), key=lambda x: x[1], reverse=True)[:3]
            print(f"   🎭 Top thèmes: {top_themes}")
            
            return nlp_data
            
        except Exception as e:
            print(f"   ❌ Erreur: {e}")
            return {}
    
    def test_scoring_weights_update(self) -> bool:
        """Test de mise à jour des poids de scoring."""
        print("⚖️ Test de mise à jour des poids...")
        try:
            new_weights = {
                "semantic": 0.5,
                "sentiment": 0.2,
                "themes": 0.2,
                "genre": 0.05,
                "rating": 0.05
            }
            
            response = self.session.post(
                f"{self.base_url}/config/scoring-weights",
                json=new_weights
            )
            response.raise_for_status()
            
            result = response.json()
            print(f"   ✅ {result['message']}")
            print(f"   📊 Nouveaux poids: {result['current_weights']}")
            
            return True
            
        except Exception as e:
            print(f"   ❌ Erreur: {e}")
            return False
    
    def run_full_test_suite(self, data_path: str, critique_ids: list = None):
        """
        Lance une suite complète de tests.
        
        Args:
            data_path (str): Chemin vers les données
            critique_ids (list): IDs de critiques à tester
        """
        print("=" * 60)
        print("🧪 SUITE COMPLÈTE DE TESTS API")
        print("=" * 60)
        
        # 1. Test de santé initial
        health = self.test_health()
        if not health:
            print("❌ API non accessible, arrêt des tests")
            return
        
        # 2. Initialisation si nécessaire
        if not health.get('system_ready', False):
            if not self.initialize_system(data_path):
                print("❌ Échec d'initialisation, arrêt des tests")
                return
        
        # 3. Statistiques
        stats = self.test_statistics()
        if not stats:
            print("❌ Impossible d'obtenir les statistiques")
            return
        
        # 4. Obtenir des IDs de test si non fournis
        if not critique_ids:
            # Pour la démo, on peut utiliser des IDs factices
            # En production, ces IDs viendraient des vraies données
            critique_ids = [20761, 20762, 20763]  # IDs d'exemple
        
        # 5. Tests de critiques individuelles
        print("\n" + "="*40)
        print("📝 TESTS DE CRITIQUES INDIVIDUELLES")
        print("="*40)
        
        valid_critique_ids = []
        for critique_id in critique_ids[:3]:  # Tester seulement les 3 premiers
            details = self.test_critique_details(critique_id)
            if details:
                valid_critique_ids.append(critique_id)
                self.test_nlp_features(critique_id)
                print()
        
        # 6. Tests de recommandations
        print("\n" + "="*40)
        print("🎯 TESTS DE RECOMMANDATIONS")
        print("="*40)
        
        for critique_id in valid_critique_ids:
            self.test_recommendations(critique_id)
        
        # 7. Test batch si plusieurs critiques valides
        if len(valid_critique_ids) > 1:
            print("\n" + "="*40)
            print("📦 TEST RECOMMANDATIONS BATCH")
            print("="*40)
            self.test_batch_recommendations(valid_critique_ids)
        
        # 8. Test de configuration
        print("\n" + "="*40)
        print("⚖️ TEST DE CONFIGURATION")
        print("="*40)
        self.test_scoring_weights_update()
        
        # 9. Test de santé final
        print("\n" + "="*40)
        print("🏥 VÉRIFICATION FINALE")
        print("="*40)
        final_health = self.test_health()
        
        print("\n" + "="*60)
        if final_health.get('system_ready'):
            print("✅ TOUS LES TESTS TERMINÉS AVEC SUCCÈS!")
        else:
            print("⚠️  Tests terminés avec des problèmes")
        print("="*60)


def main():
    """Point d'entrée principal pour les tests."""
    import sys
    from pathlib import Path
    
    # Configuration
    api_url = "http://localhost:8000"
    
    # Chemin vers les données (adapter selon votre configuration)
    data_path = str(Path(__file__).parent.parent)
    
    # Créer le testeur
    tester = RecommendationAPITester(api_url)
    
    # IDs de test (vous devrez les adapter selon vos données)
    test_critique_ids = [20761, 20762, 20763]
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "health":
            tester.test_health()
        elif sys.argv[1] == "init":
            tester.initialize_system(data_path)
        elif sys.argv[1] == "stats":
            tester.test_statistics()
        else:
            print("Usage: python test_api.py [health|init|stats]")
    else:
        # Lancer la suite complète
        tester.run_full_test_suite(data_path, test_critique_ids)


if __name__ == "__main__":
    main()

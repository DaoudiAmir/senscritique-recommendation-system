#!/usr/bin/env python3
"""
Script de démarrage rapide pour le système de recommandation SensCritique.
"""

import argparse
import os
import sys
import subprocess
from pathlib import Path


def check_requirements():
    """Vérifie que tous les prérequis sont installés."""
    print("🔍 Vérification des prérequis...")
    
    # Vérifier Python
    if sys.version_info < (3, 9):
        print("❌ Python 3.9+ requis")
        return False
    print("✅ Python version OK")
    
    # Vérifier les fichiers de données
    data_dir = Path(__file__).parent.parent
    data_files = list(data_dir.glob("*.csv"))
    
    if not data_files:
        print("❌ Aucun fichier CSV trouvé dans le répertoire parent")
        print(f"   Recherché dans: {data_dir}")
        print("   Placez les fichiers fight_club_critiques.csv et/ou interstellar_critique.csv")
        return False
    
    print(f"✅ {len(data_files)} fichier(s) de données trouvé(s)")
    for file in data_files:
        print(f"   - {file.name}")
    
    return True


def install_dependencies():
    """Installe les dépendances Python."""
    print("📦 Installation des dépendances...")
    
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                      check=True, capture_output=True)
        print("✅ Dépendances installées")
        
        # Télécharger le modèle spaCy
        print("🧠 Téléchargement du modèle spaCy français...")
        subprocess.run([sys.executable, "-m", "spacy", "download", "fr_core_news_md"], 
                      check=True, capture_output=True)
        print("✅ Modèle spaCy installé")
        
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Erreur lors de l'installation: {e}")
        return False


def run_demo():
    """Lance la démonstration."""
    print("🎬 Lancement de la démonstration...")
    try:
        subprocess.run([sys.executable, "demo.py"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Erreur lors de la démonstration: {e}")
        return False
    return True


def start_api():
    """Démarre l'API FastAPI."""
    print("🚀 Démarrage de l'API...")
    print("   API disponible sur: http://localhost:8000")
    print("   Documentation: http://localhost:8000/docs")
    print("   Appuyez sur Ctrl+C pour arrêter")
    
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "app.main:app", 
            "--host", "0.0.0.0", 
            "--port", "8000", 
            "--reload"
        ])
    except KeyboardInterrupt:
        print("\n👋 API arrêtée")


def start_docker():
    """Démarre avec Docker Compose."""
    print("🐳 Démarrage avec Docker...")
    
    try:
        subprocess.run(["docker-compose", "up", "--build"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Erreur Docker: {e}")
        return False
    except FileNotFoundError:
        print("❌ Docker Compose non trouvé. Installez Docker Desktop.")
        return False
    
    return True


def main():
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser(
        description="🎬 Système de Recommandation SensCritique",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples d'utilisation:
  python start.py install    # Installer les dépendances
  python start.py demo       # Lancer la démonstration  
  python start.py api        # Démarrer l'API
  python start.py docker     # Démarrer avec Docker
  python start.py all        # Installation + démonstration + API
        """
    )
    
    parser.add_argument(
        "command",
        choices=["check", "install", "demo", "api", "docker", "all"],
        help="Commande à exécuter"
    )
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("🎬 SYSTÈME DE RECOMMANDATION SENSCRITIQUE")
    print("=" * 60)
    
    # Vérifications de base
    if not check_requirements():
        print("\n❌ Prérequis non satisfaits. Résolvez les problèmes ci-dessus.")
        return 1
    
    success = True
    
    if args.command in ["check"]:
        print("\n✅ Tous les prérequis sont OK!")
        
    elif args.command in ["install", "all"]:
        success = install_dependencies()
        
    if args.command in ["demo", "all"] and success:
        success = run_demo()
        
    if args.command in ["api", "all"] and success:
        start_api()
        
    elif args.command == "docker":
        start_docker()
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())

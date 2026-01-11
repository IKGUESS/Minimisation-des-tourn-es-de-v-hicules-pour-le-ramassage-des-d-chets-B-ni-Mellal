#!/usr/bin/env python3
"""
Script principal VRP Béni Mellal
Lancement : python run_vrp.py
"""

import os
import sys

def main():
    print("=" * 60)
    print("PROJET VRP - RAMASSAGE DÉCHETS BÉNI MELLAL")
    print("=" * 60)
    
    print("\n📂 Fichiers disponibles :")
    
    # Vérifier les fichiers Python
    python_files = [
        ("src/VRP.py", "Algorithme principal VRP"),
        ("src/vrp-aid.py", "Fonctions auxiliaires"),
        ("src/vrp_ram.py", "Version adaptée Ramadan")
    ]
    
    for file, description in python_files:
        if os.path.exists(file):
            print(f"  ✅ {file} - {description}")
        else:
            print(f"  ❌ {file} - {description}")
    
    print("\n🚀 Pour exécuter :")
    print("  python src/VRP.py")
    print("  python src/vrp-aid.py")
    print("  python src/vrp_ram.py")
    
    print("\n📊 Données :")
    if os.path.exists("data/"):
        print("  ✅ Dossier data/ présent")
    else:
        print("  ❌ Dossier data/ manquant")

if __name__ == "__main__":
    main()

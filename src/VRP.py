import tkinter as tk
from tkinter import filedialog, messagebox
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from PIL import Image, UnidentifiedImageError
from io import BytesIO
import requests
import folium
import os
import webbrowser
from datetime import datetime

class VRPSolutionApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Optimisation Tournées Béni Mellal - V3.0")
        self.root.geometry("800x600")
        
        # Configuration
        self.api_key = "AIzaSyYourKeyHere"  # Remplacez par votre clé API
        self.beni_mellal_map_path = "carte_beni_mellal.png"  # Image de fond
        self.map_extent = [-6.42, -6.30, 32.30, 32.40]  # [xmin, xmax, ymin, ymax]
        self.vehicle_colors = ['red', 'blue', 'green', 'purple', 'orange', 
                              'cyan', 'magenta', 'yellow', 'brown', 'pink',
                              'gray', 'olive', 'navy', 'teal', 'maroon', 'lime']
        
        self.create_ui()
        self.setup_map_background()
        
    def create_ui(self):
        # Frame principal
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(expand=True, fill=tk.BOTH)
        
        # Header
        header = tk.Frame(main_frame)
        header.pack(fill=tk.X, pady=(0, 20))
        
        tk.Label(header, text="OPTIMISATION TOURNÉES BENI MELLAL", 
                font=("Helvetica", 16, "bold")).pack(side=tk.LEFT)
        
        # Sélection de fichier
        file_frame = tk.Frame(main_frame)
        file_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(file_frame, text="Sélectionner Fichier Excel", 
                 command=self.load_file, bg="#4CAF50", fg="white").pack(side=tk.LEFT)
        
        self.file_label = tk.Label(file_frame, text="Aucun fichier sélectionné", anchor=tk.W)
        self.file_label.pack(side=tk.LEFT, padx=10, expand=True, fill=tk.X)
        
        # Boutons d'action
        btn_frame = tk.Frame(main_frame)
        btn_frame.pack(pady=20)
        
        self.process_btn = tk.Button(btn_frame, text="Traiter les Données", state=tk.DISABLED,
                                   command=self.process_data, bg="#2196F3", fg="white")
        self.process_btn.pack(side=tk.LEFT, padx=10)
        
        self.map_btn = tk.Button(btn_frame, text="Voir Carte Interactive", state=tk.DISABLED,
                                command=self.view_interactive_map, bg="#FF9800", fg="white")
        self.map_btn.pack(side=tk.LEFT, padx=10)
        
        self.report_btn = tk.Button(btn_frame, text="Générer Rapport", state=tk.DISABLED,
                                   command=self.generate_report, bg="#9C27B0", fg="white")
        self.report_btn.pack(side=tk.LEFT, padx=10)
        
        # Bouton spécial pour la vue avec fond de carte
        self.map_bg_btn = tk.Button(btn_frame, text="Vue avec Fond de Carte", state=tk.DISABLED,
                                   command=self.show_map_background_view, bg="#607D8B", fg="white")
        self.map_bg_btn.pack(side=tk.LEFT, padx=10)
        
        # Barre de statut
        self.status_var = tk.StringVar()
        self.status_var.set("Prêt")
        tk.Label(main_frame, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, 
                anchor=tk.W).pack(fill=tk.X, pady=(20, 0))
    
    def setup_map_background(self):
        """Charge l'image de fond de carte pour Béni Mellal"""
        try:
            # Essaye de charger depuis le fichier local
            self.beni_mellal_img = plt.imread(self.beni_mellal_map_path)
            self.has_map_bg = True
        except:
            try:
                # Téléchargement depuis une URL (remplacer par votre URL)
                response = requests.get("https://example.com/carte_beni_mellal.png")
                self.beni_mellal_img = plt.imread(BytesIO(response.content))
                self.has_map_bg = True
            except:
                self.has_map_bg = False
                print("Avertissement: Fond de carte non disponible")
    
    def load_file(self):
        file_path = filedialog.askopenfilename(
            title="Sélectionner fichier de données",
            filetypes=[("Excel Files", "*.xlsx *.xls")]
        )
        
        if file_path:
            self.file_path = file_path
            self.file_label.config(text=os.path.basename(file_path))
            self.process_btn.config(state=tk.NORMAL)
            self.status_var.set("Fichier chargé - Prêt à traiter")
    
    def process_data(self):
        try:
            self.status_var.set("Traitement en cours...")
            self.root.update()
            
            # Chargement et validation
            self.load_and_validate_data()
            
            # Calcul des itinéraires
            self.calculate_routes()
            
            # Préparation des visualisations
            self.prepare_visualizations()
            
            self.status_var.set("Traitement terminé avec succès")
            self.map_btn.config(state=tk.NORMAL)
            self.report_btn.config(state=tk.NORMAL)
            self.map_bg_btn.config(state=tk.NORMAL)
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur de traitement: {str(e)}")
            self.status_var.set("Erreur lors du traitement")
    
    def load_and_validate_data(self):
        """Charge et valide les données Excel"""
        self.df = pd.read_excel(self.file_path, engine='openpyxl')
        
        # Validation des colonnes
        required_cols = ['X', 'Y', 'Capacite']
        for col in required_cols:
            if col not in self.df.columns:
                raise ValueError(f"Colonne requise manquante: {col}")
        
        # Conversion des coordonnées
        self.df['X'] = pd.to_numeric(self.df['X'])
        self.df['Y'] = pd.to_numeric(self.df['Y'])
        
        # Vérification des plages de coordonnées
        if (self.df['X'].min() < self.map_extent[0] or self.df['X'].max() > self.map_extent[1] or
            self.df['Y'].min() < self.map_extent[2] or self.df['Y'].max() > self.map_extent[3]):
            print("Avertissement: Certains points sont en dehors de la zone de la carte")
    
    def calculate_routes(self):
        """Calcule les itinéraires optimisés"""
        coords = self.df[['X', 'Y']].values
        capacities = self.df['Capacite'].values
        num_vehicles = 16
        vehicle_cap = 13050
        
        self.routes = []
        visited = [False] * len(self.df)
        visited[0] = True  # Dépôt
        
        for v in range(num_vehicles):
            route = [0]  # Dépôt
            current_cap = 0
            
            while True:
                last = route[-1]
                nearest = None
                min_dist = float('inf')
                
                # Trouver le plus proche voisin
                for n in range(len(self.df)):
                    if not visited[n] and n != last:
                        dist = np.linalg.norm(coords[last] - coords[n])
                        if dist < min_dist and current_cap + capacities[n] <= vehicle_cap:
                            min_dist = dist
                            nearest = n
                
                if nearest is not None:
                    route.append(nearest)
                    visited[nearest] = True
                    current_cap += capacities[nearest]
                else:
                    break
            
            # Ajouter site de décharge et retour au dépôt
            route.append(len(self.df)-1)
            route.append(0)
            
            # Calcul distance totale
            distance = sum(np.linalg.norm(coords[route[i]]-coords[route[i+1]]) 
                         for i in range(len(route)-1))
            
            self.routes.append({
                'nodes': route,
                'distance': distance,
                'capacity': current_cap,
                'color': self.vehicle_colors[v]
            })
    
    def prepare_visualizations(self):
        """Prépare toutes les visualisations"""
        # Carte interactive Folium
        self.prepare_folium_map()
        
        # Rapport PDF
        self.prepare_pdf_report()
    
    def prepare_folium_map(self):
        """Prépare la carte interactive Folium"""
        try:
            m = folium.Map(
                location=[self.df['Y'].mean(), self.df['X'].mean()],
                zoom_start=14,
                tiles='OpenStreetMap'
            )
            
            # Ajout des marqueurs
            for idx, row in self.df.iterrows():
                icon = 'home' if idx == 0 else ('trash' if idx == len(self.df)-1 else 'info-sign')
                color = 'green' if idx == 0 else ('red' if idx == len(self.df)-1 else 'blue')
                
                folium.Marker(
                    [row['Y'], row['X']],
                    popup=f"Point {idx}",
                    icon=folium.Icon(color=color, icon=icon)
                ).add_to(m)
            
            # Ajout des itinéraires
            for route in self.routes:
                coords = self.df.iloc[route['nodes']][['Y', 'X']].values.tolist()
                folium.PolyLine(
                    coords,
                    color=route['color'],
                    weight=4,
                    opacity=0.7,
                    popup=f"Distance: {route['distance']:.2f} km"
                ).add_to(m)
            
            # Sauvegarde
            self.folium_map_path = os.path.abspath("beni_mellal_routes.html")
            m.save(self.folium_map_path)
            
        except Exception as e:
            print(f"Erreur création carte Folium: {str(e)}")
            self.folium_map_path = None
    
    def prepare_pdf_report(self):
        """Génère le rapport PDF"""
        try:
            self.pdf_path = os.path.abspath("rapport_tournees.pdf")
            
            with PdfPages(self.pdf_path) as pdf:
                # Page de titre
                self.add_title_page(pdf)
                
                # Vue d'ensemble
                self.add_overview_page(pdf)
                
                # Détails par véhicule
                for route in self.routes:
                    self.add_vehicle_page(pdf, route)
                
                # Page de synthèse
                self.add_summary_page(pdf)
            
        except Exception as e:
            print(f"Erreur génération PDF: {str(e)}")
            self.pdf_path = None
    
    def add_title_page(self, pdf):
        plt.figure(figsize=(11, 8.5))
        plt.text(0.5, 0.7, "Rapport d'Optimisation des Tournées", 
                ha='center', va='center', fontsize=20, fontweight='bold')
        plt.text(0.5, 0.6, "Béni Mellal", ha='center', va='center', fontsize=16)
        plt.text(0.5, 0.5, f"Généré le {datetime.now().strftime('%d/%m/%Y %H:%M')}", 
                ha='center', va='center', fontsize=12)
        plt.axis('off')
        pdf.savefig()
        plt.close()
    
    def add_overview_page(self, pdf):
        plt.figure(figsize=(11, 8.5))
        
        if self.has_map_bg:
            plt.imshow(self.beni_mellal_img, extent=self.map_extent, aspect='auto', alpha=0.7)
        
        # Tous les points
        plt.scatter(self.df['X'], self.df['Y'], c='blue', s=30, label='Points de collecte')
        
        # Points spéciaux
        plt.scatter(self.df.iloc[0]['X'], self.df.iloc[0]['Y'], 
                  c='green', marker='s', s=100, label='Dépôt')
        plt.scatter(self.df.iloc[-1]['X'], self.df.iloc[-1]['Y'], 
                  c='red', marker='s', s=100, label='Site de décharge')
        
        # Itinéraires
        for route in self.routes:
            coords = self.df.iloc[route['nodes']][['X', 'Y']].values
            plt.plot(coords[:,0], coords[:,1], color=route['color'], 
                    label=f'Véhicule {self.routes.index(route)+1}')
        
        plt.title("Vue d'ensemble des itinéraires", fontweight='bold')
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.grid(True, alpha=0.3)
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.tight_layout()
        pdf.savefig()
        plt.close()
    
    def add_vehicle_page(self, pdf, route):
        plt.figure(figsize=(11, 8.5))
        
        if self.has_map_bg:
            plt.imshow(self.beni_mellal_img, extent=self.map_extent, aspect='auto', alpha=0.7)
        
        # Itinéraire
        coords = self.df.iloc[route['nodes']][['X', 'Y']].values
        plt.plot(coords[:,0], coords[:,1], color=route['color'], 
                marker='o', markersize=5, linewidth=2,
                label=f'Itinéraire véhicule {self.routes.index(route)+1}')
        
        # Points spéciaux
        plt.scatter(self.df.iloc[0]['X'], self.df.iloc[0]['Y'], 
                  c='green', marker='s', s=100, label='Dépôt')
        plt.scatter(self.df.iloc[-1]['X'], self.df.iloc[-1]['Y'], 
                  c='red', marker='s', s=100, label='Site de décharge')
        
        # Infos
        distance_km = route['distance'] * 100
        time_h = distance_km / 40 + len(route['nodes']) * 1.25 / 60
        fuel = distance_km * 0.8
        cost = fuel * 11
        
        info_text = (f"Véhicule {self.routes.index(route)+1}\n"
                    f"Distance: {distance_km:.2f} km\n"
                    f"Temps estimé: {time_h:.2f} h\n"
                    f"Capacité utilisée: {route['capacity']} kg\n"
                    f"Carburant: {fuel:.2f} L\n"
                    f"Coût: {cost:.2f} DH")
        
        plt.text(0.02, 0.98, info_text, transform=plt.gca().transAxes,
                va='top', bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
        
        plt.title(f"Itinéraire détaillé - Véhicule {self.routes.index(route)+1}", fontweight='bold')
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.tight_layout()
        pdf.savefig()
        plt.close()
    
    def add_summary_page(self, pdf):
        plt.figure(figsize=(11, 8.5))
        plt.axis('off')
        
        # Données du tableau
        table_data = []
        for route in self.routes:
            distance_km = route['distance'] * 100
            time_h = distance_km / 40 + len(route['nodes']) * 1.25 / 60
            fuel = distance_km * 0.8
            cost = fuel * 11
            
            table_data.append([
                f"Véhicule {self.routes.index(route)+1}",
                f"{distance_km:.2f} km",
                f"{time_h:.2f} h",
                f"{route['capacity']} kg",
                f"{fuel:.2f} L",
                f"{cost:.2f} DH"
            ])
        
        # Création du tableau
        plt.table(cellText=table_data,
                 colLabels=["Véhicule", "Distance", "Temps", "Capacité", "Carburant", "Coût"],
                 loc='center',
                 cellLoc='center',
                 colWidths=[0.15]*6)
        
        plt.title("Synthèse des tournées", y=0.9, fontweight='bold')
        pdf.savefig()
        plt.close()
    
    def show_map_background_view(self):
        """Affiche la visualisation avec fond de carte"""
        if not hasattr(self, 'routes'):
            messagebox.showerror("Erreur", "Veuillez d'abord traiter les données")
            return
        
        plt.figure(figsize=(12, 10))
        
        # Afficher le fond de carte si disponible
        if self.has_map_bg:
            plt.imshow(self.beni_mellal_img, extent=self.map_extent, aspect='auto', alpha=0.7)
            plt.title("Itinéraires sur Béni Mellal", fontweight='bold')
        else:
            plt.title("Itinéraires - Fond de carte non disponible", fontweight='bold')
        
        # Tous les points
        plt.scatter(self.df['X'], self.df['Y'], c='blue', s=50, label='Points de collecte')
        
        # Points spéciaux
        plt.scatter(self.df.iloc[0]['X'], self.df.iloc[0]['Y'], 
                  c='green', marker='s', s=150, label='Dépôt')
        plt.scatter(self.df.iloc[-1]['X'], self.df.iloc[-1]['Y'], 
                  c='red', marker='s', s=150, label='Site de décharge')
        
        # Itinéraires
        for route in self.routes:
            coords = self.df.iloc[route['nodes']][['X', 'Y']].values
            plt.plot(coords[:,0], coords[:,1], color=route['color'], linewidth=2,
                    label=f'Véhicule {self.routes.index(route)+1}')
        
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.grid(True, alpha=0.3)
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.tight_layout()
        plt.show()
    
    def view_interactive_map(self):
        if hasattr(self, 'folium_map_path') and self.folium_map_path:
            webbrowser.open(f"file://{self.folium_map_path}")
        else:
            messagebox.showerror("Erreur", "La carte interactive n'est pas disponible")
    
    def generate_report(self):
        if hasattr(self, 'pdf_path') and self.pdf_path:
            try:
                webbrowser.open(self.pdf_path)
            except:
                messagebox.showinfo("Rapport généré", f"Le rapport a été sauvegardé à:\n{self.pdf_path}")
        else:
            messagebox.showerror("Erreur", "Le rapport n'a pas pu être généré")
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = VRPSolutionApp()
    app.run()
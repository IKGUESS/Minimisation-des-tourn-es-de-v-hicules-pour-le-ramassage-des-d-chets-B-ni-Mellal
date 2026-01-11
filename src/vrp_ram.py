from tkinter import messagebox
from tkinter.ttk import Progressbar
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import folium
import os
import tkinter as tk
from tkinter import filedialog

def generate_solution(file_path):
    # Lecture des données et ajustement Ramadan (+30%)
    df = pd.read_excel(file_path, engine='openpyxl')
    df['Capacite'] = df['Capacite'] * 1.3  # Augmentation de 30% pour Ramadan
    
    # Paramètres spécifiques Ramadan
    num_nodes = len(df)
    num_vehicles = 16
    depot_node = 0
    discharge_site = num_nodes - 1
    vehicle_capacity = 12800  # 12.8 tonnes au lieu de 13.5 pour Ramadan
    vehicle_speed = 40  # km/h
    fuel_price = 11  # DH/l
    fuel_consumption = 0.06  # l/km
    time_discharge = 7.5 / 60  # en heures
    time_lost = 1.25 / 60  # en heures

    # Algorithme optimisé pour 2 tours max par véhicule
    def generate_tours(coordinates):
        unvisited = set(range(1, num_nodes-1))  # Exclut dépôt et site de décharge
        tours = [[] for _ in range(num_vehicles)]
        capacities = [0] * num_vehicles
        current_vehicles = list(range(num_vehicles))
        
        while unvisited and current_vehicles:
            for v in current_vehicles[:]:
                if not unvisited:
                    break
                    
                # Premier tour du véhicule
                if not tours[v]:
                    current_node = depot_node
                    tour = [depot_node]
                    capacity = 0
                # Deuxième tour du véhicule
                else:
                    if len(tours[v]) >= 2:  # Déjà 2 tours
                        current_vehicles.remove(v)
                        continue
                    current_node = depot_node
                    tour = [depot_node]
                    capacity = 0

                # Construction du tour
                while unvisited and capacity < vehicle_capacity:
                    nearest = None
                    min_dist = float('inf')
                    
                    for node in unvisited:
                        dist = np.linalg.norm(coordinates[current_node] - coordinates[node])
                        if dist < min_dist and (capacity + df['Capacite'][node]) <= vehicle_capacity:
                            min_dist = dist
                            nearest = node
                    
                    if nearest:
                        tour.append(nearest)
                        capacity += df['Capacite'][nearest]
                        unvisited.remove(nearest)
                        current_node = nearest
                    else:
                        break

                # Ajout du site de décharge et retour au dépôt
                if len(tour) > 1:  # Si le tour contient des points de collecte
                    tour += [discharge_site, depot_node]
                    tours[v].append((tour, capacity))
                    capacities[v] += capacity
                else:
                    current_vehicles.remove(v)

        return tours, capacities

    # Optimisation 2-opt
    def two_opt(route, coords):
        best = route
        improved = True
        while improved:
            improved = False
            for i in range(1, len(route)-2):
                for j in range(i+1, len(route)-1):
                    if j-i == 1: continue
                    new_route = route[:i] + route[i:j][::-1] + route[j:]
                    if calculate_distance(new_route, coords) < calculate_distance(best, coords):
                        best = new_route
                        improved = True
            route = best
        return best, calculate_distance(best, coords)

    def calculate_distance(route, coords):
        return sum(np.linalg.norm(coords[route[i]]-coords[route[i+1]]) for i in range(len(route)-1))

    # Génération des tours
    coords = df[['X', 'Y']].values
    tours, capacities = generate_tours(coords)
    
    # Optimisation des tours avec 2-opt
    optimized_solution = []
    total_distances = []
    
    for vehicle_tours in tours:
        optimized_vehicle = []
        total_dist = 0
        for tour, cap in vehicle_tours:
            opt_tour, dist = two_opt(tour, coords)
            optimized_vehicle.append((opt_tour, dist, cap))
            total_dist += dist
        optimized_solution.append(optimized_vehicle)
        total_distances.append(total_dist)

    # Visualisation
    plt.figure(figsize=(12, 10))
    colors = plt.cm.tab20.colors
    
    for v_idx, vehicle_tours in enumerate(optimized_solution):
        for t_idx, (tour, dist, cap) in enumerate(vehicle_tours):
            route_coords = coords[tour]
            plt.plot(route_coords[:,0], route_coords[:,1], 
                    marker='o', color=colors[v_idx], 
                    label=f'Véh {v_idx+1}-Tour {t_idx+1}' if t_idx==0 else "")
    
    # Marquer dépôt et décharge
    plt.scatter(coords[depot_node][0], coords[depot_node][1], 
                marker='s', s=200, c='gold', label='Dépôt')
    plt.scatter(coords[discharge_site][0], coords[discharge_site][1], 
                marker='X', s=200, c='red', label='Décharge')
    
    plt.title("Optimisation Ramadan - 2 tours max par véhicule (12.8t)", fontsize=16)
    plt.xlabel("Coordonnée X")
    plt.ylabel("Coordonnée Y")
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.grid(True)
    plt.tight_layout()
    plt.show()

    # Génération du rapport PDF
    with PdfPages(r'C:\Users\ikram\Desktop\vrp\VRP_Ramadan_2tours.pdf') as pdf:
        # Page de couverture
        plt.figure(figsize=(11, 8.5))
        plt.text(0.5, 0.7, "OPTIMISATION RAMADAN", fontsize=24, ha='center', fontweight='bold')
        plt.text(0.5, 0.6, "2 tours max par véhicule (12.8 tonnes)", fontsize=18, ha='center')
        plt.text(0.5, 0.5, "Ramassage des déchets - Béni Mellal", fontsize=16, ha='center')
        plt.text(0.1, 0.3, f"Nombre de véhicules: {num_vehicles}", fontsize=12)
        plt.text(0.1, 0.25, f"Capacité max par tour: {vehicle_capacity} kg", fontsize=12)
        plt.text(0.1, 0.2, f"Total points: {num_nodes-2}", fontsize=12)
        plt.axis('off')
        pdf.savefig()
        plt.close()

        # Tableau récapitulatif
        fig, ax = plt.subplots(figsize=(12, 8))
        ax.axis('off')
        
        data = []
        for v_idx, (vehicle_tours, total_dist) in enumerate(zip(optimized_solution, total_distances)):
            nb_tours = len(vehicle_tours)
            total_cap = sum(cap for _, _, cap in vehicle_tours)
            avg_cap = total_cap / nb_tours if nb_tours > 0 else 0
            fuel_cost = total_dist * fuel_consumption * fuel_price
            
            data.append([
                f"Véhicule {v_idx+1}",
                nb_tours,
                f"{total_dist:.2f} km",
                f"{total_cap:.2f} kg",
                f"{avg_cap:.2f} kg",
                f"{fuel_cost:.2f} DH"
            ])
        
        columns = ["Véhicule", "Nb tours", "Distance totale", "Capacité totale", "Moyenne/tour", "Coût carburant"]
        table = ax.table(cellText=data, colLabels=columns, loc='center', cellLoc='center')
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1.2, 1.2)
        plt.title("Récapitulatif par véhicule", pad=20)
        pdf.savefig()
        plt.close()

    # Carte interactive Folium
    m = folium.Map(location=[df['Y'].mean(), df['X'].mean()], zoom_start=13)
    
    # Ajout des marqueurs
    for idx, row in df.iterrows():
        popup = f"ID: {row['ID']}<br>Capacité: {row['Capacite']:.2f} kg"
        if idx == depot_node:
            folium.Marker([row['Y'], row['X']], popup=popup, 
                         icon=folium.Icon(color='green', icon='home')).add_to(m)
        elif idx == discharge_site:
            folium.Marker([row['Y'], row['X']], popup=popup,
                         icon=folium.Icon(color='red', icon='trash')).add_to(m)
        else:
            folium.Marker([row['Y'], row['X']], popup=popup,
                         icon=folium.Icon(color='blue', icon='info-sign')).add_to(m)
    
    # Ajout des itinéraires
    colors = ['red', 'blue', 'green', 'purple', 'orange', 'darkred', 
             'lightred', 'beige', 'darkblue', 'darkgreen', 'cadetblue', 
             'darkpurple', 'pink', 'lightblue', 'lightgreen', 'gray']
    
    for v_idx, vehicle_tours in enumerate(optimized_solution):
        for t_idx, (tour, _, _) in enumerate(vehicle_tours):
            points = coords[tour]
            folium.PolyLine(
                [ [p[1], p[0]] for p in points ],  # Folium utilise [lat, lon]
                color=colors[v_idx],
                weight=2.5,
                opacity=1,
                popup=f"Véh {v_idx+1} - Tour {t_idx+1}"
            ).add_to(m)
    
    m.save(r"C:\Users\ikram\Desktop\vrp\ramadan_2tours.html")
    messagebox.showinfo("Terminé", "Rapport PDF et carte HTML générés avec succès!")

def select_file():
    file_path = filedialog.askopenfilename(title="Sélectionner fichier Excel", 
                                        filetypes=[("Fichiers Excel", "*.xlsx")])
    if file_path:
        label_file.config(text=f"Fichier sélectionné: {os.path.basename(file_path)}")
        root.after(100, lambda: generate_solution(file_path))

# Interface graphique
root = tk.Tk()
root.title("Optimisation Ramadan - 2 Tours Max")
root.geometry("500x350")

frame = tk.Frame(root)
frame.pack(pady=20)

logo_img = tk.PhotoImage(file=r"C:\Users\ikram\Desktop\vrp\LOGO.png").subsample(4)
tk.Label(frame, image=logo_img).pack()

tk.Label(root, text="Optimisation des Tournées Ramadan", font=("Arial", 16)).pack(pady=10)
tk.Label(root, text="2 tours max par véhicule (12.8 tonnes)", font=("Arial", 12)).pack()

label_file = tk.Label(root, text="", fg="blue")
label_file.pack(pady=10)

tk.Button(root, text="Sélectionner Fichier Excel", bg="#4CAF50", fg="white",
         command=select_file).pack(pady=5)
tk.Button(root, text="Quitter", bg="#f44336", fg="white",
         command=root.destroy).pack(pady=5)

root.mainloop()
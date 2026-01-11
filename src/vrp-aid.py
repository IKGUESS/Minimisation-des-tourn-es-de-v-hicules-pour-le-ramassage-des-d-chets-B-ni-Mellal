from tkinter import messagebox
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import folium
import os
import tkinter as tk
from tkinter import filedialog

def generate_solution(file_path):
    # Lecture des données et ajustement Aïd (+50%)
    df = pd.read_excel(file_path, engine='openpyxl')
    df['Capacite'] = df['Capacite'] * 1.5  # Augmentation de 50% pour Aïd
    
    # Paramètres spécifiques Aïd
    num_nodes = len(df)
    num_vehicles = 16
    depot_node = 0
    discharge_site = num_nodes - 1
    vehicle_capacity = 12800  # 12.8 tonnes
    vehicle_speed = 40  # km/h
    fuel_price = 11  # DH/l
    fuel_consumption = 0.06  # l/km
    time_per_point = 7.5 / 60  # heures
    time_per_discharge = 15 / 60  # heures

    # Algorithme optimisé pour 2 tours max par véhicule (Aïd)
    def generate_tours(coordinates):
        unvisited = set(range(1, num_nodes-1))  # Exclut dépôt et décharge
        tours = [[] for _ in range(num_vehicles)]
        capacities = [0] * num_vehicles
        distances = [0] * num_vehicles
        current_vehicles = list(range(num_vehicles))
        
        while unvisited and current_vehicles:
            for v in current_vehicles[:]:
                if not unvisited:
                    break
                    
                # Premier ou deuxième tour
                current_tour = len(tours[v])
                if current_tour >= 2:  # Déjà 2 tours
                    current_vehicles.remove(v)
                    continue
                    
                # Initialisation du tour
                path = [depot_node]
                current_node = depot_node
                tour_capacity = 0
                tour_distance = 0

                # Construction du tour
                while unvisited and tour_capacity < vehicle_capacity:
                    # Trouver le point le plus proche
                    nearest = None
                    min_dist = float('inf')
                    
                    for node in unvisited:
                        dist = np.linalg.norm(coordinates[current_node] - coordinates[node])
                        if dist < min_dist and (tour_capacity + df['Capacite'][node]) <= vehicle_capacity:
                            min_dist = dist
                            nearest = node
                    
                    if nearest:
                        path.append(nearest)
                        tour_distance += min_dist
                        tour_capacity += df['Capacite'][nearest]
                        unvisited.remove(nearest)
                        current_node = nearest
                    else:
                        break

                # Finalisation du tour
                if len(path) > 1:  # Si le tour contient des points
                    # Ajout trajet vers décharge puis dépôt
                    dist_to_discharge = np.linalg.norm(coordinates[current_node] - coordinates[discharge_site])
                    dist_to_depot = np.linalg.norm(coordinates[discharge_site] - coordinates[depot_node])
                    path += [discharge_site, depot_node]
                    tour_distance += dist_to_discharge + dist_to_depot
                    
                    # Enregistrement du tour
                    tours[v].append((path, tour_capacity))
                    capacities[v] += tour_capacity
                    distances[v] += tour_distance
                else:
                    current_vehicles.remove(v)

        return tours, capacities, distances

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
    tours, capacities, distances = generate_tours(coords)
    
    # Optimisation des tours avec 2-opt
    optimized_solution = []
    for vehicle_tours in tours:
        optimized_vehicle = []
        for tour, cap in vehicle_tours:
            opt_tour, dist = two_opt(tour, coords)
            optimized_vehicle.append((opt_tour, dist, cap))
        optimized_solution.append(optimized_vehicle)

    # Visualisation graphique
    plt.figure(figsize=(14, 12))
    colors = plt.cm.tab20.colors
    
    for v_idx, vehicle_tours in enumerate(optimized_solution):
        for t_idx, (tour, _, _) in enumerate(vehicle_tours):
            route_coords = coords[tour]
            plt.plot(route_coords[:,0], route_coords[:,1], 
                    marker='o' if t_idx == 0 else 's',
                    color=colors[v_idx], 
                    linestyle='-' if t_idx == 0 else '--',
                    label=f'Véh {v_idx+1}' if t_idx == 0 else "")
    
    # Marquer dépôt et décharge
    plt.scatter(coords[depot_node][0], coords[depot_node][1], 
                marker='P', s=300, c='gold', edgecolor='black', label='Dépôt')
    plt.scatter(coords[discharge_site][0], coords[discharge_site][1], 
                marker='X', s=300, c='red', edgecolor='black', label='Décharge')
    
    plt.title(f"Optimisation Aïd - 2 tours max par véhicule (12.8t)\n{num_vehicles} véhicules | {num_nodes-2} points", 
             fontsize=16, pad=20)
    plt.xlabel("Coordonnée X (km)")
    plt.ylabel("Coordonnée Y (km)")
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()

    # Génération du rapport PDF
    with PdfPages(r'C:\Users\ikram\Desktop\vrp\VRP_Aid_2tours.pdf') as pdf:
        # Page de couverture
        plt.figure(figsize=(11, 8.5))
        plt.text(0.5, 0.7, "OPTIMISATION JOUR DE L'AÏD", fontsize=24, ha='center', fontweight='bold')
        plt.text(0.5, 0.6, "2 tours max par véhicule (12.8 tonnes)", fontsize=18, ha='center')
        plt.text(0.5, 0.5, "Ramassage des déchets - Béni Mellal", fontsize=16, ha='center')
        plt.text(0.1, 0.35, f"Nombre de véhicules: {num_vehicles}", fontsize=12)
        plt.text(0.1, 0.3, f"Capacité max par tour: {vehicle_capacity} kg", fontsize=12)
        plt.text(0.1, 0.25, f"Total points: {num_nodes-2}", fontsize=12)
        plt.text(0.1, 0.2, f"Augmentation capacité: +50%", fontsize=12, color='red')
        plt.axis('off')
        pdf.savefig()
        plt.close()

        # Tableau récapitulatif
        fig, ax = plt.subplots(figsize=(14, 8))
        ax.axis('off')
        
        data = []
        for v_idx, vehicle_tours in enumerate(optimized_solution):
            nb_tours = len(vehicle_tours)
            total_cap = sum(cap for _, _, cap in vehicle_tours)
            total_dist = sum(dist for _, dist, _ in vehicle_tours)
            fuel_cost = total_dist * fuel_consumption * fuel_price
            time_hours = total_dist/vehicle_speed + nb_tours*time_per_discharge + len([n for t,_,_ in vehicle_tours for n in t])*time_per_point
            
            hours = int(time_hours)
            minutes = int((time_hours - hours)*60)
            
            data.append([
                f"Véhicule {v_idx+1}",
                nb_tours,
                f"{total_dist:.1f} km",
                f"{total_cap:.0f} kg",
                f"{hours:02d}h{minutes:02d}",
                f"{fuel_cost:.0f} DH"
            ])
        
        columns = ["Véhicule", "Tours", "Distance", "Capacité", "Temps estimé", "Coût carburant"]
        table = ax.table(cellText=data, colLabels=columns, loc='center', cellLoc='center')
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1.2, 1.2)
        
        # Style du tableau
        for (i, j), cell in table.get_celld().items():
            if i == 0:  # En-tête
                cell.set_facecolor('#4CAF50')
                cell.set_text_props(color='white', weight='bold')
        
        plt.title("Récapitulatif des tournées - Jour de l'Aïd", pad=20, fontsize=16)
        pdf.savefig()
        plt.close()

        # Carte globale
        plt.figure(figsize=(14, 12))
        for v_idx, vehicle_tours in enumerate(optimized_solution):
            for t_idx, (tour, _, _) in enumerate(vehicle_tours):
                route_coords = coords[tour]
                plt.plot(route_coords[:,0], route_coords[:,1], 
                         color=colors[v_idx], 
                         linestyle='-' if t_idx == 0 else '--',
                         linewidth=2 if t_idx == 0 else 1.5,
                         label=f'Véh {v_idx+1}' if t_idx == 0 else "")
        
        plt.scatter(coords[depot_node][0], coords[depot_node][1], 
                   marker='P', s=400, c='gold', edgecolor='black', label='Dépôt')
        plt.scatter(coords[discharge_site][0], coords[discharge_site][1], 
                   marker='X', s=400, c='red', edgecolor='black', label='Décharge')
        
        plt.title("Visualisation globale des tournées", pad=20, fontsize=16)
        plt.xlabel("Coordonnée X (km)")
        plt.ylabel("Coordonnée Y (km)")
        plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.grid(True, alpha=0.3)
        pdf.savefig()
        plt.close()

    # Carte interactive Folium
    m = folium.Map(location=[df['Y'].mean(), df['X'].mean()], zoom_start=13, tiles='CartoDB positron')
    
    # Couleurs distinctes pour chaque véhicule
    vehicle_colors = [
        'red', 'blue', 'green', 'purple', 'orange', 'darkred',
        'lightred', 'beige', 'darkblue', 'darkgreen', 'cadetblue',
        'darkpurple', 'pink', 'lightblue', 'lightgreen', 'gray'
    ]
    
    # Ajout des itinéraires
    for v_idx, vehicle_tours in enumerate(optimized_solution):
        for t_idx, (tour, _, _) in enumerate(vehicle_tours):
            points = coords[tour]
            folium.PolyLine(
                [[p[1], p[0]] for p in points],  # Folium utilise [lat, lon]
                color=vehicle_colors[v_idx],
                weight=3 if t_idx == 0 else 2,
                opacity=0.8,
                dash_array='5,5' if t_idx > 0 else None,
                popup=f"Véh {v_idx+1} - Tour {t_idx+1}"
            ).add_to(m)
    
    # Ajout des marqueurs
    for idx, row in df.iterrows():
        popup = f"""
        <b>Point {row['ID']}</b><br>
        Capacité: {row['Capacite']:.1f} kg<br>
        Coord: ({row['X']:.4f}, {row['Y']:.4f})
        """
        if idx == depot_node:
            folium.Marker(
                [row['Y'], row['X']],
                popup=popup,
                icon=folium.Icon(color='green', icon='home', prefix='fa')
            ).add_to(m)
        elif idx == discharge_site:
            folium.Marker(
                [row['Y'], row['X']],
                popup=popup,
                icon=folium.Icon(color='red', icon='trash', prefix='fa')
            ).add_to(m)
        else:
            folium.CircleMarker(
                [row['Y'], row['X']],
                radius=5,
                popup=popup,
                color='#3186cc',
                fill=True,
                fill_color='#3186cc'
            ).add_to(m)
    
    m.save(r"C:\Users\ikram\Desktop\vrp\aid_2tours.html")
    messagebox.showinfo("Terminé", 
                      "Optimisation pour l'Aïd complétée!\n\n"
                      f"PDF: VRP_Aid_2tours.pdf\n"
                      f"Carte: aid_2tours.html")

def select_file():
    file_path = filedialog.askopenfilename(
        title="Sélectionner fichier Excel des points",
        filetypes=[("Fichiers Excel", "*.xlsx")]
    )
    if file_path:
        label_file.config(text=f"Fichier sélectionné: {os.path.basename(file_path)}")
        root.after(100, lambda: generate_solution(file_path))

# Interface graphique
root = tk.Tk()
root.title("Optimisation Aïd - 2 Tours Max")
root.geometry("500x400")

# Header
header = tk.Frame(root, bg="#4CAF50", height=80)
header.pack(fill='x')
tk.Label(header, text="OPTIMISATION JOUR DE L'AÏD", 
        font=("Arial", 18, 'bold'), bg="#4CAF50", fg="white").pack(pady=20)

# Logo et description
main_frame = tk.Frame(root)
main_frame.pack(pady=20)

try:
    logo_img = tk.PhotoImage(file=r"C:\Users\ikram\Desktop\vrp\LOGO.png").subsample(3)
    tk.Label(main_frame, image=logo_img).pack()
except:
    tk.Label(main_frame, text="LOGO", font=("Arial", 24)).pack()

tk.Label(main_frame, 
        text="2 tours max par véhicule\nCapacité augmentée de 50%", 
        font=("Arial", 12)).pack(pady=10)

# Sélection de fichier
file_frame = tk.Frame(root)
file_frame.pack(pady=10)

label_file = tk.Label(file_frame, text="Aucun fichier sélectionné", fg="blue")
label_file.pack()

tk.Button(file_frame, text="Sélectionner Fichier Excel", 
         bg="#2196F3", fg="white", font=("Arial", 10),
         command=select_file).pack(pady=5)

# Bouton Quitter
tk.Button(root, text="Quitter", bg="#f44336", fg="white",
         font=("Arial", 10), command=root.destroy).pack(pady=20)

root.mainloop()
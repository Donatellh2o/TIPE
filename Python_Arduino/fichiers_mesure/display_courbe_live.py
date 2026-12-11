import sys
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.ticker import MaxNLocator
import pandas as pd

if len(sys.argv) < 2:
    print("Erreur : Veuillez fournir le nom du fichier CSV en argument.")
    print("Usage : python script.py <fichier.csv>")
    sys.exit(1)

fichier_csv = sys.argv[1]

fig, ax = plt.subplots(figsize=(10, 6))


def mettre_a_jour(frame):
    try:
        # Lecture du fichier CSV
        df = pd.read_csv(fichier_csv, sep=";")

        ax.clear()

        # Fond blanc pour les axes et la figure
        ax.set_facecolor("white")
        fig.patch.set_facecolor("white")

        # Affichage uniquement des points
        x = df.iloc[:, 0]  # 1ère colonne (abscisse)

        # Itération à partir de la 3e colonne (indice 2) jusqu'à la dernière
        for col_idx in range(2, df.shape[1]):
            y = df.iloc[:, col_idx]
            nom_colonne = df.columns[col_idx]

            ax.plot(
                x,
                y,
                label=str(nom_colonne),
                marker="+",
                linestyle="None",
                markersize=4,
            )

        # Limite le nombre d'étiquettes sur l'axe X (ex: environ 10 repères)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=10))

        # Mise en forme du graphique
        ax.set_title(f"Évolution des températures")
        ax.set_xlabel("Heure")
        ax.set_ylabel("Température (°C)")
        ax.legend(loc="upper left")

        # Grille légère sans fond gris
        ax.grid(True, linestyle="--", alpha=0.5, color="gray")

        plt.xticks(rotation=45)
        plt.tight_layout()

    except FileNotFoundError:
        print(f"Erreur : Le fichier '{fichier_csv}' est introuvable.")
    except Exception as e:
        print(f"Erreur lors de la lecture du fichier : {e}")


# Actualisation toutes les 5 secondes
ani = FuncAnimation(fig, mettre_a_jour, interval=3000)

plt.show()
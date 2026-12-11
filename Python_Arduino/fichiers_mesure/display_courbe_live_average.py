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
        df = pd.read_csv(fichier_csv, sep=";", skiprows=3)

        if df.empty or df.shape[1] < 3:
            return

        ax.clear()

        ax.set_facecolor("white")
        fig.patch.set_facecolor("white")

        # 1ère colonne en abscisse
        x = df.iloc[:, 0]

        # Tracé de la moyenne mobile (fenêtre de 5) pour les colonnes >= 3e (indice 2)
        for col_idx in range(2, df.shape[1]):
            nom_colonne = df.columns[col_idx]
            y_brut = pd.to_numeric(df.iloc[:, col_idx], errors="coerce")
            
            # Moyenne mobile sur 5 points (min_periods=1 pour tracer dès les premiers points)
            y_lisse = y_brut.rolling(window=10, min_periods=1).mean()

            ax.plot(
                x,
                y_lisse,
                label=f"{nom_colonne} (moy. 5 pts)",
                marker="+",
                linestyle="-",
                markersize=4,
            )

        ax.xaxis.set_major_locator(MaxNLocator(nbins=10))

        ax.set_title("Évolution des températures (moyenne mobile 5 points)")
        ax.set_xlabel(str(df.columns[0]))
        ax.set_ylabel("Température (°C)")
        ax.legend(loc="upper left")

        ax.grid(True, linestyle="--", alpha=0.5, color="gray")

        plt.xticks(rotation=45)
        plt.tight_layout()

    except FileNotFoundError:
        print(f"Erreur : Le fichier '{fichier_csv}' est introuvable.")
    except Exception as e:
        print(f"Erreur lors de la lecture du fichier : {e}")


ani = FuncAnimation(fig, mettre_a_jour, interval=3000, cache_frame_data=False)

plt.show()
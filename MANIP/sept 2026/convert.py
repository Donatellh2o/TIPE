import numpy as np
import pandas as pd
import colour
import sys

if len(sys.argv) > 1:
    lux_texte = sys.argv[1]
    eclairement_lux = float(lux_texte)
else: exit("Erreur : Veuillez fournir l'éclairement lumineux en lux en argument de la ligne de commande.")

# --- Paramètres à modifier ---
fichier_csv = "/Users/donatien/Library/Mobile Documents/com~apple~CloudDocs/TIPE/MANIP/sept 2026/données spectre.csv"  # Nom de votre fichier CSV Spectrovio
eclairement_lux = eclairement_lux             # Valeur mesurée par votre luxmètre
separateur_csv = ","               # Modifier par ";" si nécessaire
# -----------------------------

def calculer_eclairement_energetique(fichier, lux, sep):
    # 1. Lecture des données Spectrovio
    # On suppose que la colonne 0 est la longueur d'onde et la colonne 1 est S
    df = pd.read_csv(fichier, sep=sep, header=None, names=['lambda', 'S'])
    
    # Nettoyage d'éventuels en-têtes sous forme de chaînes de caractères
    df = df.apply(pd.to_numeric, errors='coerce').dropna()
    
    longueurs_onde_spectrovio = df['lambda'].values
    S_lambda = df['S'].values

    # 2. Chargement de la table CIE 1924
    V_lambda_standard = colour.colorimetry.SDS_LEFS_PHOTOPIC['CIE 1924 Photopic Standard Observer']
    longueurs_onde_CIE = V_lambda_standard.wavelengths
    valeurs_CIE = V_lambda_standard.values

    # 3. Interpolation sur la plage 343 - 839 nm
    V_interpole = np.interp(
        longueurs_onde_spectrovio, 
        longueurs_onde_CIE, 
        valeurs_CIE, 
        left=0, 
        right=0
    )

    # 4. Intégration discrète (sommes)
    somme_S = np.sum(S_lambda)
    somme_S_V = np.sum(S_lambda * V_interpole)

    # 5. Conversion Lux -> W.m^-2
    constante_lumineuse = 683  # lm/W
    eclairement_energetique = lux * (somme_S) / (constante_lumineuse * somme_S_V)

    # Affichage des résultats
    print(f"Plage spectrale analysée : {longueurs_onde_spectrovio.min()} nm - {longueurs_onde_spectrovio.max()} nm")
    print(f"Éclairement lumineux d'entrée : {lux} lux")
    print(f"Éclairement énergétique calculé (transmis dans cette bande) : {eclairement_energetique:.4f} W/m^2")

# Exécution
if __name__ == "__main__":
    try:
        calculer_eclairement_energetique(fichier_csv, eclairement_lux, separateur_csv)
    except FileNotFoundError:
        print(f"Erreur : Le fichier {fichier_csv} est introuvable.")
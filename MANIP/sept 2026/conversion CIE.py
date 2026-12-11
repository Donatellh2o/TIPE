import colour
import numpy as np

# 1. Chargement de la table standard
V_lambda_standard = colour.colorimetry.SDS_LEFS_PHOTOPIC['CIE 1924 Photopic Standard Observer']

# 2. Définir la longueur d'onde recherchée (en nm)
longueur_onde_cible = 555.0  # Exemple : pic de sensibilité

# 3. Extraction de la valeur correspondante
valeur = np.interp(
    longueur_onde_cible,
    V_lambda_standard.wavelengths,
    V_lambda_standard.values,
    left=0,  # Retourne 0 si la longueur d'onde est inférieure à 380 nm
    right=0  # Retourne 0 si la longueur d'onde est supérieure à 780 nm
)

print(f"Sensibilité V(lambda) à {longueur_onde_cible} nm : {valeur}")
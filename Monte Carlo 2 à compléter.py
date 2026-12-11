# -*- coding: utf-8 -*-
"""

"""
# Chargement des bibliothèques
import numpy as np # Numpy permet de faire des calculs simples sur des arrays
import matplotlib.pyplot as plt # Matplotlib pour tracer des graphes

# Enregistrement des données
xx = np.array(range(100, 1100, 100))    # liste des valeurs expérimentales
yy = np.array([151, 240, 356, 458, 547, 651, 741, 843, 949, 1041])    # liste des valeurs expérimentales

# Définition de la grandeur en abcisse et en ordonnée et valeurs des incertitudes-type
x = xx               # changement de variable pour l’axe des abscisses si nécessaire
ux = 0.02*xx              # incertitudes types sur la variable x modifiée
y = yy               # changement de variable pour l’axe des ordonnées si nécessaire
uy = 0.04*yy              # incertitudes types sur la variable y modifiée

# "tracé des points"
# plt.axis([ , , , ])
plt.plot(x,y,'ro')
plt.ylabel('\N{greek small letter tau} (en s)')            # syntaxe pour écrire une lettre grecque :  $\tau$
plt.xlabel('R (en \N{greek capital letter omega})')            # syntaxe pour écrire une lettre grecque :  $\Omega$
plt.title('\N{greek small letter tau} en fonction de R')
plt.grid()
# plt.show()

# Régression linéaire unique et tracé

pente_moy,ordonnee_moy = np.polyfit(x,y,1)

xfit = np.linspace(100, 1000, 10) # définition des x pour le tracé de la régression
# plt.axis([ , , , ])
plt.plot(xfit, ordonnee_moy + pente_moy*xfit, 'r', label='Régression linéaire')
plt.errorbar(x,y,xerr=ux,yerr=uy,fmt='bo',label='Mesures') 
plt.legend(loc='upper left')
plt.show()

# Estimation de l'incertitude sur la pente et l'ordonnée à l'origine par monte carlo

NMC = 10000

pente = []           # définition d’une liste qui recevra les NMC valeurs de pente
ordonnee = []        # définition d’une liste qui recevra les NMC valeurs de Betai


for i in range(0,NMC):
    l = len(x) 
    xMC= x + ux*np.sqrt(3)*np.random.uniform(-1,1,l)
    yMC= y + uy*np.sqrt(3)*np.random.uniform(-1,1,l)
    p=np.polyfit(xMC,yMC,1)
    pente.append(p[0])
    ordonnee.append(p[1])

upente = np.std(pente,ddof=1)
uordonnee = np.std(ordonnee,ddof=1)

print(f"Pente : {pente_moy} ± {upente:.2g} unité")
print(f"Ordonnée à l'orgine : {ordonnee_moy} ± {uordonnee:.2g} unité")



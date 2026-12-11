# Protocole de suivi solaire mono-axe (est-ouest)
## Système à masse d'eau constante et ressort extensible

---

## 1. Objectif

Ce protocole décrit la conception, la fabrication, l'étalonnage et l'exploitation d'un système de suivi solaire passif à un axe (azimut, est-ouest), destiné à orienter un panneau solaire réel tout au long de la journée, sans moteur ni source d'énergie électrique. L'actionnement est assuré par le transfert progressif d'une masse d'eau constante d'un réservoir fixe vers un collecteur mobile, dont le poids croissant étire un ressort qui entraîne la rotation du panneau via un rail courbé.

Ce système est inspiré du mécanisme gravitaire de Farooqui (*Solar Energy*, 2013) pour cuisinières solaires, avec deux adaptations principales :
- inversion du sens de fonctionnement (accumulation de masse plutôt que vidange), pour un cycle fermé sans gaspillage d'eau ;
- redimensionnement pour un panneau photovoltaïque réel (masse et prise au vent supérieures à celles d'une cuisinière).

---

## 2. Principe de fonctionnement

```
Réservoir source (FIXE, position haute)
        │  goutte-à-goutte à débit constant q (kg/min)
        ▼
Collecteur mobile (suspendu au câble via la poulie)
        │  se remplit progressivement : m_c(t) = q·t
        ▼
Tension du câble croissante : T(t) = m_c(t)·g
        │
        ▼
Ressort s'ALLONGE progressivement : x(t) = T(t)/k
        │  guidé par un rail courbé (arc de cercle centré sur le pivot)
        ▼
Rotation du panneau : θ(t) = x(t)/R  →  linéaire en t
```

**Point clé** : la masse totale d'eau (m_source + m_collecteur) reste constante à tout instant. En fin de journée, le collecteur est vidé et l'eau est renvoyée vers le réservoir source (manuellement ou par purge automatique), ce qui permet de réutiliser indéfiniment la même quantité d'eau.

**Condition de linéarité** : le rail de guidage doit être un arc de cercle **exactement concentrique à l'axe de pivot vertical**. Dans ces conditions, la longueur d'arc parcourue par le point d'attache du ressort est rigoureusement proportionnelle à l'angle θ, ce qui garantit une rotation à vitesse angulaire constante — condition nécessaire pour un suivi correct de l'azimut solaire sur une plage horaire donnée.

---

## 3. Liste du matériel

| Catégorie | Élément | Remarques |
|---|---|---|
| Structure | Plateau/châssis supérieur | Bois ou métal, porte le panneau |
| Structure | Base fixe | Lestée/ancrée, dimensionnée pour la masse totale + prise au vent |
| Structure | Axe/boulon vertical de pivot | Acier, diamètre selon couple max (§4.1) |
| Rotation | 2 roulements horizontaux + 2 roulements verticaux | Charge adaptée au poids réel du panneau |
| Rotation | Rail courbé (arc de cercle) | Acier ou aluminium, concentrique au pivot |
| Actionnement | Ressort d'extension | Raideur k calculée en §4.2 |
| Actionnement | Câble + poulie de renvoi | Faible frottement, bien aligné |
| Hydraulique | Réservoir source (fixe) | Volume ≥ volume d'eau total utile |
| Hydraulique | Régulateur goutte-à-goutte (type intraveineux) | Réglage fin du débit |
| Hydraulique | Collecteur mobile | Léger, rigide, guidé verticalement |
| Hydraulique | Rail/guide vertical pour le collecteur | Empêche le balancement sous le vent |
| Hydraulique | Tuyau souple d'alimentation | Type kit de perfusion, suit le déplacement du collecteur |
| Hydraulique | Vanne de purge (optionnelle) | Réinitialisation semi-automatique en fin de course |
| Mesure | Rapporteur/encodeur angulaire (facultatif) | Pour la calibration et le suivi des écarts |
| Mesure | Chronomètre | Pour l'étalonnage du débit |

---

## 4. Dimensionnement

### 4.1 Couple résistant à vaincre

- T_frottement : frottement des roulements du pivot (mesuré ou estimé)
- T_vent : couple dû à la prise au vent du panneau = pression dynamique du vent × surface du panneau × bras de levier, calculé pour la vitesse de vent maximale attendue sur site
- **T_max = (T_frottement + T_vent) × 1,5** (marge de sécurité)

### 4.2 Raideur du ressort et volume d'eau total

- Rayon d'attache R : distance entre l'axe de pivot et le point d'accroche du câble sur le rail courbé
- Tension maximale requise en fin de course : T_fin = T_max / R
- Masse d'eau totale nécessaire : **m0 = T_fin / g**
- Raideur du ressort : **k = (m0 · g) / x_max**, où x_max est l'extension du ressort correspondant à la plage angulaire visée (typiquement 90 à 120° pour un suivi est-ouest sur une journée)

*Remarque* : le couple disponible croît tout au long de la journée (contrairement à la version à vidange), donc c'est en fin de journée que le ressort et le pivot subissent la charge maximale — vérifier que cela ne coïncide pas systématiquement avec les vents les plus forts sur le site (souvent le cas en fin d'après-midi) ; augmenter la marge de sécurité si nécessaire.

### 4.3 Débit du goutte-à-goutte

Pour une durée de suivi visée D (ex. 10 à 12 h de jour) :

**q = m0 / D** (kg/min, converti ensuite en gouttes/min selon le régulateur utilisé)

### 4.4 Course du collecteur et longueur du tuyau souple

- Prévoir un déplacement vertical du collecteur de quelques centimètres à quelques dizaines de centimètres selon x_max et la géométrie de la poulie
- Le tuyau souple doit avoir suffisamment de mou pour accompagner ce déplacement sans tension parasite

---

## 5. Montage — étapes de fabrication

1. **Assembler la base et le pivot** : fixer l'axe vertical sur la base, monter les roulements horizontaux et verticaux.
2. **Fixer le rail courbé** sur le châssis supérieur, en vérifiant au gabarit qu'il décrit bien un arc de cercle centré exactement sur l'axe de pivot (tolérance faible : toute excentricité dégrade la linéarité).
3. **Installer la poulie de renvoi** entre le point d'attache sur le rail et la position du collecteur.
4. **Monter le ressort** entre le point fixe du châssis et le câble relié à la poulie.
5. **Installer le rail/guide vertical** du collecteur, pour limiter son balancement latéral.
6. **Positionner le réservoir source** en hauteur, fixe, avec le régulateur goutte-à-goutte en sortie.
7. **Raccorder le tuyau souple** entre le régulateur et le collecteur, avec du mou suffisant.
8. **(Optionnel) Installer la vanne de purge** au fond du collecteur, déclenchée par une butée mécanique en fin de course, reliée par un tuyau de retour vers le réservoir source.
9. **Monter le panneau** sur le châssis supérieur.

---

## 6. Calibration en atelier (avant installation sur site)

### 6.1 Étalonnage du débit

1. Remplir le réservoir source à un niveau de référence.
2. Régler le goutte-à-goutte à une ouverture donnée.
3. Mesurer le volume écoulé sur 5 à 10 minutes, chronométré.
4. Répéter 3 fois, calculer le débit moyen.
5. Ajuster le réglage jusqu'à obtenir le débit q calculé en §4.3.
6. **Refaire cette calibration si la température ambiante change significativement** (la viscosité de l'eau varie avec la température, donc le débit aussi).

### 6.2 Courbe tension-extension du ressort

1. Suspendre des masses connues au ressort (hors montage), mesurer l'extension correspondante.
2. Tracer la courbe tension = f(extension).
3. Vérifier la linéarité (loi de Hooke) sur toute la plage utile ; noter les écarts en fin de course si le ressort approche sa limite élastique.

### 6.3 Test à vide (sans panneau, sans vent)

1. Remplir le réservoir source, collecteur vide, régler le débit calibré.
2. Relever l'angle θ à intervalles réguliers (ex. toutes les 10-15 min) jusqu'à la fin de la course.
3. Tracer θ en fonction du temps, comparer à la droite théorique attendue.
4. Si écart significatif : vérifier l'alignement du rail (concentricité au pivot), les frottements de la poulie, le jeu du collecteur dans son guide.

### 6.4 Test en charge (panneau monté)

Répéter le test 6.3 avec le panneau installé, pour intégrer les frottements et inerties réels du système complet.

---

## 7. Installation sur site

1. **Orienter et niveler la base** du dispositif.
2. **Positionner le panneau à l'est**, collecteur vide, ressort au repos (position de départ du matin).
3. **Remplir le réservoir source** au volume m0 calculé.
4. **Ouvrir le goutte-à-goutte** au débit calibré au lever du soleil (ou légèrement avant).
5. **Vérifier visuellement** en début de journée que le débit correspond bien au réglage calibré (les conditions extérieures peuvent différer de l'atelier).

---

## 8. Protocole de suivi quotidien

| Moment | Action |
|---|---|
| Matin (avant lever du soleil) | Vérifier position est, collecteur vide, réservoir source plein, ouvrir le goutte-à-goutte |
| Journée | Suivi automatique, aucune intervention nécessaire |
| Soir (après coucher du soleil) | Fermer le goutte-à-goutte, vider le collecteur dans le réservoir source (manuellement, ou vérifier le bon fonctionnement de la purge automatique si installée), ramener le panneau en position est |
| Périodique (hebdomadaire) | Vérifier le niveau d'eau total (compenser l'évaporation), inspecter le ressort et la poulie |

---

## 9. Protocole de mesure et validation en exploitation

1. **Calculer la position solaire théorique** (azimut) pour la date et la latitude du site, heure par heure (algorithme de position solaire standard, type NOAA).
2. **Relever l'angle réel du panneau** aux mêmes heures (rapporteur, encodeur, ou repère gradué sur le rail).
3. **Calculer l'écart** entre angle théorique et angle mesuré, heure par heure.
4. **Tracer la courbe d'erreur** sur la journée : une dérive croissante en fin de journée indique généralement un débit mal calibré ou des frottements trop importants en fin de course.
5. **Ajuster** k, m0, D, ou le réglage du débit en conséquence, puis recommencer un cycle de validation.

---

## 10. Maintenance et points de vigilance

- **Gel** : en climat froid, prévoir une vidange ou un système antigel — l'eau gelée bloque le mécanisme.
- **Étanchéité** : vérifier régulièrement les joints du réservoir, du tuyau souple et du collecteur.
- **Corrosion** : matériaux compatibles avec un usage extérieur prolongé (eau + UV).
- **Ballottement dans le collecteur** : si le collecteur est de grande taille, prévoir des chicanes pour éviter les oscillations parasites.
- **Usure de la poulie et du câble** : inspection périodique, remplacement préventif.
- **Système non adaptatif** : ce mécanisme suit une loi horaire fixe et ne réagit pas à la nébulosité ; en cas de besoin d'asservissement fin, un correctif optionnel par cellules photorésistantes (LDR est/ouest) peut être ajouté en complément (hors périmètre de ce protocole).

---

## 11. Sécurité

- Le ressort est sous tension importante en fin de course : prévoir un carter de protection pour éviter tout risque en cas de rupture.
- Vérifier la stabilité de la base face aux charges de vent maximales avant toute mise en service sans surveillance.
- S'assurer que le collecteur rempli ne puisse pas se décrocher du câble (attache redondante recommandée).

---

## 12. Fiche de journal de bord (modèle)

| Date | Heure lever soleil | Débit réglé (mL/min) | m0 (kg) | Angle 9h | Angle 12h | Angle 15h | Angle 18h | Écart max observé | Remarques |
|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | |
| | | | | | | | | | |

---

## Annexe — Récapitulatif des formules

| Grandeur | Formule |
|---|---|
| Couple résistant max | T_max = (T_frottement + T_vent) × 1,5 |
| Masse d'eau totale | m0 = T_max / (g · R) |
| Raideur du ressort | k = (m0 · g) / x_max |
| Débit du goutte-à-goutte | q = m0 / D |
| Masse du collecteur au temps t | m_c(t) = q · t |
| Extension du ressort au temps t | x(t) = q · g · t / k |
| Angle de rotation au temps t | θ(t) = x(t) / R |

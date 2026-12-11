import numpy as np

x = np.array([
    0, 
1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 18, 21, 24, 27, 30, 33, 36, 39, 42, 45
])
yParabole = np.array([
    23.5, 24.5, 25.8, 28.2, 30.5, 32, 33, 34.5, 36.2, 37.4, 38.7, 40.4, 41.4, 42.6, 43.9, 44.6, 46.7, 47.8, 48.6, 48.4, 51.2, 53.5, 55.3, 56.3, 57.8, 58.9
])

coeffs, cov = np.polyfit(x, yParabole, 2, cov=True)

# Incertitudes (écart-type) sur chaque coefficient
uncertainties = np.sqrt(np.diag(cov))

a, b, c = coeffs
da, db, dc = uncertainties

print(f"y = ({a:.4f} ± {da:.4f})x²  +  ({b:.4f} ± {db:.4f})x  +  ({c:.4f} ± {dc:.4f})")
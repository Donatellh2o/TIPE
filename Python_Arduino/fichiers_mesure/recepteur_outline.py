import serial
import datetime
from pathlib import Path
import subprocess, sys, shlex, os
from time import sleep

PORT_SERIE = '/dev/cu.usbmodem12401'
BAUD_RATE = 115200
date = datetime.datetime.now().strftime('%Y_%m_%d')
heure = datetime.datetime.now().strftime('%Hh%M')
FICHIER_SORTIE = f'/Users/donatien/Library/Mobile Documents/com~apple~CloudDocs/TIPE/resultats python/{date}/{heure}.csv'
os.makedirs(os.path.dirname(FICHIER_SORTIE), exist_ok=True)

def setupDisplay():
    script = "display_courbe_live.py"
    fichier = os.path.abspath(FICHIER_SORTIE)

    shell_cmd = " ".join(shlex.quote(x) for x in [sys.executable, script, fichier])
    applescript_cmd = shell_cmd.replace("\\", "\\\\").replace('"', '\\"')

    osa = f'''
    tell application "Terminal"
        activate
        do script "{applescript_cmd}"
    end tell
    '''
    subprocess.Popen(["osascript", "-e", osa])


with serial.Serial(PORT_SERIE, BAUD_RATE, timeout=2) as ser, open(FICHIER_SORTIE, 'a') as f:
    print(f"Enregistrement des données dans {FICHIER_SORTIE}... (Ctrl+C pour arrêter)")
    f.write("Heure;Temps(ms);Eau(°C);Air(°C)\n")
    f.flush()
    setupDisplay()
    sleep(2)
    while True:
        try:
            ligne = ser.readline().decode('utf-8').strip()
            if ligne and ligne.count(';') == 2:
                horodatage = datetime.datetime.now().strftime('%H:%M:%S')
                
                ligne_complete = f"{horodatage};{ligne}"
                
                print(ligne_complete)
                f.write(ligne_complete + "\n")
                f.flush()
        except KeyboardInterrupt:
            print("\nFin de l'enregistrement.")
            break

heure = datetime.datetime.now().strftime('%Hh%M')
FICHIER_FIN = f'{FICHIER_SORTIE.removesuffix(".csv")}-{heure}.csv'
os.rename(FICHIER_SORTIE, FICHIER_FIN)

print(FICHIER_FIN.split('/')[-1])
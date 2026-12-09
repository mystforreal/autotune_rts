import numpy as np
import subprocess

fichier = 'fichier.mp3'
fs = 44100

# ffmpeg décode le mp3 et renvoie les échantillons en double mono
brut = subprocess.run(['ffmpeg', '-i', fichier, '-ac', '1', '-ar', str(fs),
                       '-f', 'f64le', '-'], capture_output=True).stdout
x = np.frombuffer(brut, dtype=np.float64)

x = 0.9 * x / np.max(np.abs(x))            # normalisation (marge de sécurité)
x.tofile(fichier.replace('.mp3', '.bin'))
print(f"{len(x)} échantillons, soit {len(x) / fs:.1f} s")
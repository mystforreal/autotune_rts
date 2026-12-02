import numpy as np
from matplotlib import pyplot as plt
from scipy.io.wavfile import write

# =====================================================================
# ---------------------- PARAMETRES A MODIFIER ------------------------
# =====================================================================

# Mode d'affichage :
#   1 = un seul fichier (file1)
#   2 = comparaison file1 (entree) / file2 (sortie) sur un meme graphique
#   3 = plusieurs fichiers (ex : f0 pour plusieurs tailles de buffer)
#   4 = spectre d'une trame (fichier ecrit par la Q16), axe en frequence
MODE = 4

# Frequence d'echantillonnage : LA MEME que celle passee a ./duplex
fs = 44100

# ---- Modes 1 et 2 ----
file1 = '../rtaudio-6.0.1/tests/files/tone_spec.bin'
file2 = '../rtaudio-6.0.1/tests/files/test_01_out.bin'
label1 = 'Entrée'
label2 = 'Sortie'
# Nombre d'echantillons audio entre deux valeurs du fichier :
#   1 pour un signal audio, la taille du buffer (ex : 512) pour f0
PAS = 1

# ---- Mode 4 : spectre (Q16) ----
file_spec = '../rtaudio-6.0.1/tests/files/test_01_spec.bin'
nfft = 1024            # taille de la FFT (affichee par duplex)
f0_trame = 0       # f0 de la trame (affichee par duplex), 0 pour ne pas marquer
N_HARM_AFF = 10        # nb d'harmoniques marquees sur la figure
EN_DB = True           # True = amplitude en dB, False = lineaire
FMAX = 5000            # frequence max affichee (Hz)
titre_spec = 'Spectre : Speech non-voisé (nfft = 1024)'

# ---- Mode 3 : liste (fichier, pas, legende) ----
# Le pas est la taille du buffer utilisee pour produire le fichier
fichiers_multi = [
    ('../rtaudio-6.0.1/tests/files/test_01_F0_N256.bin',  256,  'N = 256'),
    ('../rtaudio-6.0.1/tests/files/test_01_F0_N512.bin',  512,  'N = 512'),
    ('../rtaudio-6.0.1/tests/files/test_01_F0_N1024.bin', 1024, 'N = 1024'),
    ('../rtaudio-6.0.1/tests/files/test_01_F0_N2048.bin', 2048, 'N = 2048'),
]
# True  = un sous-graphique par fichier (axe des temps commun) : plus lisible
# False = toutes les courbes sur le meme graphique
SOUS_GRAPHES = True
# Nom de la figure enregistree en mode 3
png_multi = '../rtaudio-6.0.1/tests/files/cafe_q14_f0_comparaison.png'

# ---- Textes et echelle ----
titre  = 'f0 estimée pour différentes tailles de buffer'
ylabel = 'f0 (Hz)'
YLIM = None          # limites de l'axe vertical, ou None pour automatique

# Ecrire les fichiers .wav ? (False si le signal n'est pas audio, ex : f0)
ECRIRE_WAV = False

# =====================================================================


def charger(nom, pas):
    """Lit un fichier binaire de doubles, renvoie (temps, valeurs)."""
    x = np.fromfile(nom, dtype=np.double)
    t = np.arange(len(x)) * pas / fs
    print(f"{nom} : {len(x)} valeurs, soit {len(x) * pas / fs:.2f} s")
    if ECRIRE_WAV:
        # float32 : les WAV float64 ne sont pas lus par tous les lecteurs
        write(nom.replace('.bin', '.wav'), fs, x.astype(np.float32))
    return t, x


# =====================================================================
if MODE == 1:
    # ---- Un seul fichier ----
    t1, x1 = charger(file1, PAS)
    plt.figure(figsize=(10, 4))
    plt.plot(t1, x1, linewidth=0.8, label=label1)
    nom_png = file1.replace('.bin', '.png')

elif MODE == 2:
    # ---- Comparaison entree / sortie ----
    t1, x1 = charger(file1, PAS)
    t2, x2 = charger(file2, PAS)
    plt.figure(figsize=(10, 4))
    plt.plot(t1, x1, linewidth=1.5, color='tab:blue', label=label1)
    plt.plot(t2, x2, linewidth=1.0, color='tab:orange', linestyle='--', label=label2)

    if YLIM is None:
        # Echelle verticale commune et symetrique
        ymax = 1.1 * max(np.max(np.abs(x1)), np.max(np.abs(x2)))
        if ymax > 0:
            plt.ylim(-ymax, ymax)

    n = min(len(x1), len(x2))
    print(f"Ecart maximal |file1 - file2| : {np.max(np.abs(x1[:n] - x2[:n])):.3e}")
    nom_png = file2.replace('.bin', '_compare.png')

elif MODE == 4:
    # ---- Spectre d'une trame ----
    x = np.fromfile(file_spec, dtype=np.double)
    f = np.arange(len(x)) * fs / nfft            # bin k -> k*fs/nfft Hz
    y = 20 * np.log10(x + 1e-12) if EN_DB else x
    plt.figure(figsize=(10, 4))
    plt.plot(f, y, linewidth=0.8, label='Spectre')

    # Harmoniques attendues h*f0, en pointilles
    if f0_trame > 0:
        for h in range(1, N_HARM_AFF + 1):
            plt.axvline(h * f0_trame, color='gray', linestyle='--', linewidth=0.7,
                        label='h × f0' if h == 1 else None)

    plt.xlim(0, FMAX)
    if EN_DB:
        ymax = np.max(y)
        plt.ylim(ymax - 100, ymax + 10)          # 100 dB de dynamique sous le pic
    plt.xlabel('Fréquence (Hz)')
    plt.ylabel('Amplitude (dB)' if EN_DB else 'Amplitude')
    plt.title(titre_spec)
    plt.legend(loc='upper right')
    plt.grid()
    plt.tight_layout()
    nom_png = file_spec.replace('.bin', '.png')
    plt.savefig(nom_png, dpi=150)
    print(f"Figure enregistree : {nom_png}")
    plt.show()
    raise SystemExit   # la figure est deja finalisee

else:
    # ---- Plusieurs fichiers ----
    donnees = [(charger(nom, pas), label) for nom, pas, label in fichiers_multi]
    nb = len(donnees)

    if SOUS_GRAPHES:
        # Un sous-graphique par fichier, axes des temps et des f0 communs
        fig, axes = plt.subplots(nb, 1, figsize=(10, 2.2 * nb),
                                 sharex=True, sharey=True)
        if nb == 1:
            axes = [axes]
        for ax, ((t, x), label) in zip(axes, donnees):
            ax.plot(t, x, linewidth=0.9, marker='.', markersize=3)
            ax.set_ylabel(ylabel)
            ax.set_title(label, fontsize=10, loc='left')
            ax.grid()
            if YLIM is not None:
                ax.set_ylim(*YLIM)
        axes[-1].set_xlabel('Temps (s)')
        fig.suptitle(titre)
        fig.tight_layout()
        fig.savefig(png_multi, dpi=150)
        print(f"Figure enregistree : {png_multi}")
        plt.show()
        raise SystemExit   # la figure est deja finalisee

    # Toutes les courbes sur le meme graphique
    plt.figure(figsize=(10, 4))
    for (t, x), label in donnees:
        plt.plot(t, x, linewidth=1.0, marker='.', markersize=3, label=label)
    nom_png = png_multi

# ---- Mise en forme commune (modes 1, 2 et 3 superpose) ----
plt.xlabel('Temps (s)')
plt.ylabel(ylabel)
plt.title(titre)
if YLIM is not None:
    plt.ylim(*YLIM)
plt.legend(loc='upper right')
plt.grid()
plt.tight_layout()
plt.savefig(nom_png, dpi=150)   # figure pour le rapport
print(f"Figure enregistree : {nom_png}")
plt.show()
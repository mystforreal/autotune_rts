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
#   5 = plusieurs signaux audio en sous-graphiques (ex : synthese Q17 avec H harmoniques)
#   6 = f0 avant / apres autotune (Q19a), un sous-graphique par pas d'arrondi
#   7 = signal d'entree + f0 synchronisees, avec / sans buffer circulaire (Q20)
MODE = 7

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
file_spec = '../rtaudio-6.0.1/tests/files/tone_spec.bin'
nfft = 4096            # taille de la FFT (affichee par duplex)
f0_trame = 220.0       # f0 de la trame (affichee par duplex), 0 pour ne pas marquer
N_HARM_AFF = 10        # nb d'harmoniques marquees sur la figure
EN_DB = True           # True = amplitude en dB, False = lineaire
FMAX = 5000            # frequence max affichee (Hz)
titre_spec = 'Spectre : Tone 220 Hz (t = 1,0 s, nfft = 4096)'

# ---- Mode 5 : signaux audio en sous-graphiques (Q17) ----
# Liste (fichier, legende). Un sous-graphique par fichier.
fichiers_synth = [
    ('../rtaudio-6.0.1/tests/files/synth_1_out.bin',          'H = 1 – sans correction de phase'),
    ('../rtaudio-6.0.1/tests/files/synth_1_out_wphase.bin',   'H = 1 – avec correction de phase'),
    ('../rtaudio-6.0.1/tests/files/synth_100_out.bin',        'H = 100 – sans correction de phase'),
    ('../rtaudio-6.0.1/tests/files/synth_100_out_wphase.bin', 'H = 100 – avec correction de phase'),
]
# Disposition des sous-graphiques : (lignes, colonnes), remplis ligne par ligne.
# (2, 2) : lignes = nb d'harmoniques, colonnes = sans / avec phase
# None   : tous les sous-graphiques empiles en une colonne
GRILLE = (2, 2)
# Signal d'entree superpose en gris dans chaque sous-graphique (None pour ne pas l'afficher)
file_ref = None
# Fenetre de temps affichee (s) : None pour tout afficher, ou (debut, fin) pour zoomer
ZOOM = (0.570, 0.600)
# Taille du buffer pour marquer les frontieres de buffer (0 pour ne pas les marquer)
N_BUFFER = 1024
titre_synth = 'Synthèse additive (fréquences h·f0) : effet de la correction de phase'
png_synth = '../rtaudio-6.0.1/tests/files/synth_q18_phase_H1_H100.png'

# ---- Mode 6 : f0 avant / apres autotune (Q19a) ----
# Liste (fichier f0, fichier f0_tune, pas d'arrondi en demi-tons, legende)
fichiers_autotune = [
    ('../rtaudio-6.0.1/tests/files/tune_vibrato_F0_in.bin',
     '../rtaudio-6.0.1/tests/files/tune_vibrato_F0_tune_1.bin',   1, 'Vibrato – pas = 1 demi-ton'),
    ('../rtaudio-6.0.1/tests/files/tune_glissando_F0_in.bin',
     '../rtaudio-6.0.1/tests/files/tune_glissando_F0_tune_1.bin', 1, 'Glissando – pas = 1 demi-ton'),
]
N_BUFFER_F0 = 1024        # taille du buffer utilisee (1 valeur de f0 par buffer)
F_REF = 440.0             # reference de l'autotune (La = MIDI 69)
YLIM_F0 = (80, 420)       # plage de f0 affichee (Hz) : plage de recherche F0_MIN - F0_MAX
PARTAGER_TEMPS = False    # False : chaque enregistrement garde sa propre duree
titre_autotune = 'Q19b : f0 avant et après autotune (pas de 1 demi-ton)'
png_autotune = '../rtaudio-6.0.1/tests/files/tune_q19b_vibrato_glissando_pas1.png'

# ---- Mode 7 : entree + f0 synchronisees (Q20) ----
# Signal d'entree (le meme fichier que FILENAME dans duplex.cpp, ou un dump de l'entree)
file_entree = '../audio_files/F01_a3_s100_v04.bin'
# Liste (fichier f0, N = taille du buffer audio, L = fenetre d'analyse, legende)
fichiers_q20 = [
    ('../rtaudio-6.0.1/tests/files/buffer_nocirc_256_f0.bin',     256,  256,  'Sans buffer circulaire : N = 256'),
    ('../rtaudio-6.0.1/tests/files/buffer_nocirc_2048_f0.bin',    2048, 2048, 'Sans buffer circulaire : N = 2048'),
    ('../rtaudio-6.0.1/tests/files/buffer_circ_256_2048_f0.bin',  256,  2048, 'Avec buffer circulaire : N = 256, L = 2048'),
]
YLIM_Q20 = (80, 420)      # plage de f0 affichee (Hz)
ZOOM_Q20 = None           # None = tout, ou (debut, fin) en s pour zoomer sur une transition
titre_q20 = 'Q20 : estimation de f0 avec et sans buffer circulaire'
png_q20 = '../rtaudio-6.0.1/tests/files/buffer_q20_comparaison.png'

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
ECRIRE_WAV = True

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

elif MODE == 5:
    # ---- Signaux audio en sous-graphiques ----
    donnees = [(charger(nom, 1), label) for nom, label in fichiers_synth]
    ref = charger(file_ref, 1) if file_ref else None
    nb = len(donnees)

    if GRILLE is None:
        nl, nc = nb, 1
    else:
        nl, nc = GRILLE
    # Meme axe des temps partout ; meme echelle d'amplitude sur une ligne
    # (les amplitudes de H = 1 et H = 100 sont tres differentes)
    fig, axes = plt.subplots(nl, nc, figsize=(6 * nc, 2.6 * nl),
                             sharex=True, sharey='row', squeeze=False)
    axes = axes.flatten()
    for ax in axes[nb:]:
        ax.set_visible(False)       # cases vides si la grille est plus grande
    axes = axes[:nb]

    for ax, ((t, x), label) in zip(axes, donnees):
        if ref is not None:
            ax.plot(ref[0], ref[1], color='lightgray', linewidth=0.8, label='Entrée')
        ax.plot(t, x, color='tab:blue', linewidth=0.8, label='Synthèse')

        # Frontieres de buffer, seulement en zoom (sinon trop de traits)
        if ZOOM is not None and N_BUFFER > 0:
            k0 = int(np.ceil(ZOOM[0] * fs / N_BUFFER))
            k1 = int(np.floor(ZOOM[1] * fs / N_BUFFER))
            for k in range(k0, k1 + 1):
                ax.axvline(k * N_BUFFER / fs, color='tab:red', linestyle='--',
                           linewidth=0.8, label='Frontière de buffer' if k == k0 else None)

        ax.set_title(label, fontsize=10, loc='left')
        ax.grid()

    for i, ax in enumerate(axes):
        if i % nc == 0:
            ax.set_ylabel('Amplitude')          # colonne de gauche
        if i >= nb - nc:
            ax.set_xlabel('Temps (s)')          # ligne du bas
    if ZOOM is not None:
        axes[0].set_xlim(*ZOOM)
    if YLIM is not None:
        for ax in axes:
            ax.set_ylim(*YLIM)
    axes[0].legend(loc='upper right', fontsize=8)
    fig.suptitle(titre_synth)
    fig.tight_layout()
    fig.savefig(png_synth, dpi=150)
    print(f"Figure enregistree : {png_synth}")
    plt.show()
    raise SystemExit   # la figure est deja finalisee

elif MODE == 6:
    # ---- f0 avant / apres autotune ----
    def lire_f0(nom):
        x = np.fromfile(nom, dtype=np.double)
        t = np.arange(len(x)) * N_BUFFER_F0 / fs
        x = np.where(x > 0, x, np.nan)      # f0 = 0 (non detectee) : pas de trait
        return t, x

    nb = len(fichiers_autotune)
    fig, axes = plt.subplots(nb, 1, figsize=(10, 2.8 * nb), sharex=PARTAGER_TEMPS,
                             sharey=True, squeeze=False)
    axes = axes[:, 0]

    for ax, (nom_f0, nom_tune, pas, label) in zip(axes, fichiers_autotune):
        t0, f0 = lire_f0(nom_f0)
        tt, ft = lire_f0(nom_tune)

        # Notes autorisees par l'arrondi (multiples de 'pas' en notation MIDI)
        for m in range(0, 128, pas):
            fn = 2 ** ((m - 69) / 12) * F_REF
            if YLIM_F0[0] <= fn <= YLIM_F0[1]:
                ax.axhline(fn, color='lightgray', linewidth=0.7, zorder=0)

        ax.plot(t0, f0, color='gray', linewidth=0.9, label='f0 mesurée')
        ax.step(tt, ft, where='post', color='tab:red', linewidth=1.3, label='f0 après autotune')
        ax.set_title(label, fontsize=10, loc='left')
        ax.set_ylabel('f0 (Hz)')
        ax.set_ylim(*YLIM_F0)

    axes[0].legend(loc='upper left', fontsize=8)
    for ax in axes:
        ax.grid(axis='x', alpha=0.4)
        if not PARTAGER_TEMPS:
            ax.set_xlabel('Temps (s)')
    if PARTAGER_TEMPS:
        axes[-1].set_xlabel('Temps (s)')
    fig.suptitle(titre_autotune)
    fig.tight_layout()
    fig.savefig(png_autotune, dpi=150)
    print(f"Figure enregistree : {png_autotune}")
    plt.show()
    raise SystemExit

elif MODE == 7:
    # ---- Entree + f0 synchronisees ----
    x = np.fromfile(file_entree, dtype=np.double)
    tx = np.arange(len(x)) / fs

    courbes = []
    for nom, N, L, label in fichiers_q20:
        f0 = np.fromfile(nom, dtype=np.double)
        # La valeur k est disponible a la fin du buffer k, soit a (k + 1) N / fs
        t = (np.arange(len(f0)) + 1) * N / fs
        f0 = np.where(f0 > 0, f0, np.nan)        # f0 = 0 (non detectee) : pas de point
        courbes.append((t, f0, N, L, label))
        print(f"{nom} : {len(f0)} valeurs, une toutes les {1000 * N / fs:.1f} ms, "
              f"fenetre d'analyse {1000 * L / fs:.1f} ms")

    nb = len(courbes)
    fig, axes = plt.subplots(nb + 1, 1, figsize=(10, 1.9 * (nb + 1)), sharex=True,
                             gridspec_kw={'height_ratios': [1.2] + [1] * nb})

    # Signal d'entree en haut
    axes[0].plot(tx, x, color='tab:gray', linewidth=0.5)
    axes[0].set_ylabel('Amplitude')
    axes[0].set_title("Signal d'entrée", fontsize=10, loc='left')
    axes[0].grid(alpha=0.4)

    # Une courbe de f0 par configuration
    for ax, (t, f0, N, L, label) in zip(axes[1:], courbes):
        ax.plot(t, f0, color='tab:blue', linewidth=0.8, marker='.', markersize=3)
        ax.set_ylabel('f0 (Hz)')
        ax.set_ylim(*YLIM_Q20)
        ax.set_title(label, fontsize=10, loc='left')
        ax.grid(alpha=0.4)

    # Axe des temps limite a la duree enregistree (le fichier d'entree peut etre plus long)
    tmax = max(np.max(c[0]) for c in courbes)
    axes[-1].set_xlim(*(ZOOM_Q20 if ZOOM_Q20 is not None else (0, tmax)))
    axes[-1].set_xlabel('Temps (s)')
    fig.suptitle(titre_q20)
    fig.tight_layout()
    fig.savefig(png_q20, dpi=150)
    print(f"Figure enregistree : {png_q20}")
    plt.show()
    raise SystemExit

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
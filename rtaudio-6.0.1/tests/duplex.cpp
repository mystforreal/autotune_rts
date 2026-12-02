/******************************************/
/*
  duplex.cpp
  by Gary P. Scavone, 2006-2019.

  This program opens a duplex stream and passes
  input directly through to the output.
*/
/******************************************/

#include "RtAudio.h"
#include <iostream>
#include <cstdlib>
#include <cstring>
#include <cstdio>
#include <math.h>
#include <cmath>
#define PI M_PI

/*
typedef char MY_TYPE;
#define FORMAT RTAUDIO_SINT8
*/

typedef double MY_TYPE;
#define FORMAT RTAUDIO_FLOAT64

// Chemin relatif au dossier depuis lequel on lance ./duplex
#define FILENAME "../../audio_files/F01_a3_s100_v04.bin"

#define BUFFER_FRAMES 1024

#define USE_FILE 1          // 1 = entrée fichier, 0 = micro
#define DUMP_SECONDS 10     // durée enregistrée (en secondes)

#define DUMP_IN_FILENAME  "files/test_01.bin"

#define DUMP_OUT_FILENAME "files/test_01_out.bin"

#define DUMP_IN_F0        "files/test_01_F0_N1024.bin"

#define DUMP_SPEC_FILENAME "files/test_01_spec.bin"

#define F0_MIN  80.0    // Hz : limite basse de la tessiture (voix grave)
#define F0_MAX 400.0    // Hz : limite haute de la tessiture (voix aiguë)

#define N_HARM 50                                       // nb d'harmoniques extraites
#define T_DUMP 0.25                                      // instant de la trame affichée (s)



char *getmem(int leng, unsigned size);
int fft(double *x, double *y, const int m);


/*
typedef S24 MY_TYPE;
#define FORMAT RTAUDIO_SINT24

typedef signed long MY_TYPE;
#define FORMAT RTAUDIO_SINT32

typedef float MY_TYPE;
#define FORMAT RTAUDIO_FLOAT32

typedef double MY_TYPE;
#define FORMAT RTAUDIO_FLOAT64
*/

// Structure d'échange entre main() et le callback inout()
typedef struct {
  unsigned int nChannels;     // nombre de canaux
  unsigned int bufferFrames;  // taille du buffer en trames
  unsigned int bufferBytes;   // taille du buffer en octets
  unsigned int fs;            // fréquence d'échantillonnage
  double       *fileData;     // échantillons du fichier chargés en mémoire
  unsigned long fileLength;   // nombre d'échantillons du fichier
  unsigned long readIndex;    // tête de lecture (conservée entre deux appels de inout)

  // Buffers de travail mono (taille bufferFrames)
  double *in;
  double *out;

  // Buffers de dump
  int     nDump;        // taille des buffers de dump
  double *dumpIn;       // enregistrement de l'entrée
  int     indDumpIn;    // tête d'écriture de dumpIn
  double *dumpOut;      // enregistrement de la sortie
  int     indDumpOut;   // tête d'écriture de dumpOut

  // Autocorrélation et f0
  double *acorr;         // tableau d'autocorrélation
  int     Ny;            // Nombre de trames d'autocorr
  int     nDumpF0;       // taille des buffers de f0
  double *dumpF0;        // enregistrement de dumpf0
  int     indDumpF0;     // tête d'écriture de dumpf0

  // Analyse harmonique
  int     nfft;          // taille de la FFT (puissance de 2)
  double *re, *im;       // parties réelle / imaginaire (entrée puis sortie de fftr)
  double *mag;           // module normalisé du spectre (nfft/2 + 1 valeurs)
  double *harmFreq;      // fréquences des harmoniques (Hz)
  double *harmAmp;       // amplitudes des harmoniques

  // Enregistrement d'une seule trame
  int     frameCount;    // numéro de la trame courante
  int     frameToDump;   // numéro de la trame à enregistrer
  double *dumpSpec;      // spectre de cette trame
  double *dumpHarmFreq, *dumpHarmAmp;   // harmoniques de cette trame
  double  dumpF0Frame;   // f0 de cette trame
} UserData;

void usage( void ) {
  // Error function in case of incorrect command-line
  // argument specifications
  std::cout << "\nuseage: duplex N fs <iDevice> <oDevice> <iChannelOffset> <oChannelOffset>\n";
  std::cout << "    where N = number of channels,\n";
  std::cout << "    fs = the sample rate,\n";
  std::cout << "    iDevice = optional input device index to use (default = 0),\n";
  std::cout << "    oDevice = optional output device index to use (default = 0),\n";
  std::cout << "    iChannelOffset = an optional input channel offset (default = 0),\n";
  std::cout << "    and oChannelOffset = optional output channel offset (default = 0).\n\n";
  exit( 0 );
}

unsigned int getDeviceIndex( std::vector<std::string> deviceNames, bool isInput = false )
{
  unsigned int i;
  std::string keyHit;
  std::cout << '\n';
  for ( i=0; i<deviceNames.size(); i++ )
    std::cout << "  Device #" << i << ": " << deviceNames[i] << '\n';
  do {
    if ( isInput )
      std::cout << "\nChoose an input device #: ";
    else
      std::cout << "\nChoose an output device #: ";
    std::cin >> i;
  } while ( i >= deviceNames.size() );
  std::getline( std::cin, keyHit );  // used to clear out stdin
  return i;
}

double streamTimePrintIncrement = 1.0; // seconds
double streamTimePrintTime = 1.0; // seconds

double *loadBinaryFile(const char *filename, unsigned long *length)
{
  // 1. Ouverture en lecture binaire
  FILE *f = fopen( filename, "rb" );
  if ( f == NULL ) {
    std::cerr << "Erreur : impossible d'ouvrir " << filename << std::endl;
    return NULL;
  }

  // 2-4. Taille : aller à la fin, lire la position, revenir au début
  fseek( f, 0, SEEK_END );
  long nBytes = ftell( f );
  fseek( f, 0, SEEK_SET );
  *length = (unsigned long) nBytes / sizeof(double);

  // Allocation
  double *data = (double *) malloc( (*length) * sizeof( double ) );
  if ( data == NULL ) {
    fclose(f);
    return NULL;
  }

  // 5. Lecture
  size_t nRead = fread( data, sizeof( double ), *length, f );
  fclose( f );
  if (nRead != *length){
    free(data);
    return NULL;
  }

  return data;
}

int write_buff_dump(double* buff, const int n_buff, double* buff_dump, const int n_buff_dump, int* ind_dump) {
  int i = 0;
  for (i = 0; i < n_buff; i++) 
  {
    if (*ind_dump < n_buff_dump) 
    {
      buff_dump[*ind_dump] = buff[i];
      (*ind_dump)++;
    } else 
    {
      break;
    }
  }
  return i;
}

int writeBinaryFile( const char *filename, double *data, int n )
{
  FILE *f = fopen( filename, "wb" );
  if ( f == NULL ) {
    std::cerr << "Erreur : impossible de créer " << filename << std::endl;
    return -1;
  }
  size_t nWritten = fwrite( data, sizeof( double ), n, f );
  fclose( f );
  std::cout << nWritten << " échantillons écrits dans " << filename << std::endl;
  return 0;
}

void autocorr( double *x, int Nx, double *y, int Ny ){
  for (int n = 0 ; n < Ny ; n++ ){
    y[n] = 0;
    // Compute the correlation
    for (int k = n ; k < Nx ; k++){
      y[n] = y[n] + x[k] * x[k - n];
    }
  }
}

// Retourne f0 (Hz) en cherchant le max de l'autocorrélation y (Ny lags)
// pour un lag compris dans [fs/F0_MAX, fs/F0_MIN]. Retourne 0 si non détectée.
double find_f0( double *y, int Ny, double fs )
{
  if ( y[0] < 1e-6 ) return 0.0;              // silence : pas d'énergie

  int nmin = (int)( fs / F0_MAX );
  int nmax = (int)( fs / F0_MIN );
  if ( nmax > Ny - 1 ) nmax = Ny - 1;
  if ( nmin >= nmax ) return 0.0;             // buffer trop court pour la plage

  int T0 = nmin;
  for ( int n = nmin; n <= nmax; n++ )        // max dans la plage autorisée
    if ( y[n] > y[T0] )
      T0 = n;

  return fs / T0;
}

/* ---- Memory-related functions ----------- */

double *dgetmem(int leng)
{
    return ( (double *)getmem(leng, sizeof(double)) );
}

char *getmem(int leng, unsigned size)
{
    char *p = NULL;

    if ((p = (char *)calloc(leng, size)) == NULL){
        fprintf(stderr, "Memory allocation error !\n");
        exit(3);
    }
    return (p);
}

// Variables used by FFT functions
double *_sintbl = 0;
int maxfftsize = 0;

/* ---- FFT-related functions -------------- */

int get_nextpow2(int n)
{
  int k = 1;
  while (k < n){
    k *= 2;
  }

  return k;
}


/* fftr (Naohiro Isshiki Dec.1995) */

int fftr(double *x, double *y, const int m)
{
   int i, j;
   double *xp, *yp, *xq;
   double *yq;
   int mv2, n, tblsize;
   double xt, yt, *sinp, *cosp;
   double arg;

   mv2 = m / 2;

   /* separate even and odd  */
   xq = xp = x;
   yp = y;
   for (i = mv2; --i >= 0;) {
      *xp++ = *xq++;
      *yp++ = *xq++;
   }

   if (fft(x, y, mv2) == -1)    /* m / 2 point fft */
      return (-1);


   /***********************
   * SIN table generation *
   ***********************/

   if ((_sintbl == 0) || (maxfftsize < m)) {
      tblsize = m - m / 4 + 1;
      arg = PI / m * 2;
      if (_sintbl != 0)
         free(_sintbl);
      _sintbl = sinp = dgetmem(tblsize);
      *sinp++ = 0;
      for (j = 1; j < tblsize; j++)
         *sinp++ = sin(arg * (double) j);
      _sintbl[m / 2] = 0;
      maxfftsize = m;
   }
   //printf("Debug: m=%i, maxfftsize=%i\n",m,maxfftsize);

   n = maxfftsize / m;
   sinp = _sintbl;
   cosp = _sintbl + maxfftsize / 4;

   xp = x;
   yp = y;
   xq = xp + m;
   yq = yp + m;
   *(xp + mv2) = *xp - *yp;
   *xp = *xp + *yp;
   *(yp + mv2) = *yp = 0;

   for (i = mv2, j = mv2 - 2; --i; j -= 2) {
      ++xp;
      ++yp;
      sinp += n;
      cosp += n;
      yt = *yp + *(yp + j);
      xt = *xp - *(xp + j);
      *(--xq) = (*xp + *(xp + j) + *cosp * yt - *sinp * xt) * 0.5;
      *(--yq) = (*(yp + j) - *yp + *sinp * yt + *cosp * xt) * 0.5;
   }

   xp = x + 1;
   yp = y + 1;
   xq = x + m;
   yq = y + m;

   for (i = mv2; --i;) {
      *xp++ = *(--xq);
      *yp++ = -(*(--yq));
   }

   return (0);
}


/* ifftr (Naohiro Isshiki Dec.1995) */

int ifftr(double *x, double *y, const int l)
{
   int i;
   double *xp, *yp;

   fftr(x, y, l);

   xp = x;
   yp = y;
   i = l;
   while (i--) {
      *xp++ /= l;
      *yp++ /= -l;
   }

   return (0);
}


static int checkm(const int m)
{
   int k;

   for (k = 4; k <= m; k <<= 1) {
      if (k == m)
         return (0);
   }
   fprintf(stderr, "fft : m must be a integer of power of 2! (m=%i)\n",m);

   return (-1);
}


/* fft (Naohiro Isshiki Dec.1995) */

int fft(double *x, double *y, const int m)
{
   int j, lmx, li;
   double *xp, *yp;
   double *sinp, *cosp;
   int lf, lix, tblsize;
   int mv2, mm1;
   double t1, t2;
   double arg;
   int checkm(const int);

   /**************
   * RADIX-2 FFT *
   **************/

   if (checkm(m))
      return (-1);

   /***********************
   * SIN table generation *
   ***********************/

   if ((_sintbl == 0) || (maxfftsize < m)) {
      tblsize = m - m / 4 + 1;
      arg = PI / m * 2;
      if (_sintbl != 0)
         free(_sintbl);
      _sintbl = sinp = dgetmem(tblsize);
      *sinp++ = 0;
      for (j = 1; j < tblsize; j++)
         *sinp++ = sin(arg * (double) j);
      _sintbl[m / 2] = 0;
      maxfftsize = m;
   }

   lf = maxfftsize / m;
   lmx = m;

   for (;;) {
      lix = lmx;
      lmx /= 2;
      if (lmx <= 1)
         break;
      sinp = _sintbl;
      cosp = _sintbl + maxfftsize / 4;
      for (j = 0; j < lmx; j++) {
         xp = &x[j];
         yp = &y[j];
         for (li = lix; li <= m; li += lix) {
            t1 = *(xp) - *(xp + lmx);
            t2 = *(yp) - *(yp + lmx);
            *(xp) += *(xp + lmx);
            *(yp) += *(yp + lmx);
            *(xp + lmx) = *cosp * t1 + *sinp * t2;
            *(yp + lmx) = *cosp * t2 - *sinp * t1;
            xp += lix;
            yp += lix;
         }
         sinp += lf;
         cosp += lf;
      }
      lf += lf;
   }

   xp = x;
   yp = y;
   for (li = m / 2; li--; xp += 2, yp += 2) {
      t1 = *(xp) - *(xp + 1);
      t2 = *(yp) - *(yp + 1);
      *(xp) += *(xp + 1);
      *(yp) += *(yp + 1);
      *(xp + 1) = t1;
      *(yp + 1) = t2;
   }

   /***************
   * bit reversal *
   ***************/
   j = 0;
   xp = x;
   yp = y;
   mv2 = m / 2;
   mm1 = m - 1;
   for (lmx = 0; lmx < mm1; lmx++) {
      if ((li = lmx - j) < 0) {
         t1 = *(xp);
         t2 = *(yp);
         *(xp) = *(xp + li);
         *(yp) = *(yp + li);
         *(xp + li) = t1;
         *(yp + li) = t2;
      }
      li = mv2;
      while (li <= j) {
         j -= li;
         li /= 2;
      }
      j += li;
      xp = x + j;
      yp = y + j;
   }

   return (0);
}


/* ifft (Naohiro Isshiki Dec.1995) */

int ifft(double *x, double *y, const int m)
{
   int i;

   if (fft(y, x, m) == -1)
      return (-1);

   for (i = m; --i >= 0; ++x, ++y) {
      *x /= m;
      *y /= m;
   }

   return (0);
}


/* ---- Hanning window --------------------- */

static double *hanning(double *w, const int leng)
{
  int i;
  double arg;
  double *p;

  arg = 2*PI / (leng - 1);
  for (p = w, i = 0; i < leng; i++)
    *p++ = 0.5 * (1 - cos(i * arg));

  return (w);
}

// DFT de x (N échantillons) sur nfft points, puis extraction des fréquences et
// amplitudes des nHarm premières harmoniques de f0. Retourne le nb trouvé.
int analyse_harmonics( double *x, int N, double f0, double fs, int nfft,
                       double *re, double *im, double *mag,
                       double *harmFreq, double *harmAmp, int nHarm )
{
  // Signal + zero-padding
  for ( int i = 0; i < nfft; i++ ) {
    re[i] = ( i < N ) ? x[i] : 0.0;
    im[i] = 0.0;
  }
  fftr( re, im, nfft );

  // Module normalisé
  for ( int k = 0; k <= nfft / 2; k++ )
    mag[k] = sqrt( re[k] * re[k] + im[k] * im[k] ) / nfft;

  for ( int h = 0; h < nHarm; h++ ) { harmFreq[h] = 0.0; harmAmp[h] = 0.0; }
  if ( f0 <= 0.0 ) return 0;

  int nFound = 0;
  for ( int h = 1; h <= nHarm; h++ ) {
    int kh = (int) round( h * f0 * nfft / fs );
    if ( kh + 2 > nfft / 2 ) break;          
    int kmax = kh;                              
    for ( int k = kh - 2; k <= kh + 2; k++ )
      if ( k > 0 && mag[k] > mag[kmax] ) kmax = k;
    harmFreq[h - 1] = kmax * fs / nfft;
    harmAmp[h - 1]  = 2.0 * mag[kmax];              // x2 : amplitude du cosinus
    nFound++;
  }
  return nFound;
}



int inout( void *outputBuffer, void *inputBuffer, unsigned int nBufferFrames,
           double streamTime, RtAudioStreamStatus status, void *data )
{
  // Since the number of input and output channels is equal, we can do
  // a simple buffer copy operation here.
  if ( status ) std::cout << "Stream over/underflow detected." << std::endl;

  if ( streamTime >= streamTimePrintTime ) {
    std::cout << "streamTime = " << streamTime << std::endl;
    streamTimePrintTime += streamTimePrintIncrement;
  }

  UserData *ud     = (UserData *) data;
  MY_TYPE  *micIn  = (MY_TYPE *) inputBuffer;
  MY_TYPE  *outBuf = (MY_TYPE *) outputBuffer;
  (void) micIn;

  // 1. Remplissage du buffer d'entrée mono
  for ( unsigned int i = 0; i < nBufferFrames; i++ ) {
    if (USE_FILE){
      ud->in[i] = ud->fileData[ud->readIndex];
      ud->readIndex++;
      if ( ud->readIndex >= ud->fileLength ) ud->readIndex = 0;
    }
    else {
      ud->in[i] = micIn[i * ud->nChannels];
    }
  }

  // 2. Autocorrélation et f0
  ud->Ny = nBufferFrames;
  autocorr( ud->in, nBufferFrames, ud->acorr, ud->Ny );
  double f0 = find_f0( ud->acorr, ud->Ny, ud->fs );
  write_buff_dump( &f0, 1, ud->dumpF0, ud->nDumpF0, &ud->indDumpF0 );

  // 3. Analyse harmonique
  analyse_harmonics( ud->in, nBufferFrames, f0, ud->fs, ud->nfft,
                     ud->re, ud->im, ud->mag, ud->harmFreq, ud->harmAmp, N_HARM );

  // Copie du spectre et des harmoniques d'UNE seule trame (affichées dans main)
  if ( ud->frameCount == ud->frameToDump ) {
    for ( int k = 0; k <= ud->nfft / 2; k++ ) ud->dumpSpec[k] = ud->mag[k];
    for ( int h = 0; h < N_HARM; h++ ) {
      ud->dumpHarmFreq[h] = ud->harmFreq[h];
      ud->dumpHarmAmp[h]  = ud->harmAmp[h];
    }
    ud->dumpF0Frame = f0;
  }
  ud->frameCount++;

  // 4. Traitement
  for ( unsigned int i = 0; i < nBufferFrames; i++ )
    ud->out[i] = 1*ud->in[i];

  // 5. Envoi vers la carte son
  for ( unsigned int i = 0; i < nBufferFrames; i++ )
    for ( unsigned int c = 0; c < ud->nChannels; c++ )
      outBuf[i * ud->nChannels + c] = ud->out[i];

  // 6. Enresigtrement du dump in et dump out
  write_buff_dump( ud->in, nBufferFrames, ud->dumpIn, ud->nDump, &ud->indDumpIn );
  write_buff_dump( ud->out, nBufferFrames, ud->dumpOut, ud->nDump, &ud->indDumpOut );
  return 0;
}

int main( int argc, char *argv[] )
{
  unsigned int channels, fs, oDevice = 0, iDevice = 0, iOffset = 0, oOffset = 0;
  UserData userData;

  // Minimal command-line checking
  if (argc < 3 || argc > 7 ) usage();

  userData.fileData = loadBinaryFile( FILENAME, &userData.fileLength );
  if ( userData.fileData == NULL ) exit( 1 );
  userData.readIndex = 0;
  std::cout << "Fichier chargé : " << userData.fileLength << " échantillons" << std::endl;

  RtAudio adac;
  std::vector<unsigned int> deviceIds = adac.getDeviceIds();
  if ( deviceIds.size() < 1 ) {
    std::cout << "\nNo audio devices found!\n";
    exit( 1 );
  }

  channels = (unsigned int) atoi(argv[1]);
  fs = (unsigned int) atoi(argv[2]);
  if ( argc > 3 )
    iDevice = (unsigned int) atoi(argv[3]);
  if ( argc > 4 )
    oDevice = (unsigned int) atoi(argv[4]);
  if ( argc > 5 )
    iOffset = (unsigned int) atoi(argv[5]);
  if ( argc > 6 )
    oOffset = (unsigned int) atoi(argv[6]);

  userData.nDump      = DUMP_SECONDS * fs;
  userData.dumpIn     = (double *) calloc( userData.nDump, sizeof( double ) );
  userData.dumpOut    = (double *) calloc( userData.nDump, sizeof( double ) );
  userData.indDumpIn  = 0;
  userData.indDumpOut = 0;
  if ( userData.dumpIn == NULL || userData.dumpOut == NULL ) exit( 1 );

  // Let RtAudio print messages to stderr.
  adac.showWarnings( true );

  // Set the same number of channels for both input and output.
  unsigned int bufferFrames = BUFFER_FRAMES;
  RtAudio::StreamParameters iParams, oParams;
  iParams.nChannels = channels;
  iParams.firstChannel = iOffset;
  oParams.nChannels = channels;
  oParams.firstChannel = oOffset;

  if ( iDevice == 0 )
    iParams.deviceId = adac.getDefaultInputDevice();
  else {
    if ( iDevice >= deviceIds.size() )
      iDevice = getDeviceIndex( adac.getDeviceNames(), true );
    iParams.deviceId = deviceIds[iDevice];
  }
  if ( oDevice == 0 )
    oParams.deviceId = adac.getDefaultOutputDevice();
  else {
    if ( oDevice >= deviceIds.size() )
      oDevice = getDeviceIndex( adac.getDeviceNames() );
    oParams.deviceId = deviceIds[oDevice];
  }
  
  RtAudio::StreamOptions options;
  //options.flags |= RTAUDIO_NONINTERLEAVED;

  userData.nChannels    = channels;
  userData.fs           = fs;
  userData.bufferFrames = bufferFrames;
  userData.bufferBytes  = bufferFrames * channels * sizeof( MY_TYPE );
  if ( adac.openStream( &oParams, &iParams, FORMAT, fs, &bufferFrames, &inout, (void *)&userData, &options ) ) {
    goto cleanup;
  }

  if ( adac.isStreamOpen() == false ) goto cleanup;

  // openStream() peut avoir modifié bufferFrames : mise à jour de la structure
  userData.bufferFrames = bufferFrames;
  userData.bufferBytes  = bufferFrames * channels * sizeof( MY_TYPE );

  userData.in  = (double *) calloc( bufferFrames, sizeof( double ) );
  userData.out = (double *) calloc( bufferFrames, sizeof( double ) );

  userData.Ny    = bufferFrames;                                       // Ny <= Nx !
  userData.acorr = (double *) calloc( userData.Ny, sizeof( double ) );

  userData.nDumpF0   = DUMP_SECONDS * fs / bufferFrames + 1;   // nb de buffers en DUMP_SECONDS
  userData.dumpF0    = (double *) calloc( userData.nDumpF0, sizeof( double ) );
  userData.indDumpF0 = 0;

  userData.nfft         = get_nextpow2( bufferFrames );
  userData.re           = (double *) calloc( userData.nfft, sizeof( double ) );
  userData.im           = (double *) calloc( userData.nfft, sizeof( double ) );
  userData.mag          = (double *) calloc( userData.nfft / 2 + 1, sizeof( double ) );
  userData.harmFreq     = (double *) calloc( N_HARM, sizeof( double ) );
  userData.harmAmp      = (double *) calloc( N_HARM, sizeof( double ) );
  userData.dumpSpec     = (double *) calloc( userData.nfft / 2 + 1, sizeof( double ) );
  userData.dumpHarmFreq = (double *) calloc( N_HARM, sizeof( double ) );
  userData.dumpHarmAmp  = (double *) calloc( N_HARM, sizeof( double ) );
  userData.frameCount   = 0;
  userData.frameToDump  = (int)( T_DUMP * fs / bufferFrames );
  userData.dumpF0Frame  = 0.0;

  // Premier appel à vide : fftr alloue sa table de sinus au 1er appel.
  fftr( userData.re, userData.im, userData.nfft );

  if ( userData.in == NULL || userData.out == NULL ) goto cleanup;

  // Test RtAudio functionality for reporting latency.
  std::cout << "\nStream latency = " << adac.getStreamLatency() << " frames" << std::endl;

  if ( adac.startStream() ) goto cleanup;

  char input;
  std::cout << "\nRunning ... press <enter> to quit (buffer frames = " << bufferFrames << ").\n";
  std::cin.get(input);

  // Stop the stream.
  if ( adac.isStreamRunning() )
    adac.stopStream();

  writeBinaryFile( DUMP_IN_FILENAME, userData.dumpIn, userData.indDumpIn );
  writeBinaryFile( DUMP_OUT_FILENAME, userData.dumpOut, userData.indDumpOut );
  writeBinaryFile( DUMP_IN_F0, userData.dumpF0, userData.indDumpF0 );
  writeBinaryFile( DUMP_SPEC_FILENAME, userData.dumpSpec, userData.nfft / 2 + 1 );
  std::cout << "\nTrame " << userData.frameToDump << " (t = "
            << (double) userData.frameToDump * bufferFrames / fs << " s), nfft = "
            << userData.nfft << ", f0 = " << userData.dumpF0Frame << " Hz" << std::endl;
  for ( int h = 0; h < N_HARM; h++ ) {
    if ( userData.dumpHarmAmp[h] == 0.0 ) break;
    std::cout << "  h" << h + 1 << " : f = " << userData.dumpHarmFreq[h]
              << " Hz, A = " << userData.dumpHarmAmp[h] << std::endl;
  }

cleanup:
  if ( adac.isStreamOpen() ) adac.closeStream();

  free( userData.fileData );
  free( userData.in );
  free( userData.out );
  free( userData.dumpIn );
  free( userData.dumpOut );
  free( userData.acorr );    free( userData.dumpF0 );
  free( userData.re );       free( userData.im );         free( userData.mag );
  free( userData.harmFreq ); free( userData.harmAmp );
  free( userData.dumpSpec ); free( userData.dumpHarmFreq ); free( userData.dumpHarmAmp );

  return 0;
}

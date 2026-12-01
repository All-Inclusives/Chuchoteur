/* Chuchoteur — moteur Pocket TTS en WebAssembly.
 *
 * Enveloppe le client tts-web (MIT, idle-intelligence) avec la configuration
 * francaise : poids GGUF Q8_0 francais, tokenizer francais et voix estelle,
 * tous pris a la revision 4e1e0a3 de Kyutai (celle que pin le paquet
 * pocket-tts 3.3.0 utilise cote Python).
 */
import { Lecteur } from './player.js';
import { TtsClient } from './tts-client.js';

const MODELE = 'https://huggingface.co/idle-intelligence/pocket-tts-gguf/resolve/main';
const VOIX = 'https://huggingface.co/kyutai/pocket-tts-without-voice-cloning/resolve/4e1e0a3e611c51c0b4ed8174fc10f32a54644303';

export class Chuchoteur {
  constructor({ onStatus = () => {}, onProgress = () => {}, onError = () => {} } = {}) {
    this.onStatus = onStatus;
    this.onProgress = onProgress;
    this.onError = onError;
    this.client = null;
    this.lecteur = null;
    this.pret = false;
    this.enCours = false;
    this.historiqueRtf = [];
  }

  /** Pre-tampon adapte au debit mesure : plus la generation est juste, plus on
   *  attend avant de demarrer la lecture, pour ne jamais trouer le son. */
  seuilPrebuffer() {
    if (!this.historiqueRtf.length) return 1000;
    const recents = this.historiqueRtf.slice(-3);
    const moyenne = recents.reduce((a, b) => a + b, 0) / recents.length;
    if (moyenne < 1.0) return 2000;
    if (moyenne < 1.2) return 1000;
    if (moyenne < 1.6) return 500;
    return 250;
  }

  async demarrer() {
    if (this.pret) return;

    this.onStatus('Chargement du module WebAssembly…');
    this.client = new TtsClient({
      workerUrl: new URL('./worker.js', import.meta.url),
      modelUrl: `${MODELE}/languages/french/pocket-tts-q8_0.gguf`,
      tokenizerUrl: `${MODELE}/languages/french/tokenizer.model`,
      voiceBaseUrl: `${VOIX}/languages/french/embeddings`,
      language: 'french',
      onStatus: (texte, pret, progression) => {
        this.onStatus(texte, progression);
      },
      onError: (erreur) => this.onError(erreur),
      onProgress: (etape, total) => this.onProgress(etape, total),
    });

    const infos = await this.client.init();
    this.lecteur = new Lecteur(infos.sampleRate || 24000);

    // La voix doit etre demandee apres avoir installe l'ecouteur : le worker
    // peut repondre tres vite sur une seconde visite (voix deja en cache).
    const voixPrete = new Promise((resolve, reject) => {
      const delai = setTimeout(() => reject(new Error('voix non chargée (délai dépassé)')), 120000);
      this.client.onVoiceLoaded = (nom) => {
        clearTimeout(delai);
        resolve(nom);
      };
    });
    this.client.loadVoice('estelle');
    await voixPrete;

    this.pret = true;
    this.onStatus('Moteur prêt (estelle, français)');
  }

  /** Lit un texte et renvoie les mesures du banc d'essai. */
  async lire(texte) {
    if (!this.pret) await this.demarrer();
    if (this.enCours) return null;

    this.enCours = true;
    const prebufferMs = this.seuilPrebuffer();
    await this.lecteur.preparer();

    const debit = this.lecteur.sampleRate;
    const attente = [];
    const debut = performance.now();
    let attenteS = 0;
    let demarre = false;
    let premierMorceau = null;
    let morceaux = 0;

    const vider = () => {
      demarre = true;
      for (const morceau of attente) this.lecteur.pousser(morceau);
      attente.length = 0;
    };

    this.client.onChunk = (pcm) => {
      if (premierMorceau === null) premierMorceau = performance.now() - debut;
      morceaux += 1;
      if (demarre) {
        this.lecteur.pousser(pcm);
        return;
      }
      attente.push(pcm);
      attenteS += pcm.length / debit;
      if (attenteS * 1000 >= prebufferMs) vider();
    };

    const fin = new Promise((resolve) => {
      this.client.onDone = () => resolve();
    });

    this.client.generate(texte, 0.7);

    await fin;
    const generationMs = performance.now() - debut;
    if (!demarre) vider();
    await this.lecteur.attendre();

    const rtf = Number((this.lecteur.duree / (generationMs / 1000)).toFixed(2));
    this.historiqueRtf.push(rtf);
    if (this.historiqueRtf.length > 5) this.historiqueRtf.shift();

    const mesures = {
      generation_ms: Math.round(generationMs),
      premier_son_ms: Math.round(premierMorceau ?? 0),
      premier_son_audio_ms: Math.round(this.lecteur.premierSon ?? 0),
      audio_s: Number(this.lecteur.duree.toFixed(2)),
      tampons: morceaux,
      prebuffer_ms: prebufferMs,
      retards: this.lecteur.retards,
      rtf,
    };
    this.enCours = false;
    return mesures;
  }

  arreter() {
    this.enCours = false;
    if (this.lecteur) this.lecteur.arreter();
  }
}

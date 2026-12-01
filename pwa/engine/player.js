/* Lecture audio en streaming pour la PWA.
 *
 * Les morceaux PCM (Float32, 24 kHz) arrivent au fil de la generation : on les
 * programme bout a bout sur l'horloge de l'AudioContext, ce qui donne du son
 * avant la fin de la synthese. Les mesures (premier son, duree reellement
 * planifiee) servent au banc d'essai.
 */
export class Lecteur {
  constructor(sampleRate = 24000) {
    this.sampleRate = sampleRate;
    this.ctx = null;
    this.gain = null;
    this.nextTime = 0;
    this.debut = 0;
    this.duree = 0;
    this.tampons = 0;
    this.premierSon = null;
  }

  async preparer() {
    if (!this.ctx) {
      this.ctx = new AudioContext();
      this.gain = this.ctx.createGain();
      this.gain.gain.value = 1;
      this.gain.connect(this.ctx.destination);
    }
    if (this.ctx.state === 'suspended') await this.ctx.resume();
    // L'horloge de depart est posee au premier morceau, pas ici : entre la
    // preparation et le premier son il peut s'ecouler le pre-tampon (~1 s).
    this.nextTime = 0;
    this.debut = performance.now();
    this.duree = 0;
    this.tampons = 0;
    this.retards = 0;
    this.premierSon = null;
  }

  /** @param {Float32Array} pcm */
  pousser(pcm) {
    if (!this.ctx || !pcm || pcm.length === 0) return;
    const tampon = this.ctx.createBuffer(1, pcm.length, this.sampleRate);
    tampon.copyToChannel(pcm, 0);
    const source = this.ctx.createBufferSource();
    source.buffer = tampon;
    source.connect(this.gain);
    if (!this.nextTime) this.nextTime = this.ctx.currentTime + 0.08;
    // Un morceau en retard = la lecture a rattrape la generation : trou audible.
    if (this.nextTime < this.ctx.currentTime - 0.005) this.retards += 1;
    const depart = Math.max(this.nextTime, this.ctx.currentTime + 0.02);
    source.start(depart);
    this.nextTime = depart + tampon.duration;
    if (this.premierSon === null) this.premierSon = performance.now() - this.debut;
    this.duree += tampon.duration;
    this.tampons += 1;
  }

  /** Attend la fin de la file audio (ou l'arret). */
  async attendre() {
    if (!this.ctx) return;
    const reste = this.nextTime - this.ctx.currentTime;
    if (reste > 0) await new Promise((r) => setTimeout(r, reste * 1000 + 80));
  }

  arreter() {
    if (!this.ctx) return;
    this.nextTime = this.ctx.currentTime;
    this.ctx.suspend().catch(() => {});
    this.ctx.close().catch(() => {});
    this.ctx = null;
    this.gain = null;
  }
}

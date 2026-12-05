class PcmCapture extends AudioWorkletProcessor {
  phase = 0;
  sum = 0;
  index = 0;
  frame = new ArrayBuffer(4800);
  view = new DataView(this.frame);
  active = true;

  constructor() {
    super();
    this.port.onmessage = ({ data }) => {
      if (data !== "flush") return;
      this.active = false;
      this.emit();
      this.port.postMessage("flushed");
    };
  }

  emit() {
    if (!this.index) return;
    const frame = this.index === this.frame.byteLength ? this.frame : this.frame.slice(0, this.index);
    this.port.postMessage(frame, [frame]);
    this.frame = new ArrayBuffer(4800);
    this.view = new DataView(this.frame);
    this.index = 0;
  }

  process(inputs) {
    const channel = inputs[0]?.[0];
    if (!channel || !this.active) return true;

    for (const sample of channel) {
      // Weight each input sample by the fraction covered by the output sample.
      let weight = 24000;
      while (weight > 0) {
        const part = Math.min(weight, sampleRate - this.phase);
        this.sum += sample * part;
        this.phase += part;
        weight -= part;
        if (this.phase !== sampleRate) continue;

        const value = Math.max(-1, Math.min(1, this.sum / sampleRate));
        this.view.setInt16(this.index, Math.round(value < 0 ? value * 32768 : value * 32767), true);
        this.index += 2;
        this.phase = 0;
        this.sum = 0;
        if (this.index === this.frame.byteLength) this.emit();
      }
    }
    return true;
  }
}

registerProcessor("pcm-capture", PcmCapture);

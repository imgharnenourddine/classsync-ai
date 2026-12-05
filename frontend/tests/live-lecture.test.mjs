import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";
import { applyCorrection, applyFinal, emptyTranscript, transcriptStartAt } from "../features/lectures/transcript.ts";

const row = { id: "segment", seq: 3, start_ms: 100, end_ms: 300, text: "VLAN", version: 1 };

test("an out-of-order correction survives duplicate and older final events", () => {
  const corrected = applyCorrection(emptyTranscript(), { seq: 3, text: "VLAN trunk", version: 2 });
  const final = applyFinal(applyFinal(corrected, row), row);
  assert.equal(Object.values(final.rows).length, 1);
  assert.equal(final.rows[3].text, "VLAN trunk");
  assert.equal(final.rows[3].version, 2);
});

test("a delayed final cannot resurrect a deleted segment", () => {
  const final = applyFinal(emptyTranscript(), row);
  const deleted = applyCorrection(final, { seq: 3, version: 2, text: "", deleted: true });
  assert.deepEqual(applyFinal(deleted, row).rows, {});
});

for (const sampleRate of [16_000, 44_100, 48_000]) {
  test(`the worklet outputs 24 kHz mono PCM16 across ${sampleRate} Hz input blocks`, () => {
    let Processor;
    const messages = [];
    vm.runInNewContext(readFileSync(new URL("../public/pcm-capture.js", import.meta.url), "utf8"), {
      sampleRate,
      AudioWorkletProcessor: class {
        port = { postMessage: (data) => messages.push(data) };
      },
      registerProcessor: (_, processor) => { Processor = processor; },
    });
    const processor = new Processor();
    for (let offset = 0; offset < sampleRate; offset += 128) {
      const samples = new Float32Array(Math.min(128, sampleRate - offset)).fill(-0.5);
      processor.process([[samples]]);
    }
    processor.port.onmessage({ data: "flush" });
    assert.equal(messages.pop(), "flushed");
    assert.equal(messages.reduce((total, frame) => total + frame.byteLength, 0), 48_000);
    for (const frame of messages) {
      assert.ok(frame.byteLength <= 32768);
      assert.equal(frame.byteLength % 2, 0);
      const bytes = new Uint8Array(frame);
      assert.deepEqual(Array.from(bytes.slice(0, 2)), [0, 192]);
    }
  });
}

test("review markers can return to a transcript offset inside a segment", () => {
  const first = applyFinal(emptyTranscript(), row);
  const state = applyFinal(first, { ...row, seq: 4, start_ms: 300, end_ms: 500 });
  assert.equal(transcriptStartAt(state, 150), 100);
  assert.equal(transcriptStartAt(state, 300), 300);
  assert.equal(transcriptStartAt(state, 501), undefined);
});

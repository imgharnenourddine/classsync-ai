import { lectureSocketUrl, sendControl } from "@/services/lecture-socket";

export async function prepareMicrophone(signal: AbortSignal) {
  if (!navigator.mediaDevices?.getUserMedia || !globalThis.AudioContext) {
    throw new Error("Microphone capture requires a supported browser on HTTPS or localhost.");
  }

  const context = new AudioContext();
  let stream: MediaStream | undefined;
  const dispose = () => {
    stream?.getTracks().forEach((track) => track.stop());
    if (context.state !== "closed") void context.close().catch(() => {});
  };
  signal.addEventListener("abort", dispose, { once: true });

  try {
    const resumed = context.resume();
    // Handle a failure even if the browser's permission prompt is still open.
    void resumed.catch(() => {});
    stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1 }, video: false });
    signal.throwIfAborted();
    if (!context.audioWorklet) throw new Error("This browser does not support microphone processing.");
    await Promise.all([resumed, context.audioWorklet.addModule("/pcm-capture.js")]);
    signal.throwIfAborted();
    const source = context.createMediaStreamSource(stream);
    const processor = new AudioWorkletNode(context, "pcm-capture", {
      channelCount: 1,
      channelCountMode: "explicit",
    });
    return { source, processor, context, stream, dispose };
  } catch (error) {
    dispose();
    if (error instanceof DOMException && error.name === "NotAllowedError") {
      throw new Error("Microphone access was denied. Allow it in your browser and try again.");
    }
    throw error;
  }
}

export type PreparedMicrophone = Awaited<ReturnType<typeof prepareMicrophone>>;

export function openCapture({
  id, token, microphone, signal, onLost,
}: {
  id: string;
  token: string;
  microphone: PreparedMicrophone;
  signal: AbortSignal;
  onLost: (message: string) => void;
}): Promise<{ offset: number; stop: () => Promise<void> }> {
  signal.throwIfAborted();
  return new Promise((resolve, reject) => {
    const socket = new WebSocket(lectureSocketUrl(id, true));
    const { source, processor, context, stream, dispose } = microphone;
    let started = false;
    let failure = "";
    let stopResolve: (() => void) | undefined;
    let stopReject: ((error: Error) => void) | undefined;
    let stopPromise: Promise<void> | undefined;
    let stopTimer: ReturnType<typeof setTimeout> | undefined;
    const readyTimer = setTimeout(() => {
      failure = "The server did not acknowledge microphone capture.";
      socket.close();
    }, 12_000);

    const abort = () => socket.close();
    signal.addEventListener("abort", abort, { once: true });
    for (const track of stream.getAudioTracks()) {
      track.addEventListener("ended", () => {
        failure = "The microphone was disconnected. Reconnect it and resume capture.";
        socket.close();
      }, { once: true });
    }

    socket.onopen = () => {
      sendControl(socket, { type: "auth", token });
      sendControl(socket, { type: "audio.start", format: "pcm_s16le", sample_rate: 24_000, channels: 1 });
    };

    processor.port.onmessage = ({ data }) => {
      if (socket.readyState !== WebSocket.OPEN) return;
      if (data === "flushed") {
        sendControl(socket, { type: "audio.stop" });
        return;
      }
      if (!(data instanceof ArrayBuffer)) return;
      if (socket.bufferedAmount > 384_000) {
        failure = "The audio connection fell behind. Resume capture when the connection improves.";
        socket.close();
        return;
      }
      socket.send(data);
    };

    function stop() {
      stopPromise ??= new Promise<void>((resolve, reject) => {
        if (socket.readyState !== WebSocket.OPEN) {
          reject(new Error("The audio connection already closed."));
          return;
        }
        stopResolve = resolve;
        stopReject = reject;
        processor.port.postMessage("flush");
        stopTimer = setTimeout(() => {
          failure = "The server did not finish processing the last audio.";
          socket.close();
        }, 45_000);
      });
      return stopPromise;
    }

    socket.onmessage = ({ data }) => {
      let message;
      try { message = JSON.parse(String(data)); } catch { return; }
      if (message?.type === "error") failure = message.data?.message ?? "Microphone capture failed.";
      if (started || message?.type !== "audio.started" || !Number.isInteger(message.offset_ms)) return;
      clearTimeout(readyTimer);
      try {
        source.connect(processor).connect(context.destination);
        started = true;
        resolve({ offset: message.offset_ms, stop });
      } catch {
        failure = "Could not start processing the microphone.";
        socket.close();
      }
    };

    socket.onclose = ({ code }) => {
      signal.removeEventListener("abort", abort);
      clearTimeout(readyTimer);
      clearTimeout(stopTimer);
      dispose();
      const error = new Error(failure || "The audio connection closed. You can resume capture.");
      if (!started) reject(error);
      else if (stopResolve && code === 1000) stopResolve();
      else if (stopReject) stopReject(error);
      else if (!signal.aborted) onLost(error.message);
    };
  });
}

/** Fetches many tiles over few connections, nearest first, and forgets what is no longer wanted. */

export type Role = "c" | "h" | "n";
export type Got = { status: "data"; bytes: ArrayBuffer; layer: number } | { status: "none" } | { status: "failed" };

interface Wanted {
  body: string;
  key: string;
  priority: number;
  frame: number;
  done: (g: Got) => void;
}

const STREAMS = 4;
const BATCH = 14;

export class TileLoader {
  private wanted = new Map<string, Wanted>();
  private flying = new Map<string, Wanted>();
  private streams = 0;
  private frame = 0;
  failures = 0;
  /** Called whenever something arrives, so that a resting picture is drawn again. */
  onArrive: () => void = () => {};

  constructor(private base: string) {}

  get busy(): number {
    return this.wanted.size + this.flying.size;
  }

  /** Ask for a tile, or repeat the wish; wishes not repeated each frame lapse. */
  ask(body: string, role: Role, z: number, x: number, y: number, priority: number, done: (g: Got) => void): void {
    const key = `${role}.${z}.${x}.${y}`;
    const id = `${body}/${key}`;
    if (this.flying.has(id)) return;
    const w = this.wanted.get(id);
    if (w) {
      w.priority = priority;
      w.frame = this.frame;
    } else this.wanted.set(id, { body, key, priority, frame: this.frame, done });
  }

  /** Once per frame, after all wishes are in. */
  pump(): void {
    for (const [id, w] of this.wanted) if (w.frame < this.frame - 2) this.wanted.delete(id);
    this.frame++;
    this.launch();
  }

  /** Also called when a stream ends, so that a computer drawing few pictures a second still loads at full speed. */
  private launch(): void {
    while (this.streams < STREAMS && this.wanted.size > 0) {
      const all = [...this.wanted.entries()].sort((a, b) => b[1].priority - a[1].priority);
      const body = all[0]![1].body;
      const batch = all.filter(([, w]) => w.body === body).slice(0, BATCH);
      for (const [id, w] of batch) {
        this.wanted.delete(id);
        this.flying.set(id, w);
      }
      this.streams++;
      void this.stream(body, batch).finally(() => {
        this.streams--;
        this.launch();
        this.onArrive();
      });
    }
  }

  private async stream(body: string, batch: [string, Wanted][]): Promise<void> {
    const left = new Set(batch.map((_, i) => i));
    const finish = (i: number, g: Got): void => {
      if (!left.delete(i)) return;
      const [id, w] = batch[i]!;
      this.flying.delete(id);
      if (g.status === "failed") this.failures++;
      w.done(g);
      this.onArrive();
    };
    try {
      const r = await fetch(`${this.base}/tiles/${body}/many?want=${batch.map(([, w]) => w.key).join(",")}`);
      if (!r.ok || !r.body) throw new Error(String(r.status));
      const reader = r.body.getReader();
      let kept = new Uint8Array(0);
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        const joined = new Uint8Array(kept.length + value.length);
        joined.set(kept);
        joined.set(value, kept.length);
        let at = 0;
        const view = new DataView(joined.buffer);
        while (joined.length - at >= 7) {
          const size = view.getUint32(at + 3, true);
          if (joined.length - at - 7 < size) break;
          const status = view.getUint8(at + 2);
          const i = view.getUint16(at, true);
          finish(i, status === 1 || status >= 16 ? { status: "data", layer: status >= 16 ? status - 16 : -1, bytes: joined.buffer.slice(at + 7, at + 7 + size) } : { status: status === 0 ? "none" : "failed" });
          at += 7 + size;
        }
        kept = joined.slice(at);
      }
    } catch {
      // whatever did not arrive is marked failed below and asked for again later
    }
    for (const i of [...left]) finish(i, { status: "failed" });
  }
}

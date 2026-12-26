/** Names written over the picture. Plain page elements, so that text is always sharp and clickable. */

export type LabelKind = "world" | "moon" | "place" | "site" | "craft" | "structure" | "real";

export interface Mark {
  id: string;
  kind: LabelKind;
  text: string;
  note?: string;
  x: number;
  y: number;
  /** Higher wins when two would overlap. */
  weight: number;
  dim?: number;
}

interface Tag {
  el: HTMLDivElement;
  text: string;
  note: string;
  width: number;
  shown: boolean;
  cls: string;
}

export class Labels {
  private tags = new Map<string, Tag>();
  onPick: (id: string, kind: LabelKind) => void = () => {};

  constructor(private layer: HTMLElement) {}

  /** Parts of the picture that something lies on: a name there would show through, or half of it. */
  covers: () => [number, number, number, number][] = () => [];
  private covered: [number, number, number, number][] = [];
  private coveredAt = 0;

  draw(marks: Mark[]): void {
    if (performance.now() - this.coveredAt > 300) {
      this.coveredAt = performance.now();
      this.covered = this.covers();
    }
    const taken = [...this.covered];
    const seen = new Set<string>();
    marks.sort((a, b) => b.weight - a.weight);
    for (const m of marks) {
      const tag = this.tags.get(m.id) ?? this.make(m);
      if (tag.text !== m.text || tag.note !== (m.note ?? "")) this.write(tag, m);
      const high = m.kind === "site" ? 40 : 18;
      const pin = m.kind === "site" || m.kind === "craft";
      const w = tag.width + 6;
      const rect: [number, number, number, number] = pin ? [m.x - w / 2, m.y - high - 14, w, high] : m.kind === "place" ? [m.x - w / 2, m.y - 9, w, high] : m.kind === "real" ? [m.x - 5, m.y - 9, w, high] : [m.x, m.y - 9, w + 12, high];
      const free = taken.every((t) => rect[0] > t[0] + t[2] || rect[0] + rect[2] < t[0] || rect[1] > t[1] + t[3] || rect[1] + rect[3] < t[1]);
      if (!free) continue;
      taken.push(rect);
      seen.add(m.id);
      tag.el.style.transform = `translate3d(${m.x.toFixed(1)}px,${m.y.toFixed(1)}px,0)`;
      if (!tag.shown) {
        tag.el.classList.add("on");
        tag.shown = true;
      }
    }
    for (const [id, t] of this.tags) {
      if (seen.has(id)) continue;
      if (t.shown) {
        t.el.classList.remove("on");
        t.shown = false;
      } else if (this.tags.size > 260) {
        t.el.remove();
        this.tags.delete(id);
      }
    }
  }

  private make(m: Mark): Tag {
    const el = document.createElement("div");
    el.className = `tag tag-${m.kind}`;
    el.dataset.id = m.id;
    const b = document.createElement("button");
    b.type = "button";
    b.tabIndex = -1;
    b.addEventListener("click", (e) => {
      e.stopPropagation();
      this.onPick(m.id, m.kind);
    });
    el.append(b);
    this.layer.append(el);
    const t: Tag = { el, text: "", note: "", width: 0, shown: false, cls: "" };
    this.write(t, m);
    this.tags.set(m.id, t);
    return t;
  }

  private write(t: Tag, m: Mark): void {
    const b = t.el.firstElementChild as HTMLButtonElement;
    b.textContent = m.text;
    if (m.note) {
      const s = document.createElement("small");
      s.textContent = m.note;
      b.append(s);
    }
    t.text = m.text;
    t.note = m.note ?? "";
    t.width = t.el.offsetWidth || m.text.length * 7;
  }

  clear(): void {
    for (const t of this.tags.values()) t.el.remove();
    this.tags.clear();
  }
}

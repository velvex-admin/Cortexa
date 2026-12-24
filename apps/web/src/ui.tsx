/** Small pieces used everywhere. */

import { X } from "lucide-react";
import { Component, type ButtonHTMLAttributes, type ReactNode, useEffect, useRef, useState } from "react";

export function Button({ kind = "plain", small, busy, children, className = "", ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { kind?: "plain" | "main" | "quiet" | "danger"; small?: boolean; busy?: boolean }) {
  return (
    <button type="button" className={`btn btn-${kind} ${small ? "btn-small" : ""} ${className}`} {...rest} aria-busy={busy} disabled={busy || rest.disabled}>
      {busy ? <span className="spin" /> : null}
      {children}
    </button>
  );
}

export function IconButton({ label, children, on, ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { label: string; on?: boolean }) {
  return (
    <button type="button" className={`icon ${on ? "on" : ""}`} aria-label={label} title={label} aria-pressed={on} {...rest}>
      {children}
    </button>
  );
}

export function Label({ kind }: { kind: string }) {
  const why = { Real: "Measured by instruments or read from a map", Calculated: "Worked out from real figures", Illustrative: "Drawn to look right, not measured", Entered: "Typed in by you; nothing has checked it" }[kind] ?? "";
  return (
    <span className={`label label-${kind.toLowerCase()}`} title={why}>
      {kind}
    </span>
  );
}

export function Slider({ label, unit, value, min, max, step, onChange, onDone }: { label: string; unit?: string; value: number; min: number; max: number; step: number; onChange: (v: number) => void; onDone?: (v: number) => void }) {
  return (
    <label className="slider">
      <span>{label}</span>
      <output>
        {Number(value.toFixed(3))}
        {unit ? <small> {unit}</small> : null}
      </output>
      <input type="range" min={min} max={max} step={step} value={value} style={{ "--at": `${((value - min) / (max - min || 1)) * 100}%` } as React.CSSProperties}
        onChange={(e) => onChange(+e.target.value)} onPointerUp={(e) => onDone?.(+e.currentTarget.value)} onKeyUp={(e) => onDone?.(+e.currentTarget.value)} />
    </label>
  );
}

/** Text that becomes a field when clicked. */
export function Rename({ value, onSave, as: Tag = "h2" }: { value: string; onSave: (v: string) => void; as?: "h1" | "h2" | "h3" }) {
  const [text, setText] = useState<string | null>(null);
  if (text === null)
    return (
      <Tag className="rename">
        <button type="button" onClick={() => setText(value)} title="Rename">
          {value}
        </button>
      </Tag>
    );
  const done = (): void => {
    if (text.trim() && text.trim() !== value) onSave(text.trim());
    setText(null);
  };
  return <input className="rename-field" autoFocus value={text} onChange={(e) => setText(e.target.value)} onBlur={done} onKeyDown={(e) => (e.key === "Enter" ? done() : e.key === "Escape" ? setText(null) : null)} aria-label="Name" />;
}

export function Dialog({ title, onClose, wide, children, foot }: { title: string; onClose: () => void; wide?: boolean; children: ReactNode; foot?: ReactNode }) {
  const box = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = box.current;
    if (d && !d.open) d.showModal();
  }, []);
  return (
    <dialog ref={box} className={`dialog ${wide ? "wide" : ""}`} onCancel={(e) => (e.preventDefault(), onClose())} onClick={(e) => e.target === box.current && onClose()}>
      <div className="dialog-in">
        <header>
          <h2>{title}</h2>
          <IconButton label="Close" onClick={onClose}>
            <X size={18} />
          </IconButton>
        </header>
        <div className="dialog-body">{children}</div>
        {foot ? <footer>{foot}</footer> : null}
      </div>
    </dialog>
  );
}

/** Asks for one line of text. */
export function Ask({ title, note, start = "", action, onDone, onClose, area }: { title: string; note?: string; start?: string; action: string; onDone: (v: string) => void | Promise<unknown>; onClose: () => void; area?: boolean }) {
  const [text, setText] = useState(start);
  const [busy, setBusy] = useState(false);
  const go = async (): Promise<void> => {
    if (!text.trim() || busy) return;
    setBusy(true);
    await onDone(text.trim());
    setBusy(false);
    onClose();
  };
  return (
    <Dialog title={title} onClose={onClose} foot={<><Button kind="quiet" onClick={onClose}>Cancel</Button><Button kind="main" busy={busy} onClick={() => void go()} disabled={!text.trim()}>{action}</Button></>}>
      {note ? <p className="muted">{note}</p> : null}
      {area ? <textarea autoFocus rows={5} value={text} onChange={(e) => setText(e.target.value)} aria-label={title} /> : <input autoFocus value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && void go()} aria-label={title} />}
    </Dialog>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <strong>{title}</strong>
      {children}
    </div>
  );
}

/** Keeps a fault in one panel from taking the whole page with it. */
export class Guard extends Component<{ name: string; children: ReactNode }, { fault: string | null }> {
  override state = { fault: null as string | null };
  static getDerivedStateFromError(e: unknown): { fault: string } {
    return { fault: e instanceof Error ? e.message : String(e) };
  }
  override render(): ReactNode {
    if (this.state.fault === null) return this.props.children;
    return (
      <div className="fault" role="alert">
        <b>{this.props.name} could not be shown</b>
        <p>This is a fault in Cortexa. Nothing of yours is lost, and the rest goes on.</p>
        <small>{this.state.fault}</small>
        <Button small onClick={() => this.setState({ fault: null })}>Try again</Button>
      </div>
    );
  }
}

export function Row({ name, children, label }: { name: ReactNode; children: ReactNode; label?: string }) {
  return (
    <div className="row">
      <dt>{name}</dt>
      <dd>
        {children}
        {label ? <Label kind={label} /> : null}
      </dd>
    </div>
  );
}

/** Closes a menu when the owner clicks elsewhere or presses Escape. */
export function useAway(onAway: () => void): React.RefObject<HTMLDivElement | null> {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const down = (e: PointerEvent): void => { if (!box.current?.contains(e.target as Element)) onAway(); };
    const key = (e: KeyboardEvent): void => { if (e.key === "Escape") { e.stopImmediatePropagation(); onAway(); } };
    const t = setTimeout(() => window.addEventListener("pointerdown", down), 0);
    window.addEventListener("keydown", key, true);
    return () => { clearTimeout(t); window.removeEventListener("pointerdown", down); window.removeEventListener("keydown", key, true); };
  }, []);
  return box;
}

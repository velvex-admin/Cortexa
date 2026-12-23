import { useQuery } from "@tanstack/react-query";
import type { Quantity, Report } from "./api";
import { get, query } from "./api";
import { place } from "./format";
import { game, useGame } from "./store";
import { Dialog, Label } from "./ui";
import { useHoldings, useWorlds } from "./worlds";

/** Two of the owner's places, side by side: the point of the game is that they differ. */
export function CompareSites() {
  const ids = useGame((s) => s.compareSites);
  const { data: held } = useHoldings();
  const { data: worlds } = useWorlds();
  const et = useGame((s) => Math.round((s.status?.time ?? 0) / 86400) * 86400);
  const pair = ids.map((i) => held?.places.find((p) => p.id === i)).filter((p) => p !== undefined);
  const { data, error } = useQuery({
    queryKey: ["compareSites", ids, et], enabled: pair.length === 2,
    queryFn: () => Promise.all(pair.map((s) => get<Report>(`/report?${query({ body: s.body, lat: s.latitude, lon: s.longitude, et })}`))),
  });
  if (pair.length !== 2) return null;
  const keys = [...new Map((data ?? []).flatMap((r) => r.quantities.map((q) => [q.key, q.name] as const)))];
  const find = (r: Report, k: string): Quantity | undefined => r.quantities.find((q) => q.key === k);
  return (
    <Dialog title="Two places, side by side" wide onClose={() => game().set({ compareSites: [] })}>
      {error ? <p className="bad">{error.message}</p> : !data ? <span className="spin" /> : (
        <table className="sites">
          <thead><tr><th />{pair.map((s) => <th key={s.id}>{s.name}<small>{worlds?.find((w) => w.id === s.body)?.name} · {place(s.latitude, s.longitude)}</small></th>)}</tr></thead>
          <tbody>{keys.map(([k, name]) => { const cells = data.map((r) => find(r, k)); const same = cells[0]?.text === cells[1]?.text; return <tr key={k} className={same ? "same" : ""}><th>{name}</th>{cells.map((q, i) => <td key={i}>{q ? <>{q.text} <Label kind={q.label} /></> : "–"}</td>)}</tr>; })}</tbody>
        </table>
      )}
    </Dialog>
  );
}

import { Engine, World } from "@cortexa/engine";
document.body.innerHTML = '<style>body{margin:0;background:#000;overflow:hidden}#c{position:absolute;inset:0;width:100vw;height:100vh}#l{position:absolute;inset:0;pointer-events:none;color:#fff;font:12px sans-serif}.tag{position:absolute;opacity:0}.tag.on{opacity:1}.tag button{background:none;border:0;color:#fff;font:12px sans-serif;transform:translate(0,-50%)}.tag-place button,.tag-site button{transform:translate(-50%,-50%)}</style><canvas id="c"></canvas><div id="l"></div>';
const e = new Engine({ canvas: document.querySelector("#c")!, labels: document.querySelector("#l")!, api: "/api", sky: "/sky", quality: (new URLSearchParams(location.search).get("q") as "low") ?? "medium" });
(window as unknown as { engine: Engine }).engine = e;
e.onProblem = (m) => console.log("PROBLEM", m);
void fetch("/api/worlds").then((r) => r.json()).then((w: World[]) => { e.setWorlds(w); e.start(); });

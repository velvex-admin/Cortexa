/** The workshop's own small stage: one design on a plain floor, with a person beside it for scale. */

import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { Models } from "./builds";
import { smooth } from "./math";
import { makeNoise } from "./noise";
import * as S from "./shaders";
import { Skins } from "./skins";

export interface TankSkin { r: number[][]; z: number[][]; mises: number[][]; allowed: number; yield: number }

export class Bench {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(35, 1, 0.05, 20000);
  private controls: OrbitControls;
  private models: Models;
  private shown: THREE.Group | null = null;
  private person = new THREE.Group();
  private sun = new THREE.DirectionalLight(0xfff1dd, 2.4);
  private floor: THREE.Mesh;
  private grid: THREE.GridHelper | null = null;
  private raf = 0;
  private noise = makeNoise();
  private jet: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial> | null = null;
  private lamp = new THREE.PointLight(0xffa050, 0, 0, 2);
  private burn: { from: number; look: number; stop: number | null; seconds: number; at: number; wide: number; thin: boolean; tick: (s: number, over: boolean) => void; done: () => void } | null = null;
  private dirty = true;
  private framed = false;
  private watcher: ResizeObserver;
  /** Resolves when the materials have arrived. */
  readonly settled: () => Promise<void>;

  constructor(
    private canvas: HTMLCanvasElement,
    clear: number | null = 0x0d1219,
  ) {
    const skins = new Skins("/api", this.noise);
    skins.dust.value.w = 0; // the workshop is clean
    skins.onArrive = () => (this.dirty = true);
    this.models = new Models(skins);
    this.settled = () => skins.settled();
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: clear === null, preserveDrawingBuffer: clear === null });
    this.renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 0.92;
    this.renderer.shadowMap.enabled = true;
    if (clear !== null) this.scene.background = new THREE.Color(clear);
    const g = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = g.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.55;
    g.dispose();
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.normalBias = 0.05;
    this.scene.add(this.sun, this.sun.target);
    this.floor = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), clear === null ? new THREE.ShadowMaterial({ opacity: 0.35 }) : new THREE.MeshStandardMaterial({ color: 0x1b232f, roughness: 0.95 }));
    this.floor.rotation.x = -Math.PI / 2;
    this.floor.receiveShadow = true;
    this.scene.add(this.floor, this.person);
    const skin = new THREE.MeshStandardMaterial({ color: 0xe9b06a, roughness: 0.7 });
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 1.0, 6, 14), skin);
    body.position.y = 0.74;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.15, 18, 14), skin);
    head.position.y = 1.62;
    this.person.add(body, head);
    this.person.traverse((o) => (o.castShadow = true));
    this.person.visible = clear !== null;
    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.enableDamping = true;
    this.controls.maxPolarAngle = Math.PI / 2 - 0.02;
    this.controls.addEventListener("change", () => (this.dirty = true));
    this.watcher = new ResizeObserver(() => this.fit());
    this.watcher.observe(canvas);
    this.fit();
    const loop = (): void => {
      this.raf = requestAnimationFrame(loop);
      this.controls.update();
      skins.upload(this.renderer);
      this.blaze();
      if (!this.dirty) return;
      this.dirty = false;
      this.renderer.render(this.scene, this.camera);
    };
    loop();
  }

  private fit(): void {
    const w = this.canvas.clientWidth || 300;
    const h = this.canvas.clientHeight || 200;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.dirty = true;
  }

  async show(model: ArrayBuffer): Promise<void> {
    const m = await this.models.parse(model);
    if (this.shown) this.scene.remove(this.shown);
    this.shown = m.scene;
    this.scene.add(m.scene);
    const size = m.box.getSize(new THREE.Vector3());
    const middle = m.box.getCenter(new THREE.Vector3());
    const r = Math.max(0.5, size.length() / 2);
    this.person.position.set(m.box.max.x + Math.max(0.8, r * 0.12), 0, m.box.max.z * 0.5);
    this.sun.position.set(middle.x + r * 1.6, middle.y + r * 2.6, middle.z + r * 1.8);
    this.sun.target.position.copy(middle);
    this.sun.target.updateMatrixWorld();
    const c = this.sun.shadow.camera;
    c.left = c.bottom = -r * 1.7;
    c.right = c.top = r * 1.7;
    c.near = 0.1;
    c.far = r * 8;
    c.updateProjectionMatrix();
    this.floor.scale.setScalar(r * 40);
    this.floor.position.y = Math.min(0, m.box.min.y) - 0.005;
    const cell = 10 ** Math.max(0, Math.floor(Math.log10(r)));
    if (this.person.visible && this.grid?.userData.cell !== cell) {
      this.grid?.removeFromParent();
      this.grid = new THREE.GridHelper(cell * 40, 40, 0x3a4a60, 0x253040);
      this.grid.userData.cell = cell;
      this.scene.add(this.grid);
    }
    if (this.grid) this.grid.position.y = this.floor.position.y + 0.004;
    if (!this.framed) this.frame();
    this.dirty = true;
  }

  /**
   * An engine burning in its stand: `seconds` of it are shown in a few. `stop`: when it fails, if it does.
   * `at`: height of the nozzle's end; `wide`: its width, in metres.
   */
  fire(o: { seconds: number; stop: number | null; at: number; wide: number; thin: boolean; tick: (s: number, over: boolean) => void }): Promise<void> {
    if (!this.jet) {
      this.jet = new THREE.Mesh(new THREE.BoxGeometry(2, 1, 2).translate(0, -0.5, 0), new THREE.ShaderMaterial({
        vertexShader: S.PLUME_VERT, fragmentShader: S.PLUME_FRAG, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        uniforms: { uTime: { value: 0 }, uShow: { value: 0 }, uThin: { value: 0 }, uNoise: { value: this.noise }, uSeed: { value: 0 }, uGround: { value: 9 }, uEyeAt: { value: new THREE.Vector3() }, uSize: { value: new THREE.Vector2(1, 1) } },
      }));
      this.jet.frustumCulled = false;
      this.scene.add(this.jet, this.lamp);
    }
    return new Promise((done) => {
      this.burn?.done();
      this.burn = { ...o, from: performance.now(), look: 7000, done };
    });
  }

  private blaze(): void {
    const b = this.burn;
    const j = this.jet;
    if (!b || !j) return;
    const t = (performance.now() - b.from) / b.look;
    const end = b.stop === null ? 1 : b.stop / b.seconds;
    const on = smooth(0, 0.05, t) * (t < end ? 1 : b.stop === null ? smooth(end + 0.04, end, t) : 0);
    const bang = b.stop !== null && t >= end ? Math.exp(-(t - end) * 9) * smooth(end, end + 0.02, t) : 0;
    const w = b.wide * (b.thin ? 2.2 : 1.05) * (1 + bang * 5);
    const long = b.wide * (b.thin ? 7 : 8.5) * (1 + bang);
    j.position.set(0, b.at + (bang > 0 ? long * 0.4 : 0), 0);
    j.scale.set(w, long, w);
    const u = j.material.uniforms;
    u.uTime!.value = performance.now() / 1000;
    u.uShow!.value = on + bang * 7;
    u.uThin!.value = b.thin ? 0.8 : 0;
    u.uSize!.value.set(w, long);
    u.uGround!.value = (b.at + (bang > 0 ? long * 0.4 : 0)) / long;
    j.visible = on + bang > 0.003;
    j.updateMatrixWorld(true);
    u.uEyeAt!.value.copy(this.camera.position).applyMatrix4(new THREE.Matrix4().copy(j.matrixWorld).invert());
    this.lamp.position.set(0, b.at - b.wide, b.wide);
    this.lamp.intensity = (on * (0.9 + 0.1 * Math.sin(performance.now() / 17)) + bang * 14) * b.wide * b.wide * 260;
    this.dirty = true;
    b.tick(Math.min(t, end) * b.seconds, t >= end);
    if (t > (b.stop === null ? 1.06 : end + 0.45)) {
      j.visible = false;
      this.lamp.intensity = 0;
      this.burn = null;
      b.done();
    }
  }

  /** Look at the next thing from its own distance again. */
  fresh(): void {
    this.framed = false;
  }

  /** A tank from the stress test, three quarters round so that the inside of the wall shows. */
  showTank(d: TankSkin): void {
    const rows = d.r.length;
    const cols = d.r[0]!.length;
    const low = new THREE.Color(0x1c2b42);
    const mid = new THREE.Color(0xb9793a);
    const high = new THREE.Color(0xffe9c4);
    const over = new THREE.Color(0xff6a4d);
    const paint = (v: number): THREE.Color => {
      if (v > d.allowed) return over;
      const t = v / d.allowed;
      return t < 0.55 ? low.clone().lerp(mid, t / 0.55) : mid.clone().lerp(high, (t - 0.55) / 0.45);
    };
    const p: number[] = [];
    const c: number[] = [];
    const ix: number[] = [];
    // walls thinner than this would be a hairline: thickened for the eye only
    const thin = d.r[0]![cols - 1]! - d.r[0]![0]!;
    const fat = Math.max(1, (0.03 * d.r[0]![0]!) / thin);
    const at = (i: number, j: number, angle: number, side: number): void => {
      const r = d.r[i]![0]! + (d.r[i]![j]! - d.r[i]![0]!) * fat;
      const z = d.z[i]![0]! + (d.z[i]![j]! - d.z[i]![0]!) * fat;
      p.push(r * Math.cos(angle), z * side, r * Math.sin(angle));
      const q = paint(d.mises[i]![j]!);
      c.push(q.r, q.g, q.b);
    };
    const sheet = (n: number, m: number, put: (a: number, b: number) => void): void => {
      const base = p.length / 3;
      for (let a = 0; a < n; a++) for (let b = 0; b < m; b++) put(a, b);
      for (let a = 0; a < n - 1; a++) for (let b = 0; b < m - 1; b++) { const o = base + a * m + b; ix.push(o, o + 1, o + m, o + 1, o + m + 1, o + m); }
    };
    const turns = 72;
    for (const side of [1, -1]) {
      for (const j of [0, cols - 1]) sheet(rows, turns + 1, (i, k) => at(i, j, Math.PI / 2 + (k / turns) * Math.PI * 1.5, side));
      for (const angle of [Math.PI / 2, Math.PI * 2]) sheet(rows, cols, (i, j) => at(i, j, angle, side));
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute("color", new THREE.Float32BufferAttribute(c, 3));
    g.setIndex(ix);
    g.computeVertexNormals();
    const tank = new THREE.Group();
    tank.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.75, side: THREE.DoubleSide })));
    tank.rotation.z = Math.PI / 2;
    if (this.shown) this.scene.remove(this.shown);
    this.shown = tank;
    this.scene.add(tank);
    this.person.visible = false;
    this.floor.visible = false;
    this.controls.maxPolarAngle = Math.PI;
    this.sun.castShadow = false;
    this.sun.position.set(2, 5, 6);
    this.frame();
  }

  frame(): void {
    if (!this.shown) return;
    const box = new THREE.Box3().setFromObject(this.shown);
    const middle = box.getCenter(new THREE.Vector3());
    const r = Math.max(0.6, box.getSize(new THREE.Vector3()).length() / 2);
    const d = (r / Math.sin(((this.camera.fov / 2) * Math.PI) / 180)) * Math.max(0.92, 1.05 / Math.min(1, this.camera.aspect));
    this.camera.position.set(middle.x + d * 0.62, middle.y + d * 0.34, middle.z + d * 0.72);
    this.controls.target.copy(middle);
    this.controls.minDistance = r * 0.3;
    this.controls.maxDistance = r * 12;
    this.controls.update();
    this.framed = true;
    this.dirty = true;
  }

  /** For making the Hangar's small pictures. */
  picture(): string {
    this.renderer.render(this.scene, this.camera);
    return this.canvas.toDataURL("image/webp", 0.86);
  }

  close(): void {
    this.burn?.done();
    this.burn = null;
    cancelAnimationFrame(this.raf);
    this.watcher.disconnect();
    this.controls.dispose();
    this.renderer.dispose();
    this.renderer.forceContextLoss(); // a browser keeps sixteen of these; the seventeenth would take the world's away
  }
}

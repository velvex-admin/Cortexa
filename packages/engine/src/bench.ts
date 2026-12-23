/** The workshop's own small stage: one design on a plain floor, with a person beside it for scale. */

import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { Models } from "./builds";

export class Bench {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(35, 1, 0.05, 20000);
  private controls: OrbitControls;
  private models = new Models();
  private shown: THREE.Group | null = null;
  private person = new THREE.Group();
  private sun = new THREE.DirectionalLight(0xfff1dd, 2.4);
  private floor: THREE.Mesh;
  private grid: THREE.GridHelper | null = null;
  private raf = 0;
  private dirty = true;
  private framed = false;
  private watcher: ResizeObserver;

  constructor(
    private canvas: HTMLCanvasElement,
    clear: number | null = 0x0d1219,
  ) {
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
    cancelAnimationFrame(this.raf);
    this.watcher.disconnect();
    this.controls.dispose();
    this.renderer.dispose();
  }
}

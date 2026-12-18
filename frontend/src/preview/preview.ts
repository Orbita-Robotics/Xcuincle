import * as THREE from "three";
import { loadGo2, buildSimpleGo2, type RobotModel } from "./go2";
import { poseAt, toScene, type Frame, type Pose } from "./frames";

const STAND_Y = 0.3;
const SIT_Y = 0.16;

export class Preview {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
  private model: RobotModel = buildSimpleGo2();
  private pose: Pose = { x: 0, y: 0, yaw: 0, mode: "sitting", light: 0 };
  private frames: Frame[] = [];
  private playStart = 0;
  private playing = false;
  private raf = 0;
  private resizeObs: ResizeObserver;
  onStep?: (stepId: string | null) => void;
  onDone?: () => void;

  constructor(private container: HTMLElement) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    container.appendChild(this.renderer.domElement);
    this.scene.background = new THREE.Color(0xe9e9f1);
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x8888aa, 1.1));
    const sun = new THREE.DirectionalLight(0xffffff, 1.2);
    sun.position.set(3, 5, 2);
    this.scene.add(sun);
    const grid = new THREE.GridHelper(20, 40, 0x3730a3, 0xbbbbd0);
    this.scene.add(grid);
    this.scene.add(this.model.group);
    // swap in the real mesh if available
    void loadGo2().then((m) => {
      this.scene.remove(this.model.group);
      this.model = m;
      this.scene.add(m.group);
    });
    this.resizeObs = new ResizeObserver(() => this.resize());
    this.resizeObs.observe(container);
    this.resize();
    const loop = (now: number) => {
      this.raf = requestAnimationFrame(loop);
      this.tick(now);
    };
    this.raf = requestAnimationFrame(loop);
  }

  /** Live state from the backend (operator screen). */
  update(p: Pose): void {
    if (!this.playing) this.pose = p;
  }

  /** Replay simulated frames (editor preview). */
  play(frames: Frame[]): void {
    this.frames = frames;
    this.playStart = performance.now();
    this.playing = frames.length > 0;
  }

  stop(): void {
    this.playing = false;
    this.pose = { x: 0, y: 0, yaw: 0, mode: "sitting", light: 0 };
    this.onStep?.(null);
  }

  private tick(now: number): void {
    if (this.playing) {
      const { pose, stepId, done } = poseAt(this.frames, (now - this.playStart) / 1000);
      this.pose = pose;
      this.onStep?.(stepId);
      if (done) {
        this.playing = false;
        this.onStep?.(null);
        this.onDone?.();
      }
    }
    this.applyPose(now / 1000);
    this.renderer.render(this.scene, this.camera);
  }

  private applyPose(time: number): void {
    const { x, z, rotY } = toScene(this.pose.x, this.pose.y, this.pose.yaw);
    const m = this.model;
    m.group.position.set(x, 0, z);
    m.group.rotation.y = rotY;
    const sitting = this.pose.mode === "sitting";
    const moving = this.pose.mode === "moving";
    const gesturing = this.pose.mode === "gesture";
    m.body.position.y = sitting ? SIT_Y : STAND_Y + (gesturing ? Math.sin(time * 8) * 0.04 : 0);
    m.body.rotation.z = sitting ? 0.25 : gesturing ? Math.sin(time * 6) * 0.15 : 0;
    m.body.rotation.x = gesturing ? Math.sin(time * 4) * 0.1 : 0;
    m.legs.forEach((leg, i) => {
      leg.rotation.z = sitting ? (i < 2 ? 0 : 1.1) : moving ? Math.sin(time * 10 + (i % 3 === 0 ? 0 : Math.PI)) * 0.5 : 0;
    });
    const lit = this.pose.light > 0;
    const mesh = m.lamp.material as THREE.MeshStandardMaterial;
    mesh.emissive.setHex(lit ? 0xfbbf24 : 0x000000);
    mesh.emissiveIntensity = this.pose.light / 10;
    // camera follows the robot softly
    const target = new THREE.Vector3(x, 0.2, z);
    this.camera.position.lerp(new THREE.Vector3(x + 2.2, 1.8, z + 2.6), 0.05);
    this.camera.lookAt(target);
  }

  private resize(): void {
    const w = this.container.clientWidth || 300;
    const h = this.container.clientHeight || 200;
    this.renderer.setSize(w, h);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  dispose(): void {
    cancelAnimationFrame(this.raf);
    this.resizeObs.disconnect();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }
}

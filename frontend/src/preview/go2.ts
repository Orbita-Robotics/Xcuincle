import * as THREE from "three";

export interface RobotModel {
  group: THREE.Group;
  body: THREE.Object3D;
  legs: THREE.Object3D[];
  head: THREE.Object3D;
  lamp: THREE.Mesh;
}

const mat = (color: number) => new THREE.MeshStandardMaterial({ color, roughness: 0.6 });

/** Simple procedural Go2 stand-in: body, head and four legs. Always loads (no assets). */
export function buildSimpleGo2(): RobotModel {
  const group = new THREE.Group();
  const body = new THREE.Group();
  group.add(body);

  const torso = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.16, 0.28), mat(0x1e1b4b));
  body.add(torso);
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.12, 0.2), mat(0x3730a3));
  head.position.set(0.38, 0.04, 0);
  body.add(head);
  const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.03), new THREE.MeshStandardMaterial({ color: 0x222222, emissive: 0x000000 }));
  lamp.position.set(0.47, 0.06, 0);
  body.add(lamp);

  const legs: THREE.Object3D[] = [];
  for (const [lx, lz] of [[0.22, 0.15], [0.22, -0.15], [-0.22, 0.15], [-0.22, -0.15]]) {
    const pivot = new THREE.Group();
    pivot.position.set(lx, -0.06, lz);
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.26, 0.06), mat(0x0a0a0a));
    leg.position.y = -0.13;
    pivot.add(leg);
    body.add(pivot);
    legs.push(pivot);
  }
  return { group, body, legs, head, lamp };
}

/** Try the real mesh first; keep the simple model if it is not there. */
export async function loadGo2(url = "/models/go2.glb"): Promise<RobotModel> {
  const simple = buildSimpleGo2();
  try {
    const head = await fetch(url, { method: "HEAD" });
    if (!head.ok || (head.headers.get("content-type") ?? "").includes("text/html")) return simple;
    const { GLTFLoader } = await import("three/examples/jsm/loaders/GLTFLoader.js");
    const gltf = await new GLTFLoader().loadAsync(url);
    simple.body.clear();
    simple.legs.length = 0;
    simple.body.add(gltf.scene);
  } catch {
    /* fall back to the box model */
  }
  return simple;
}

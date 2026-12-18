import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

export function createViewer(canvas, opts = {}) {
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.95;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 4000);
  camera.position.set(14, 8, 18);

  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.065;
  controls.minDistance = 2;
  controls.maxDistance = 240;
  controls.autoRotateSpeed = 0.9;
  controls.target.set(0, 0, 0);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(new RoomEnvironment(), 0.05).texture;
  scene.environment = envTex;
  scene.environmentIntensity = 0.55;

  // lights
  const key = new THREE.DirectionalLight(0xfff4e8, 2.3);
  key.position.set(9, 14, 8);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.bias = -0.0008;
  key.shadow.normalBias = 0.02;
  scene.add(key);

  const rim = new THREE.DirectionalLight(0x7fb4ff, 1.7);
  rim.position.set(-12, 6, -10);
  scene.add(rim);

  const fill = new THREE.HemisphereLight(0xa8c8ff, 0x0a0f18, 0.5);
  scene.add(fill);

  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(400, 400),
    new THREE.ShadowMaterial({ color: 0x000000, opacity: 0.26, transparent: true }),
  );
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  scene.add(ground);

  const grid = new THREE.GridHelper(60, 60, 0x2f4b63, 0x1b2a37);
  grid.material.transparent = true;
  grid.material.opacity = 0.55;
  grid.visible = !!opts.grid;
  scene.add(grid);

  const shipRoot = new THREE.Group();
  scene.add(shipRoot);

  let ship = null;
  let needsRender = true;
  let radius = 10;

  function disposeShip() {
    if (!ship) return;
    shipRoot.remove(ship.group);
    ship.group.traverse((o) => {
      if (o.isMesh && o.geometry) o.geometry.dispose();
    });
    ship = null;
  }

  function setShip(next) {
    disposeShip();
    ship = next;
    shipRoot.add(next.group);
    const box = new THREE.Box3().setFromObject(next.group);
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    radius = Math.max(1, sphere.radius);
    grid.scale.setScalar(radius / 8);
    grid.position.y = -radius * 1.06;
    ground.position.y = -radius * 1.07;
    key.shadow.camera.left = -radius * 1.9;
    key.shadow.camera.right = radius * 1.9;
    key.shadow.camera.top = radius * 1.9;
    key.shadow.camera.bottom = -radius * 1.9;
    key.shadow.camera.near = 0.5;
    key.shadow.camera.far = radius * 9;
    key.position.set(radius * 1.1, radius * 1.7, radius * 1.0);
    key.target.position.set(0, 0, 0);
    key.target.updateMatrixWorld();
    rim.position.set(-radius * 1.4, radius * 0.7, -radius * 1.2);
    needsRender = true;
  }

  function frame(instant = true) {
    const aspect = Math.max(0.4, camera.aspect || 1);
    const dist = radius * 2.15 * (aspect < 1 ? Math.min(1.55, 1 + (1 - aspect) * 0.85) : 1);
    const target = new THREE.Vector3(0, 0, 0);
    const p = new THREE.Vector3(dist * 0.62, dist * 0.36, dist * 0.72);
    controls.target.copy(target);
    camera.position.copy(p);
    camera.near = Math.max(0.05, radius * 0.02);
    camera.far = radius * 60;
    camera.updateProjectionMatrix();
    if (instant) controls.update();
    needsRender = true;
  }

  function resize() {
    const parent = canvas.parentElement;
    const w = parent.clientWidth || 1;
    const h = parent.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    needsRender = true;
  }
  const ro = new ResizeObserver(resize);
  ro.observe(canvas.parentElement);
  resize();

  let wireframe = false;
  function setWireframe(on) {
    wireframe = on;
    shipRoot.traverse((o) => {
      if (o.isMesh && o.material && 'wireframe' in o.material) o.material.wireframe = on;
    });
    needsRender = true;
  }

  function setAutoRotate(on) {
    controls.autoRotate = on;
  }
  function setGrid(on) {
    grid.visible = on;
    needsRender = true;
  }

  let t0 = performance.now();
  function animate(now) {
    const dt = Math.min(0.05, (now - t0) / 1000);
    t0 = now;
    controls.update();
    if (ship && ship.flameMeshes && ship.flameMeshes.length) {
      const speed = opts.fx === false ? 0 : 1;
      ship.flameMeshes.forEach((m, i) => {
        const pulse = 1 + Math.sin(now * 0.012 + i * 1.7) * 0.16 * speed;
        m.scale.set(pulse, pulse, 0.85 + 0.3 * speed * (0.6 + 0.4 * Math.sin(now * 0.02 + i)));
        m.material.opacity = 0.28 + 0.16 * Math.sin(now * 0.01 + i);
        m.visible = speed > 0;
      });
    }
    renderer.render(scene, camera);
    requestAnimationFrame(animate);
  }
  requestAnimationFrame(animate);

  function screenshot() {
    renderer.render(scene, camera);
    return renderer.domElement.toDataURL('image/png');
  }

  return {
    renderer, scene, camera, controls, shipRoot,
    setShip, frame, resize, setWireframe, setAutoRotate, setGrid, screenshot,
    getShip: () => ship,
    markDirty: () => { needsRender = true; },
  };
}

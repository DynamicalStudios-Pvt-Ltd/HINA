import { THREE, GLTFLoader, VRMLoaderPlugin, VRMUtils } from "/vendor/hina3d_vendor.mjs";

function makeToonGradient() {
  const data = new Uint8Array([
    105, 105, 125, 255,
    185, 185, 205, 255,
    255, 255, 255, 255,
  ]);
  const tex = new THREE.DataTexture(data, 3, 1, THREE.RGBAFormat);
  tex.minFilter = THREE.NearestFilter;
  tex.magFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  return tex;
}

function drawAnimeFaceCanvas(ctx, expr, blinkAmt, mouthAmt) {
  const w = ctx.canvas.width;
  const h = ctx.canvas.height;
  ctx.clearRect(0, 0, w, h);

  // Skin base
  ctx.fillStyle = "#ffe5d6";
  ctx.fillRect(0, 0, w, h);

  // Subtle nose shadow
  ctx.fillStyle = "rgba(235, 165, 145, 0.45)";
  ctx.beginPath();
  ctx.ellipse(w * 0.5, h * 0.61, 3, 4.5, 0, 0, Math.PI * 2);
  ctx.fill();

  // Anime blush
  const blushAlpha = expr === "clumsy" || expr === "happy" ? 0.58 : 0.34;
  ctx.fillStyle = `rgba(255, 118, 145, ${blushAlpha})`;
  for (const sx of [0.27, 0.73]) {
    ctx.beginPath();
    ctx.ellipse(w * sx, h * 0.61, 28, 13, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = `rgba(255, 92, 125, ${blushAlpha * 0.85})`;
    ctx.lineWidth = 2.2;
    for (let k = -1; k <= 1; k++) {
      ctx.beginPath();
      ctx.moveTo(w * sx + k * 9 - 3, h * 0.63);
      ctx.lineTo(w * sx + k * 9 + 3, h * 0.58);
      ctx.stroke();
    }
  }

  // Eyes (left & right on UV center ~0.33 and ~0.67)
  const drawEye = (cx, isLeft) => {
    const cy = h * 0.49;
    const dir = isLeft ? -1 : 1;

    if (expr === "clumsy") {
      // Comedy >_< eye
      ctx.strokeStyle = "#171326";
      ctx.lineWidth = 5.5;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.beginPath();
      ctx.moveTo(cx - dir * 24, cy - 12);
      ctx.lineTo(cx + dir * 18, cy);
      ctx.lineTo(cx - dir * 24, cy + 12);
      ctx.stroke();
      return;
    }

    if (expr === "happy") {
      // Bright ^ ^ arc
      ctx.strokeStyle = "#171326";
      ctx.lineWidth = 5.5;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.arc(cx, cy + 10, 22, Math.PI * 1.15, Math.PI * 1.85);
      ctx.stroke();
      return;
    }

    const openH = Math.max(0.08, 1 - blinkAmt) * (expr === "coding" || expr === "scanning" ? 0.78 : 1.0);
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(1, openH);

    // Sclera
    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.ellipse(0, 0, 26, 30, 0, 0, Math.PI * 2);
    ctx.fill();

    // Iris (golden amber -> violet accent gradient inspired by reference examples)
    const grad = ctx.createLinearGradient(0, -26, 0, 26);
    grad.addColorStop(0, "#4f46e5");
    grad.addColorStop(0.55, "#f59e0b");
    grad.addColorStop(1, "#fde047");
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.ellipse(0, 2, 18, 24, 0, 0, Math.PI * 2);
    ctx.fill();

    // Pupil
    ctx.fillStyle = "#141024";
    ctx.beginPath();
    ctx.ellipse(0, 2, 7.5, 11, 0, 0, Math.PI * 2);
    ctx.fill();

    // Glossy anime highlights
    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.ellipse(-6, -9, 6.2, 7.5, -0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(6.5, 10, 3.2, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();

    // Expressive upper & lower lashes
    const lashY = cy - 26 * openH;
    ctx.strokeStyle = "#141024";
    ctx.lineWidth = 6.2;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(cx - 28, cy - 8 * openH);
    ctx.quadraticCurveTo(cx, lashY - 8, cx + 28, cy - 10 * openH);
    ctx.stroke();

    // Cheeky wing tip
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(cx + dir * 24, cy - 9 * openH);
    ctx.lineTo(cx + dir * 34, cy - 15 * openH);
    ctx.stroke();

    // Lower lash accents
    if (openH > 0.35) {
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(cx - 12, cy + 28 * openH);
      ctx.quadraticCurveTo(cx, cy + 31 * openH, cx + 12, cy + 28 * openH);
      ctx.stroke();
    }
  };

  drawEye(w * 0.345, true);
  drawEye(w * 0.655, false);

  // Eyebrows
  ctx.strokeStyle = "#3b4275";
  ctx.lineWidth = 3.8;
  ctx.lineCap = "round";
  for (const side of [-1, 1]) {
    const bx = w * (side < 0 ? 0.34 : 0.66);
    const tilt = expr === "clumsy" ? side * 9 : expr === "coding" || expr === "scanning" ? -side * 6 : side * -2;
    ctx.beginPath();
    ctx.moveTo(bx - 18, h * 0.33 + tilt);
    ctx.quadraticCurveTo(bx, h * 0.31 - Math.abs(tilt) * 0.3, bx + 18, h * 0.33 - tilt);
    ctx.stroke();
  }

  // Expressive Mouth
  const mx = w * 0.5;
  const my = h * 0.725;
  ctx.strokeStyle = "#2b1b24";
  ctx.lineWidth = 3.5;
  ctx.lineCap = "round";
  if (mouthAmt > 0.16) {
    const hOpen = 6 + mouthAmt * 15;
    ctx.fillStyle = "#b93855";
    ctx.beginPath();
    ctx.ellipse(mx, my + 2, 13, hOpen, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#fb7185";
    ctx.beginPath();
    ctx.ellipse(mx, my + hOpen * 0.45, 7, hOpen * 0.35, 0, 0, Math.PI * 2);
    ctx.fill();
  } else if (expr === "clumsy") {
    ctx.beginPath();
    ctx.moveTo(mx - 15, my + 3);
    ctx.quadraticCurveTo(mx - 7, my - 5, mx, my + 2);
    ctx.quadraticCurveTo(mx + 7, my + 8, mx + 15, my);
    ctx.stroke();
  } else if (expr === "happy") {
    ctx.fillStyle = "#c43b5a";
    ctx.beginPath();
    ctx.moveTo(mx - 15, my - 2);
    ctx.quadraticCurveTo(mx, my + 16, mx + 15, my - 2);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  } else if (expr === "coding" || expr === "scanning") {
    // Focused cute smirk / "3"
    ctx.beginPath();
    ctx.moveTo(mx - 10, my + 1);
    ctx.quadraticCurveTo(mx, my + 5, mx + 12, my - 2);
    ctx.stroke();
  } else {
    // Warm playful smile
    ctx.beginPath();
    ctx.moveTo(mx - 12, my - 1);
    ctx.quadraticCurveTo(mx, my + 9, mx + 12, my - 2);
    ctx.stroke();
  }
}

function buildStylizedAnimeHina(gradMap) {
  const root = new THREE.Group();
  const outlineMat = new THREE.MeshBasicMaterial({ color: 0x0b0b12, side: THREE.BackSide });
  const toon = (color, opts = {}) =>
    new THREE.MeshToonMaterial({ color, gradientMap: gradMap, ...opts });

  const addOutlined = (parent, geo, mat, outlineScale = 1.045) => {
    const mesh = new THREE.Mesh(geo, mat);
    parent.add(mesh);
    if (outlineScale > 1) {
      const ol = new THREE.Mesh(geo, outlineMat);
      ol.scale.setScalar(outlineScale);
      mesh.add(ol);
    }
    return mesh;
  };

  // Materials inspired by uploaded stylish anime palette + HINA's signature black/gold/violet-blue
  const skinMat = toon(0xffe5d6);
  const hairMat = toon(0x7c93ec); // periwinkle anime blue hair (from ref 1 + HINA violet)
  const hairTipMat = toon(0x5b64d4);
  const dressMat = toon(0x13131c); // sleek obsidian dress
  const goldMat = toon(0xf2c94c); // gold trim accents
  const whiteMat = toon(0xf4f5fa); // fitted sleeves/gloves
  const ribbonMat = toon(0x191826);
  const clipMat = toon(0xf472b6); // cute bunny/comedy hairpin accent
  const headsetMat = toon(0x1b2030);
  const glowCyan = new THREE.MeshBasicMaterial({ color: 0x38bdf8 });
  const glowPink = new THREE.MeshBasicMaterial({ color: 0xf472b6 });

  // Dynamic Anime Face Texture
  const faceCanvas = document.createElement("canvas");
  faceCanvas.width = 256;
  faceCanvas.height = 256;
  const faceCtx = faceCanvas.getContext("2d");
  drawAnimeFaceCanvas(faceCtx, "idle", 0, 0);
  const faceTex = new THREE.CanvasTexture(faceCanvas);
  faceTex.colorSpace = THREE.SRGBColorSpace;
  const faceMat = new THREE.MeshToonMaterial({ map: faceTex, gradientMap: gradMap });

  // Skeleton hierarchy matching standard humanoid joints
  const hips = new THREE.Group();
  hips.position.y = 0.92;
  root.add(hips);

  // Pelvis & sleek anime slit-skirt
  addOutlined(hips, new THREE.CylinderGeometry(0.115, 0.14, 0.14, 18), dressMat, 1.05);
  const skirt = addOutlined(hips, new THREE.CylinderGeometry(0.135, 0.25, 0.34, 22, 1, true), dressMat, 1.03);
  skirt.material = toon(0x13131c, { side: THREE.DoubleSide });
  skirt.position.y = -0.14;
  // Gold embroidered hem & side accent
  const hem = new THREE.Mesh(new THREE.TorusGeometry(0.245, 0.012, 8, 28), goldMat);
  hem.rotation.x = Math.PI / 2;
  hem.position.y = -0.305;
  hips.add(hem);

  // Spine & Torso
  const spine = new THREE.Group();
  spine.position.y = 0.08;
  hips.add(spine);

  const waist = addOutlined(spine, new THREE.CylinderGeometry(0.095, 0.115, 0.17, 16), dressMat, 1.05);
  waist.position.y = 0.08;

  const chest = new THREE.Group();
  chest.position.y = 0.18;
  spine.add(chest);

  const torso = addOutlined(chest, new THREE.CylinderGeometry(0.125, 0.098, 0.23, 18), dressMat, 1.05);
  torso.position.y = 0.11;
  // Gold collar & brooch (ref 1 inspiration)
  const collar = new THREE.Mesh(new THREE.TorusGeometry(0.085, 0.016, 8, 20), dressMat);
  collar.rotation.x = Math.PI / 2;
  collar.position.y = 0.235;
  chest.add(collar);
  const brooch = new THREE.Mesh(new THREE.OctahedronGeometry(0.026, 0), goldMat);
  brooch.position.set(0, 0.195, 0.115);
  chest.add(brooch);
  // Pink ribbon accent
  const bowL = new THREE.Mesh(new THREE.ConeGeometry(0.032, 0.055, 4), glowPink);
  bowL.rotation.z = -Math.PI / 2;
  bowL.position.set(-0.028, 0.195, 0.112);
  chest.add(bowL);
  const bowR = new THREE.Mesh(new THREE.ConeGeometry(0.032, 0.055, 4), glowPink);
  bowR.rotation.z = Math.PI / 2;
  bowR.position.set(0.028, 0.195, 0.112);
  chest.add(bowR);

  // Neck & Head
  const neck = new THREE.Group();
  neck.position.y = 0.24;
  chest.add(neck);
  addOutlined(neck, new THREE.CylinderGeometry(0.038, 0.044, 0.09, 12), skinMat, 1.06);

  const head = new THREE.Group();
  head.position.y = 0.18;
  neck.add(head);

  // Sculpted anime skull + front face UV sphere patch
  const headSphere = addOutlined(head, new THREE.SphereGeometry(0.175, 24, 20), skinMat, 1.045);
  headSphere.scale.set(1.0, 1.04, 0.96);

  const faceGeo = new THREE.SphereGeometry(0.177, 24, 20, -Math.PI * 0.34, Math.PI * 0.68, Math.PI * 0.24, Math.PI * 0.56);
  const faceMesh = new THREE.Mesh(faceGeo, faceMat);
  faceMesh.rotation.y = Math.PI / 2 - (Math.PI * 0.34);
  // Align curved face shield cleanly toward +Z
  faceMesh.rotation.y = Math.PI / 2;
  faceMesh.scale.set(1.0, 1.03, 0.97);
  head.add(faceMesh);

  // Hair cap & back hair
  const hairCap = addOutlined(head, new THREE.SphereGeometry(0.186, 22, 18, 0, Math.PI * 2, 0, Math.PI * 0.6), hairMat, 1.04);
  hairCap.position.set(0, 0.015, -0.015);
  hairCap.rotation.x = -0.25;
  const backHair = addOutlined(head, new THREE.CylinderGeometry(0.165, 0.195, 0.28, 16, 1, false, Math.PI * 0.55, Math.PI * 0.9), hairTipMat, 1.04);
  backHair.position.set(0, -0.1, -0.03);

  // Bangs (layered strands across forehead)
  for (let i = -2; i <= 2; i++) {
    const bang = addOutlined(head, new THREE.ConeGeometry(0.048 - Math.abs(i) * 0.005, 0.17, 7), hairMat, 1.05);
    bang.position.set(i * 0.042, 0.075, 0.165 - Math.abs(i) * 0.014);
    bang.rotation.set(Math.PI + 0.16, 0, i * -0.14);
  }
  // Cheek framing side locks
  for (const s of [-1, 1]) {
    const sideLock = addOutlined(head, new THREE.ConeGeometry(0.036, 0.27, 8), hairTipMat, 1.05);
    sideLock.position.set(s * 0.165, -0.04, 0.07);
    sideLock.rotation.set(Math.PI, 0, s * 0.12);
  }

  // Twin Odango Buns (Image 1!) + Black Ribbons + Spring Trailing Tails
  const hairTails = [];
  for (const s of [-1, 1]) {
    const bunGroup = new THREE.Group();
    bunGroup.position.set(s * 0.185, 0.155, -0.02);
    head.add(bunGroup);
    addOutlined(bunGroup, new THREE.SphereGeometry(0.088, 16, 14), hairMat, 1.05);

    const tie = new THREE.Mesh(new THREE.TorusGeometry(0.068, 0.014, 8, 16), ribbonMat);
    tie.rotation.y = s * 0.5;
    bunGroup.add(tie);

    // Long flowing ribbon + hair tail
    const tailPivot = new THREE.Group();
    tailPivot.position.set(s * 0.03, -0.04, -0.02);
    bunGroup.add(tailPivot);
    const tail = addOutlined(tailPivot, new THREE.ConeGeometry(0.038, 0.42, 9), hairTipMat, 1.05);
    tail.position.y = -0.2;
    tail.rotation.z = Math.PI;
    const rib = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.22, 0.006), ribbonMat);
    rib.position.set(s * 0.02, -0.12, 0.03);
    rib.rotation.z = s * -0.15;
    tailPivot.add(rib);
    hairTails.push(tailPivot);
  }

  // Cute Anime Hairclip + Sleek Cyber Headset
  const clip = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.015, 0.015), clipMat);
  clip.position.set(-0.1, 0.11, 0.16);
  clip.rotation.z = 0.35;
  head.add(clip);

  const headband = new THREE.Mesh(new THREE.TorusGeometry(0.195, 0.014, 8, 28, Math.PI), headsetMat);
  headband.position.y = 0.02;
  head.add(headband);
  for (const s of [-1, 1]) {
    const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.048, 0.032, 16), headsetMat);
    cup.rotation.z = Math.PI / 2;
    cup.position.set(s * 0.195, 0.01, 0);
    head.add(cup);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.034, 0.006, 8, 16), glowCyan);
    ring.rotation.y = Math.PI / 2;
    ring.position.set(s * 0.213, 0.01, 0);
    head.add(ring);
  }

  // Arms (with white fitted sleeves/gloves + gold cuff bands!)
  const makeArm = (side) => {
    const shoulder = new THREE.Group();
    shoulder.position.set(side * 0.145, 0.205, 0);
    chest.add(shoulder);

    const upper = new THREE.Group();
    shoulder.add(upper);
    const uMesh = addOutlined(upper, new THREE.CylinderGeometry(0.034, 0.029, 0.23, 12), skinMat, 1.06);
    uMesh.position.y = -0.115;

    // Gold armlet cuff
    const cuff = new THREE.Mesh(new THREE.TorusGeometry(0.033, 0.009, 6, 14), goldMat);
    cuff.rotation.x = Math.PI / 2;
    cuff.position.y = -0.19;
    upper.add(cuff);

    const lower = new THREE.Group();
    lower.position.y = -0.23;
    upper.add(lower);
    const lMesh = addOutlined(lower, new THREE.CylinderGeometry(0.03, 0.024, 0.22, 12), whiteMat, 1.06);
    lMesh.position.y = -0.11;

    const hand = new THREE.Group();
    hand.position.y = -0.23;
    lower.add(hand);
    addOutlined(hand, new THREE.SphereGeometry(0.029, 10, 10), whiteMat, 1.06);

    return { shoulder: upper, elbow: lower, hand };
  };

  // Legs (skin + sleek black thigh-highs + gold band + boots)
  const makeLeg = (side) => {
    const hip = new THREE.Group();
    hip.position.set(side * 0.072, -0.05, 0);
    hips.add(hip);

    const thigh = addOutlined(hip, new THREE.CylinderGeometry(0.052, 0.04, 0.36, 12), skinMat, 1.05);
    thigh.position.y = -0.18;

    const sockTop = new THREE.Mesh(new THREE.TorusGeometry(0.043, 0.008, 6, 14), goldMat);
    sockTop.rotation.x = Math.PI / 2;
    sockTop.position.y = -0.28;
    hip.add(sockTop);
    const thighSock = addOutlined(hip, new THREE.CylinderGeometry(0.043, 0.041, 0.08, 12), dressMat, 1.05);
    thighSock.position.y = -0.32;

    const knee = new THREE.Group();
    knee.position.y = -0.36;
    hip.add(knee);
    const calf = addOutlined(knee, new THREE.CylinderGeometry(0.04, 0.03, 0.36, 12), dressMat, 1.05);
    calf.position.y = -0.18;

    const foot = new THREE.Group();
    foot.position.y = -0.37;
    knee.add(foot);
    const boot = addOutlined(foot, new THREE.BoxGeometry(0.068, 0.055, 0.135), dressMat, 1.06);
    boot.position.set(0, -0.02, 0.032);
    const sole = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.015, 0.138), goldMat);
    sole.position.set(0, -0.05, 0.032);
    foot.add(sole);

    return { hip, knee, foot };
  };

  const leftArm = makeArm(-1);
  const rightArm = makeArm(1);
  const leftLeg = makeLeg(-1);
  const rightLeg = makeLeg(1);

  return {
    type: "built_in",
    root,
    faceCanvas,
    faceCtx,
    faceTex,
    hairTails,
    bones: { hips, spine, chest, head, leftArm, rightArm, leftLeg, rightLeg },
    lastExprKey: "",
  };
}

function buildWorkProps() {
  const group = new THREE.Group();

  // 1. Holo-Laptop / Terminal (when coding / running commands)
  const laptop = new THREE.Group();
  const kbBase = new THREE.Mesh(
    new THREE.BoxGeometry(0.48, 0.022, 0.28),
    new THREE.MeshBasicMaterial({ color: 0x161b2e, transparent: true, opacity: 0.92 })
  );
  const kbGlow = new THREE.Mesh(
    new THREE.PlaneGeometry(0.42, 0.22),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8, wireframe: true, transparent: true, opacity: 0.65 })
  );
  kbGlow.rotation.x = -Math.PI / 2;
  kbGlow.position.y = 0.013;
  kbBase.add(kbGlow);
  laptop.add(kbBase);

  const screen = new THREE.Mesh(
    new THREE.PlaneGeometry(0.52, 0.32),
    new THREE.MeshBasicMaterial({ color: 0xa78bfa, transparent: true, opacity: 0.38, side: THREE.DoubleSide })
  );
  screen.position.set(0, 0.2, -0.14);
  screen.rotation.x = -0.18;
  const screenBorder = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.PlaneGeometry(0.52, 0.32)),
    new THREE.LineBasicMaterial({ color: 0x38bdf8 })
  );
  screen.add(screenBorder);
  laptop.add(screen);
  laptop.visible = false;
  group.add(laptop);

  // 2. AR Scanner Reticle (when screenshot / OCR)
  const scanner = new THREE.Group();
  const scanRing1 = new THREE.Mesh(
    new THREE.TorusGeometry(0.28, 0.01, 8, 36),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.85 })
  );
  const scanRing2 = new THREE.Mesh(
    new THREE.TorusGeometry(0.19, 0.008, 8, 6),
    new THREE.MeshBasicMaterial({ color: 0xf472b6, transparent: true, opacity: 0.8 })
  );
  scanner.add(scanRing1, scanRing2);
  scanner.visible = false;
  group.add(scanner);

  // 3. Holo-Phone (when android_adb)
  const phone = new THREE.Mesh(
    new THREE.BoxGeometry(0.11, 0.21, 0.016),
    new THREE.MeshBasicMaterial({ color: 0x22c55e, transparent: true, opacity: 0.78 })
  );
  phone.add(
    new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(0.112, 0.212, 0.018)),
      new THREE.LineBasicMaterial({ color: 0xbbf7d0 })
    )
  );
  phone.visible = false;
  group.add(phone);

  // 4. Thinking Data Cubes
  const cubes = new THREE.Group();
  for (let i = 0; i < 3; i++) {
    const c = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.055, 0),
      new THREE.MeshBasicMaterial({ color: i === 1 ? 0xf472b6 : 0xa78bfa, wireframe: true })
    );
    cubes.add(c);
  }
  cubes.visible = false;
  group.add(cubes);

  // 5. Celebration Sparkles
  const sparkles = new THREE.Group();
  for (let i = 0; i < 8; i++) {
    const sp = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.036, 0),
      new THREE.MeshBasicMaterial({ color: i % 2 === 0 ? 0xfbbf24 : 0xf472b6 })
    );
    sparkles.add(sp);
  }
  sparkles.visible = false;
  group.add(sparkles);

  return { group, laptop, screen, scanner, scanRing1, scanRing2, phone, cubes, sparkles };
}

export class Hina3DController {
  constructor({ canvas, hitBoxEl = null, onClick = null, onDragChange = null, mode = "app" }) {
    this.canvas = canvas;
    this.hitBoxEl = hitBoxEl;
    this.onClick = onClick;
    this.onDragChange = onDragChange;
    this.mode = mode;

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(34, 1, 0.1, 40);
    this.renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setClearColor(0x000000, 0);

    // Crisp anime key + rim lights
    this.scene.add(new THREE.AmbientLight(0xffffff, 1.35));
    const key = new THREE.DirectionalLight(0xfff5fb, 1.45);
    key.position.set(2.5, 4.5, 4);
    this.scene.add(key);
    const rim = new THREE.DirectionalLight(0xa78bfa, 0.85);
    rim.position.set(-3, 2, -2);
    this.scene.add(rim);

    this.gradMap = makeToonGradient();
    this.avatarGroup = new THREE.Group();
    this.scene.add(this.avatarGroup);
    this.props = buildWorkProps();
    this.scene.add(this.props.group);

    this.builtin = buildStylizedAnimeHina(this.gradMap);
    this.avatarGroup.add(this.builtin.root);
    this.vrm = null;
    this.vrmVersion = -1;

    // Locomotion & Behavior State
    this.worldSpanX = mode === "pet" ? 0.55 : 2.35;
    this.posX = mode === "pet" ? 0 : 1.15;
    this.posY = 0;
    this.targetX = this.posX;
    this.facing = -0.35;
    this.idleBehavior = "sit"; // sit | walk | relax | vibe
    this.behaviorUntil = 4.0;
    this.activity = "idle";
    this.mood = "idle";
    this.isSpeaking = false;
    this.mouseNorm = { x: 0, y: 0 };
    this.blinkTimer = 2.8;
    this.blinkAmt = 0;
    this.dragging = false;
    this.dragMoved = false;
    this.clock = new THREE.Clock();
    this.elapsed = 0;
    this.rafId = null;
    this.enabled = true;

    this._bindEvents();
    this.resize();
    this._animate();
  }

  _bindEvents() {
    window.addEventListener("resize", () => this.resize());
    window.addEventListener("pointermove", (e) => {
      const w = Math.max(1, window.innerWidth);
      const h = Math.max(1, window.innerHeight);
      this.mouseNorm.x = (e.clientX / w) * 2 - 1;
      this.mouseNorm.y = -((e.clientY / h) * 2 - 1);

      if (this.dragging && this.mode === "app") {
        this.dragMoved = true;
        const worldX = this.mouseNorm.x * this.worldSpanX;
        this.posX = THREE.MathUtils.clamp(worldX, -this.worldSpanX, this.worldSpanX);
        this.targetX = this.posX;
        this.posY = 0.28;
      }
    });

    window.addEventListener("pointerup", () => {
      if (this.dragging) {
        this.dragging = false;
        this.posY = 0;
        if (this.onDragChange) this.onDragChange(false);
        if (!this.dragMoved && this.onClick) this.onClick();
      }
    });

    if (this.hitBoxEl) {
      this.hitBoxEl.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        this.dragging = true;
        this.dragMoved = false;
        if (this.onDragChange) this.onDragChange(true);
      });
    }
  }

  resize() {
    const rect = this.canvas.parentElement ? this.canvas.parentElement.getBoundingClientRect() : { width: 340, height: 340 };
    const w = Math.max(64, Math.round(rect.width));
    const h = Math.max(64, Math.round(rect.height));
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    if (this.mode === "pet") {
      this.camera.position.set(0, 1.0, 3.3);
      this.camera.lookAt(0, 0.85, 0);
      this.worldSpanX = 0.45;
    } else {
      const compact = w < 520;
      const dist = compact ? 3.35 : 3.15;
      this.camera.position.set(0, 0.92, dist);
      this.camera.lookAt(0, 0.88, 0);
      const vFov = THREE.MathUtils.degToRad(this.camera.fov);
      const halfH = Math.tan(vFov / 2) * dist;
      const halfW = halfH * this.camera.aspect;
      this.worldSpanX = Math.max(0.55, halfW - 0.55);
      this.posX = THREE.MathUtils.clamp(this.posX, -this.worldSpanX, this.worldSpanX);
    }
    this.camera.updateProjectionMatrix();
  }

  setState({ mood, activity, speaking, enabled, avatarUrl, avatarVersion }) {
    if (typeof enabled === "boolean") {
      this.enabled = enabled;
      this.canvas.style.display = enabled ? "block" : "none";
      if (this.hitBoxEl) this.hitBoxEl.style.display = enabled ? "block" : "none";
    }
    const prevAct = this.activity;
    this.mood = mood || "idle";
    this.activity = activity || (this.mood === "idle" ? "idle" : this.mood);
    this.isSpeaking = Boolean(speaking);
    if (prevAct !== this.activity) {
      const pose = this._computePose();
      this._updateProps(pose);
      this._updateHitBoxOverlay();
    }

    if (typeof avatarVersion === "number" && avatarVersion !== this.vrmVersion) {
      this.vrmVersion = avatarVersion;
      if (avatarUrl) {
        this.loadVRM(`${avatarUrl}?v=${avatarVersion}`);
      } else {
        this.unloadVRM();
      }
    }
  }

  triggerBehavior(kind) {
    this.activity = "idle";
    this.idleBehavior = kind;
    this.behaviorUntil = this.elapsed + 8.0;
    if (kind === "walk") {
      this.targetX = (this.posX > 0 ? -1 : 1) * this.worldSpanX * 0.75;
    }
  }

  unloadVRM() {
    if (this.vrm) {
      this.avatarGroup.remove(this.vrm.scene);
      this.vrm = null;
    }
    this.builtin.root.visible = true;
  }

  async loadVRM(url) {
    try {
      const loader = new GLTFLoader();
      loader.register((parser) => new VRMLoaderPlugin(parser));
      const gltf = await loader.loadAsync(url);
      const vrm = gltf.userData.vrm;
      if (!vrm) return;
      VRMUtils.removeUnnecessaryVertices(gltf.scene);
      VRMUtils.rotateVRM0(vrm);
      const box = new THREE.Box3().setFromObject(vrm.scene);
      const size = new THREE.Vector3();
      box.getSize(size);
      if (size.y > 0.1) {
        const s = 1.62 / size.y;
        vrm.scene.scale.setScalar(s);
        box.setFromObject(vrm.scene);
        vrm.scene.position.y -= box.min.y;
      }
      this.unloadVRM();
      this.vrm = vrm;
      this.builtin.root.visible = false;
      this.avatarGroup.add(vrm.scene);
    } catch (err) {
      console.warn("[HINA 3D] Failed to load VRM, falling back to built-in Hina:", err);
      this.unloadVRM();
    }
  }

  _updateBehavior(dt) {
    this.elapsed += dt;
    this.blinkTimer -= dt;
    if (this.blinkTimer <= 0) {
      this.blinkTimer = 2.6 + Math.random() * 2.4;
    }
    this.blinkAmt = this.blinkTimer < 0.14 ? Math.sin((this.blinkTimer / 0.14) * Math.PI) : 0;

    if (this.dragging) return;

    const act = this.activity;
    if (act !== "idle") {
      // Move smoothly toward a comfortable work spot if too close to edges
      if (Math.abs(this.posX) > this.worldSpanX * 0.82) {
        this.targetX = THREE.MathUtils.clamp(this.posX, -this.worldSpanX * 0.65, this.worldSpanX * 0.65);
      } else {
        this.targetX = this.posX;
      }
      const dx = this.targetX - this.posX;
      if (Math.abs(dx) > 0.04) {
        this.posX += Math.sign(dx) * Math.min(Math.abs(dx), dt * 0.85);
        this.facing = THREE.MathUtils.lerp(this.facing, Math.sign(dx) * 0.7, 0.12);
      } else {
        this.facing = THREE.MathUtils.lerp(this.facing, this.mouseNorm.x * 0.35, 0.08);
      }
      return;
    }

    if (this.elapsed > this.behaviorUntil) {
      const choices = ["walk", "sit", "relax", "vibe"];
      const next = choices[Math.floor(Math.random() * choices.length)];
      this.idleBehavior = next;
      if (next === "walk") {
        this.targetX = (Math.random() * 2 - 1) * this.worldSpanX * 0.85;
        this.behaviorUntil = this.elapsed + 4.5;
      } else {
        this.targetX = this.posX;
        this.behaviorUntil = this.elapsed + (4.0 + Math.random() * 4.5);
      }
    }

    if (this.idleBehavior === "walk") {
      const dx = this.targetX - this.posX;
      if (Math.abs(dx) > 0.05) {
        this.posX += Math.sign(dx) * Math.min(Math.abs(dx), dt * 0.68);
        this.facing = THREE.MathUtils.lerp(this.facing, Math.sign(dx) * 0.9, 0.15);
      } else {
        this.idleBehavior = Math.random() > 0.45 ? "sit" : "relax";
        this.behaviorUntil = this.elapsed + 5.0;
      }
    } else {
      this.facing = THREE.MathUtils.lerp(this.facing, this.mouseNorm.x * 0.42, 0.07);
    }
  }

  _computePose() {
    const t = this.elapsed;
    const act = this.dragging ? "dangle" : (this.activity !== "idle" ? this.activity : this.idleBehavior);
    const p = {
      hipsY: 0.92,
      hipsRotY: 0,
      spineX: 0,
      chestY: 0,
      headX: -this.mouseNorm.y * 0.14,
      headY: this.mouseNorm.x * 0.25,
      headZ: 0,
      lShoulderX: 0.05, lShoulderZ: 0.14, lElbowX: -0.18,
      rShoulderX: 0.05, rShoulderZ: -0.14, rElbowX: -0.18,
      lHipX: 0, lHipZ: 0.04, lKneeX: 0.04,
      rHipX: 0, rHipZ: -0.04, rKneeX: 0.04,
      expr: "idle",
      prop: "none",
    };

    if (act === "dangle") {
      p.hipsY = 0.88;
      p.headZ = Math.sin(t * 7) * 0.16;
      p.lHipX = 0.25 + Math.sin(t * 11) * 0.35;
      p.rHipX = 0.25 - Math.sin(t * 11) * 0.35;
      p.lKneeX = 0.6;
      p.rKneeX = 0.6;
      p.lShoulderZ = 0.9 + Math.sin(t * 9) * 0.2;
      p.rShoulderZ = -0.9 - Math.sin(t * 9) * 0.2;
      p.expr = "clumsy";
    } else if (act === "walk") {
      const s = Math.sin(t * 6.5);
      p.hipsY = 0.92 + Math.abs(s) * 0.045;
      p.spineX = 0.06;
      p.lHipX = s * 0.55;
      p.rHipX = -s * 0.55;
      p.lKneeX = Math.max(0, -s * 0.58) + 0.08;
      p.rKneeX = Math.max(0, s * 0.58) + 0.08;
      p.lShoulderX = -s * 0.45;
      p.rShoulderX = s * 0.45;
      p.lElbowX = -0.35;
      p.rElbowX = -0.35;
    } else if (act === "sit") {
      // Sitting on the composer ledge swinging legs happily!
      p.hipsY = 0.46;
      p.spineX = -0.05 + Math.sin(t * 1.8) * 0.03;
      p.headZ = Math.sin(t * 1.4) * 0.06;
      p.lHipX = -1.38;
      p.rHipX = -1.38;
      p.lKneeX = 1.25 + Math.sin(t * 3.1) * 0.28;
      p.rKneeX = 1.25 - Math.sin(t * 3.1) * 0.28;
      p.lShoulderX = 0.12;
      p.lShoulderZ = 0.22;
      p.lElbowX = -0.45;
      p.rShoulderX = 0.12;
      p.rShoulderZ = -0.22;
      p.rElbowX = -0.45;
    } else if (act === "vibe") {
      const b = Math.sin(t * 5.2);
      p.hipsY = 0.90 + Math.abs(b) * 0.04;
      p.headZ = b * 0.12;
      p.chestY = b * 0.08;
      p.lShoulderX = -0.3;
      p.lShoulderZ = 0.45;
      p.lElbowX = -1.45; // touch left headset earcup happily
      p.rShoulderZ = -0.25;
      p.rElbowX = -0.4 + b * 0.25;
      p.expr = "happy";
    } else if (act === "coding" || act === "working") {
      p.hipsY = 0.48;
      p.spineX = 0.18;
      p.headX = 0.22;
      p.lHipX = -1.38;
      p.rHipX = -1.38;
      p.lKneeX = 1.35;
      p.rKneeX = 1.35;
      const typeL = Math.sin(t * 18) * 0.12;
      const typeR = Math.cos(t * 19) * 0.12;
      p.lShoulderX = -0.78 + typeL;
      p.lShoulderZ = 0.05;
      p.lElbowX = -0.72 - typeL;
      p.rShoulderX = -0.78 + typeR;
      p.rShoulderZ = -0.05;
      p.rElbowX = -0.72 - typeR;
      p.expr = "coding";
      p.prop = "laptop";
    } else if (act === "scanning") {
      p.hipsY = 0.91 + Math.sin(t * 2.5) * 0.02;
      p.spineX = 0.14;
      p.headX = 0.08;
      p.headY = Math.sin(t * 1.9) * 0.35;
      p.rShoulderX = -1.1;
      p.rShoulderZ = -0.15;
      p.rElbowX = -1.25; // touching headset/AR visor
      p.lShoulderX = 0.15;
      p.lShoulderZ = 0.2;
      p.expr = "scanning";
      p.prop = "scanner";
    } else if (act === "mobile") {
      p.hipsY = 0.91;
      p.headX = 0.22;
      p.rShoulderX = -0.88;
      p.rElbowX = -0.95;
      p.lShoulderX = -0.65;
      p.lElbowX = -0.9 + Math.sin(t * 10) * 0.14;
      p.expr = "coding";
      p.prop = "phone";
    } else if (act === "thinking" || act === "browser" || act === "system") {
      p.hipsY = 0.92 + Math.sin(t * 2.2) * 0.02;
      p.headZ = 0.14 + Math.sin(t * 1.5) * 0.05;
      p.rShoulderX = -0.95;
      p.rElbowX = -1.35; // hand to chin thinking pose
      p.lShoulderZ = 0.22;
      p.lElbowX = -0.6;
      p.expr = "coding";
      p.prop = "cubes";
    } else if (act === "happy") {
      const jump = Math.abs(Math.sin(t * 6.5)) * 0.18;
      p.hipsY = 0.92 + jump;
      p.lShoulderX = -2.45 + Math.sin(t * 8) * 0.15;
      p.lShoulderZ = 0.35;
      p.rShoulderX = -2.45 - Math.sin(t * 8) * 0.15;
      p.rShoulderZ = -0.35;
      p.lKneeX = jump * 1.2;
      p.rKneeX = jump * 1.2;
      p.expr = "happy";
      p.prop = "sparkles";
    } else if (act === "clumsy") {
      p.hipsY = 0.87;
      p.spineX = -0.1;
      p.headZ = Math.sin(t * 12) * 0.2;
      p.lShoulderX = -0.9 + Math.sin(t * 14) * 0.35;
      p.lShoulderZ = 0.6;
      p.rShoulderX = -0.9 - Math.sin(t * 14) * 0.35;
      p.rShoulderZ = -0.6;
      p.expr = "clumsy";
    } else {
      // Relaxed lively idle
      const breath = Math.sin(t * 2.1);
      p.hipsY = 0.92 + breath * 0.015;
      p.headZ = Math.sin(t * 1.1) * 0.06;
      p.lShoulderZ = 0.16 + breath * 0.03;
      p.rShoulderZ = -0.16 - breath * 0.03;
      p.lElbowX = -0.28;
      p.rElbowX = -0.28;
    }

    return p;
  }

  _applyBuiltinPose(p) {
    const b = this.builtin.bones;
    const t = this.elapsed;
    b.hips.position.y = p.hipsY;
    b.hips.rotation.y = p.hipsRotY;
    b.spine.rotation.x = p.spineX;
    b.chest.rotation.y = p.chestY;
    b.head.rotation.set(p.headX, p.headY, p.headZ);

    b.leftArm.shoulder.rotation.set(p.lShoulderX, 0, p.lShoulderZ);
    b.leftArm.elbow.rotation.set(p.lElbowX, 0, 0);
    b.rightArm.shoulder.rotation.set(p.rShoulderX, 0, p.rShoulderZ);
    b.rightArm.elbow.rotation.set(p.rElbowX, 0, 0);

    b.leftLeg.hip.rotation.set(p.lHipX, 0, p.lHipZ);
    b.leftLeg.knee.rotation.set(p.lKneeX, 0, 0);
    b.rightLeg.hip.rotation.set(p.rHipX, 0, p.rHipZ);
    b.rightLeg.knee.rotation.set(p.rKneeX, 0, 0);

    // Hair tail spring sway
    for (let i = 0; i < this.builtin.hairTails.length; i++) {
      const s = i === 0 ? -1 : 1;
      const tail = this.builtin.hairTails[i];
      tail.rotation.z = s * (0.14 + Math.sin(t * 3.6 + i) * 0.07);
      tail.rotation.x = Math.max(0.06, p.spineX + Math.abs(this.targetX - this.posX) * 0.25);
    }

    // Dynamic anime eyes & lip-sync
    const mouthAmt = this.isSpeaking ? 0.35 + 0.55 * Math.abs(Math.sin(t * 14)) : 0;
    const key = `${p.expr}|${Math.round(this.blinkAmt * 5)}|${Math.round(mouthAmt * 6)}`;
    if (key !== this.builtin.lastExprKey) {
      this.builtin.lastExprKey = key;
      drawAnimeFaceCanvas(this.builtin.faceCtx, p.expr, this.blinkAmt, mouthAmt);
      this.builtin.faceTex.needsUpdate = true;
    }
  }

  _applyVRMPose(p, dt) {
    const hm = this.vrm.humanoid;
    const setBone = (name, rx, ry, rz) => {
      const node = hm.getNormalizedBoneNode(name);
      if (node) node.rotation.set(rx, ry, rz);
    };
    const hipsNode = hm.getNormalizedBoneNode("hips");
    if (hipsNode) hipsNode.position.y = p.hipsY - 0.92;
    setBone("spine", -p.spineX, 0, 0);
    setBone("chest", 0, p.chestY, 0);
    setBone("head", -p.headX, p.headY, p.headZ);
    // VRM arms start in T-pose (horizontal), so offset Z from T-pose cleanly
    setBone("leftUpperArm", p.lShoulderX, 0, -(1.25 - p.lShoulderZ));
    setBone("leftLowerArm", 0, Math.abs(p.lElbowX), 0);
    setBone("rightUpperArm", p.rShoulderX, 0, 1.25 + p.rShoulderZ);
    setBone("rightLowerArm", 0, -Math.abs(p.rElbowX), 0);
    setBone("leftUpperLeg", -p.lHipX, 0, -p.lHipZ);
    setBone("leftLowerLeg", -p.lKneeX, 0, 0);
    setBone("rightUpperLeg", -p.rHipX, 0, -p.rHipZ);
    setBone("rightLowerLeg", -p.rKneeX, 0, 0);

    const em = this.vrm.expressionManager;
    if (em) {
      em.setValue("blink", this.blinkAmt);
      em.setValue("happy", p.expr === "happy" ? 1 : 0);
      em.setValue("surprised", p.expr === "clumsy" ? 0.85 : 0);
      em.setValue("aa", this.isSpeaking ? 0.35 + 0.55 * Math.abs(Math.sin(this.elapsed * 14)) : 0);
    }
    this.vrm.update(dt);
  }

  _updateProps(p) {
    const pr = this.props;
    const t = this.elapsed;
    pr.group.position.set(this.posX, this.posY, 0);
    pr.group.rotation.y = this.facing;

    pr.laptop.visible = p.prop === "laptop";
    if (pr.laptop.visible) {
      pr.laptop.position.set(0, 0.56, 0.42);
      pr.screen.material.opacity = 0.32 + 0.14 * Math.sin(t * 7);
    }

    pr.scanner.visible = p.prop === "scanner";
    if (pr.scanner.visible) {
      pr.scanner.position.set(0, 1.26, 0.46);
      pr.scanRing1.rotation.z = t * 2.5;
      pr.scanRing2.rotation.z = -t * 3.8;
    }

    pr.phone.visible = p.prop === "phone";
    if (pr.phone.visible) {
      pr.phone.position.set(0.14, 1.05, 0.36);
      pr.phone.rotation.set(-0.35, -0.3, 0);
    }

    pr.cubes.visible = p.prop === "cubes";
    if (pr.cubes.visible) {
      pr.cubes.children.forEach((c, i) => {
        const ang = t * 1.8 + i * 2.1;
        c.position.set(Math.cos(ang) * 0.42, 1.22 + Math.sin(t * 3 + i) * 0.08, Math.sin(ang) * 0.25);
        c.rotation.set(t + i, t * 1.3, 0);
      });
    }

    pr.sparkles.visible = p.prop === "sparkles";
    if (pr.sparkles.visible) {
      pr.sparkles.children.forEach((sp, i) => {
        const ang = t * 2.6 + (i / 8) * Math.PI * 2;
        const rad = 0.42 + Math.sin(t * 4 + i) * 0.12;
        sp.position.set(Math.cos(ang) * rad, 1.1 + ((t * 0.6 + i * 0.15) % 0.7), Math.sin(ang) * 0.25);
        sp.rotation.y = t * 4;
      });
    }
  }

  _updateHitBoxOverlay() {
    if (!this.hitBoxEl) return;
    const worldCenter = new THREE.Vector3(this.posX, this.posY + (this.idleBehavior === "sit" || this.activity === "coding" ? 0.56 : 0.78), 0);
    worldCenter.project(this.camera);
    const cw = this.canvas.clientWidth || 1;
    const ch = this.canvas.clientHeight || 1;
    const sx = (worldCenter.x * 0.5 + 0.5) * cw;
    const sy = (-worldCenter.y * 0.5 + 0.5) * ch;
    const bw = this.mode === "pet" ? 170 : 124;
    const bh = this.mode === "pet" ? 210 : 185;
    this.hitBoxEl.style.width = `${bw}px`;
    this.hitBoxEl.style.height = `${bh}px`;
    this.hitBoxEl.style.left = `${Math.round(sx - bw / 2)}px`;
    this.hitBoxEl.style.top = `${Math.round(sy - bh / 2)}px`;
  }

  _animate() {
    this.rafId = requestAnimationFrame(() => this._animate());
    if (!this.enabled) return;
    const dt = Math.min(this.clock.getDelta(), 0.05);
    this._updateBehavior(dt);
    const pose = this._computePose();

    this.avatarGroup.position.set(this.posX, this.posY, 0);
    this.avatarGroup.rotation.y = this.facing;

    if (this.vrm) {
      this._applyVRMPose(pose, dt);
    } else {
      this._applyBuiltinPose(pose);
    }

    this._updateProps(pose);
    this._updateHitBoxOverlay();
    this.renderer.render(this.scene, this.camera);
  }
}

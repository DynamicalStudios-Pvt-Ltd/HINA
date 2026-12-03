import { THREE, GLTFLoader, VRMLoaderPlugin, VRMUtils } from "/vendor/hina3d_vendor.mjs";

function makeToonGradient() {
  const data = new Uint8Array([
    145, 145, 162, 255,
    212, 212, 224, 255,
    255, 255, 255, 255,
  ]);
  const tex = new THREE.DataTexture(data, 3, 1, THREE.RGBAFormat);
  tex.minFilter = THREE.NearestFilter;
  tex.magFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  return tex;
}

function makeHairTexture(isBun = false) {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d");

  ctx.fillStyle = "#8eaaf0";
  ctx.fillRect(0, 0, 256, 256);

  for (let i = 0; i < 64; i++) {
    const x = (i / 64) * 256;
    ctx.strokeStyle = i % 3 === 0 ? "rgba(92, 118, 206, 0.38)" : "rgba(196, 216, 255, 0.42)";
    ctx.lineWidth = 1.6 + (i % 2);
    ctx.beginPath();
    if (isBun) {
      ctx.arc(128, 128, 10 + i * 2.0, 0, Math.PI * 1.6);
    } else {
      ctx.moveTo(x, 0);
      ctx.lineTo(x + Math.sin(i * 0.7) * 3, 256);
    }
    ctx.stroke();
  }

  if (!isBun) {
    const g = ctx.createLinearGradient(0, 68, 0, 122);
    g.addColorStop(0, "rgba(255,255,255,0)");
    g.addColorStop(0.5, "rgba(240,247,255,0.58)");
    g.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 68, 256, 54);
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  return tex;
}

function drawDragonMotifs(ctx, regions) {
  for (const [cx, cy, r, rot] of regions) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(rot);
    const gold = ctx.createRadialGradient(0, 0, r * 0.1, 0, 0, r);
    gold.addColorStop(0, "#fef08a");
    gold.addColorStop(0.55, "#eab308");
    gold.addColorStop(1, "#a16207");
    ctx.strokeStyle = gold;
    ctx.fillStyle = "rgba(234, 179, 8, 0.25)";
    ctx.lineWidth = 4.2;
    ctx.beginPath();
    ctx.arc(0, 0, r * 0.7, 0.2, Math.PI * 1.65);
    ctx.stroke();
    ctx.fill();
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.arc(r * 0.14, -r * 0.08, r * 0.34, 0, Math.PI * 1.45);
    ctx.stroke();
    ctx.restore();
  }
}

function makeTorsoQipaoTexture() {
  // UV on LatheGeometry: u=0.25 or u=0.5 depends on angle; in Three.js LatheGeometry:
  // phi=0 -> +X? Wait: Three LatheGeometry builds x = r*sin(phi), z = r*cos(phi)!
  // So u=0 & u=1 is FRONT (+Z), u=0.25 is +X (left), u=0.5 is BACK (-Z), u=0.75 is -X (right)!
  // Let's map x in canvas seamlessly across FRONT (edges u=0..0.2 & 0.8..1.0) and BACK (u=0.35..0.65)!
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext("2d");

  // Warm porcelain skin base (covers upper chest, shoulders, exposed side torso & keyhole!)
  ctx.fillStyle = "#ffe8dc";
  ctx.fillRect(0, 0, 512, 512);

  // Subtle collarbone & chest contour shading near top
  ctx.fillStyle = "rgba(232, 178, 158, 0.32)";
  ctx.fillRect(0, 82, 512, 18);

  // Obsidian silk bodice panel wrapping across front (x around 0..108 and 404..512) + back waist (190..322)
  const paintPanel = (x0, x1) => {
    const w = x1 - x0;
    const mid = (x0 + x1) * 0.5;
    // Lower waist wrap full width slightly arched
    ctx.fillStyle = "#13131d";
    ctx.beginPath();
    ctx.moveTo(x0, 512);
    ctx.lineTo(x0, 235);
    ctx.quadraticCurveTo(mid, 145, x1, 235);
    ctx.lineTo(x1, 512);
    ctx.closePath();
    ctx.fill();

    // Gold trim along neckline curve
    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(x0, 235);
    ctx.quadraticCurveTo(mid, 145, x1, 235);
    ctx.stroke();
  };

  // Front dress bodice centered at u=0 / u=1 (Three.js Lathe seam +Z)
  ctx.fillStyle = "#13131d";
  // Left half of front (+X side, x=0..118)
  ctx.beginPath();
  ctx.moveTo(0, 512);
  ctx.lineTo(0, 158);
  ctx.quadraticCurveTo(80, 180, 118, 300);
  ctx.lineTo(132, 512);
  ctx.closePath();
  ctx.fill();
  // Right half of front (-X side, x=394..512)
  ctx.beginPath();
  ctx.moveTo(512, 512);
  ctx.lineTo(512, 158);
  ctx.quadraticCurveTo(432, 180, 394, 300);
  ctx.lineTo(380, 512);
  ctx.closePath();
  ctx.fill();

  // Back dress waist/panel centered at u=0.5 (x=196..316), leaving open sides & upper back!
  paintPanel(194, 318);

  // Sweetheart keyhole cutout + halter gold trim on front center (x=0..28 & 484..512)
  ctx.fillStyle = "#ffe8dc";
  ctx.beginPath();
  ctx.ellipse(0, 175, 22, 42, 0, 0, Math.PI * 2);
  ctx.ellipse(512, 175, 22, 42, 0, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = "#facc15";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.ellipse(0, 175, 22, 42, 0, 0, Math.PI * 2);
  ctx.stroke();
  ctx.beginPath();
  ctx.ellipse(512, 175, 22, 42, 0, 0, Math.PI * 2);
  ctx.stroke();

  // Gold edge piping along left/right open-side cutouts
  ctx.strokeStyle = "#eab308";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(118, 300);
  ctx.lineTo(132, 512);
  ctx.moveTo(394, 300);
  ctx.lineTo(380, 512);
  ctx.stroke();

  // Gold dragon motif on front bust/waist & back
  drawDragonMotifs(ctx, [
    [52, 290, 40, 0.4],
    [460, 290, 40, -0.4],
    [256, 370, 44, 0.7],
    [35, 420, 36, -0.3],
    [477, 420, 36, 0.3],
  ]);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  return tex;
}

function makeGoldDragonDressTexture() {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext("2d");

  const bg = ctx.createLinearGradient(0, 0, 512, 512);
  bg.addColorStop(0, "#14141e");
  bg.addColorStop(0.5, "#191926");
  bg.addColorStop(1, "#0d0d14");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 512, 512);

  drawDragonMotifs(ctx, [
    [175, 155, 56, 0.3],
    [335, 275, 62, -0.5],
    [215, 385, 52, 0.9],
    [360, 125, 38, 1.4],
  ]);

  ctx.strokeStyle = "#facc15";
  ctx.lineWidth = 5;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(145, 115);
  ctx.bezierCurveTo(295, 160, 180, 305, 345, 405);
  ctx.stroke();

  // Crisp gold border piping along slit edges & hem
  ctx.fillStyle = "#eab308";
  ctx.fillRect(0, 0, 14, 512);
  ctx.fillRect(498, 0, 14, 512);
  ctx.fillRect(0, 496, 512, 16);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function drawAnimeFaceCanvas(ctx, expr, blinkAmt, mouthAmt) {
  const w = ctx.canvas.width;
  const h = ctx.canvas.height;
  ctx.clearRect(0, 0, w, h);

  ctx.fillStyle = "#ffe8dc";
  ctx.fillRect(0, 0, w, h);

  // Soft blush + anime hatching
  const highBlush = expr === "shy" ? 0.92 : (expr === "clumsy" || expr === "happy" || expr === "excited" || expr === "proud" ? 0.68 : 0.48);
  const blushAlpha = highBlush;
  ctx.fillStyle = `rgba(255, 118, 148, ${blushAlpha * 0.72})`;
  for (const sx of [0.28, 0.72]) {
    ctx.beginPath();
    ctx.ellipse(w * sx, h * 0.605, 28, 11, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = `rgba(244, 92, 126, ${blushAlpha})`;
    ctx.lineWidth = 1.8;
    for (let k = -2; k <= 2; k++) {
      ctx.beginPath();
      ctx.moveTo(w * sx + k * 7 - 2, h * 0.625);
      ctx.lineTo(w * sx + k * 7 + 3, h * 0.585);
      ctx.stroke();
    }
  }

  // Tiny sculpted nose shadow
  ctx.fillStyle = "rgba(210, 140, 124, 0.65)";
  ctx.beginPath();
  ctx.ellipse(w * 0.5, h * 0.59, 2.5, 4, 0, 0, Math.PI * 2);
  ctx.fill();

  const drawEye = (cx, isLeft) => {
    const cy = h * 0.495;
    const dir = isLeft ? -1 : 1;

    if (expr === "clumsy") {
      ctx.strokeStyle = "#141020";
      ctx.lineWidth = 5;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.beginPath();
      ctx.moveTo(cx - dir * 22, cy - 11);
      ctx.lineTo(cx + dir * 16, cy);
      ctx.lineTo(cx - dir * 22, cy + 11);
      ctx.stroke();
      return;
    }

    if (expr === "happy" || expr === "proud") {
      ctx.strokeStyle = "#141020";
      ctx.lineWidth = 5;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.arc(cx, cy + 9, 21, Math.PI * 1.15, Math.PI * 1.85);
      ctx.stroke();
      return;
    }

    const lidRelax =
      expr === "scanning" || expr === "curious" ? 0.94 :
      expr === "excited" ? 0.98 :
      expr === "smug" ? 0.54 :
      expr === "sleepy" ? 0.30 :
      expr === "shy" ? 0.70 : 0.78;
    const openH = Math.max(0.06, (1 - blinkAmt) * lidRelax);

    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(1, openH);

    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.ellipse(0, 0, 26, 25, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "rgba(120, 128, 165, 0.22)";
    ctx.beginPath();
    ctx.ellipse(0, -10, 25, 14, 0, 0, Math.PI * 2);
    ctx.fill();

    // Luminous Golden-Amber Iris
    const irisOffsetY = expr === "smug" ? 2.5 : (expr === "sleepy" ? 4 : 1);
    const irisOffsetX = expr === "shy" ? (isLeft ? 4 : 4) : 0;
    const grad = ctx.createRadialGradient(irisOffsetX, irisOffsetY + 2, 4, irisOffsetX, irisOffsetY, 22);
    grad.addColorStop(0, "#713f12");
    grad.addColorStop(0.32, "#facc15");
    grad.addColorStop(0.76, "#fef08a");
    grad.addColorStop(1, "#a16207");
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.ellipse(irisOffsetX, irisOffsetY, 18.5, 20, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = "#422006";
    ctx.lineWidth = 2.4;
    ctx.stroke();

    ctx.fillStyle = "#1b140d";
    ctx.beginPath();
    ctx.ellipse(irisOffsetX, irisOffsetY, 6.2, 8.2, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.ellipse(irisOffsetX - 6.5, irisOffsetY - 8, 5.2, 6, -0.25, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(irisOffsetX + 6.5, irisOffsetY + 7, 2.8, 0, Math.PI * 2);
    ctx.fill();

    if (expr === "excited") {
      // Twinkling anime star catchlight inside each eye
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.moveTo(irisOffsetX + 1, irisOffsetY - 12);
      ctx.lineTo(irisOffsetX + 3.5, irisOffsetY - 5);
      ctx.lineTo(irisOffsetX + 9, irisOffsetY - 3);
      ctx.lineTo(irisOffsetX + 3.5, irisOffsetY - 1);
      ctx.lineTo(irisOffsetX + 1, irisOffsetY + 5);
      ctx.lineTo(irisOffsetX - 1.5, irisOffsetY - 1);
      ctx.lineTo(irisOffsetX - 7, irisOffsetY - 3);
      ctx.lineTo(irisOffsetX - 1.5, irisOffsetY - 5);
      ctx.closePath();
      ctx.fill();
    }

    ctx.restore();

    const topY = cy - 22 * openH;
    ctx.strokeStyle = "#111019";
    ctx.lineWidth = 6.2;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(cx - dir * 24, topY + (expr === "smug" ? 2 : 6));
    ctx.quadraticCurveTo(cx, topY - (expr === "smug" ? 2 : 8), cx + dir * 27, topY + 4);
    ctx.stroke();

    ctx.lineWidth = 3.8;
    ctx.beginPath();
    ctx.moveTo(cx + dir * 23, topY + 4);
    ctx.lineTo(cx + dir * 34, topY - (expr === "sleepy" ? 0 : 4));
    ctx.stroke();

    if (openH > 0.3) {
      const botY = cy + 23 * openH;
      ctx.strokeStyle = "#191522";
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(cx - 17, botY - 2);
      ctx.quadraticCurveTo(cx, botY + 2, cx + 17, botY - 2);
      ctx.stroke();
      for (const lx of [-11, -3, 5, 13]) {
        ctx.beginPath();
        ctx.moveTo(cx + lx, botY);
        ctx.lineTo(cx + lx + dir * 2, botY + 6);
        ctx.stroke();
      }
    }
  };

  drawEye(w * 0.34, true);
  drawEye(w * 0.66, false);

  ctx.strokeStyle = "#33417a";
  ctx.lineWidth = 3;
  ctx.lineCap = "round";
  for (const side of [-1, 1]) {
    const bx = w * (side < 0 ? 0.34 : 0.66);
    const tilt =
      expr === "clumsy" || expr === "shy" ? side * 7 :
      expr === "coding" ? -side * 5 :
      expr === "smug" ? (side < 0 ? 5 : -6) :
      expr === "curious" ? (side < 0 ? -2 : -7) :
      expr === "sleepy" ? side * 4 :
      side * -3;
    const by = h * (expr === "excited" || expr === "curious" ? 0.335 : 0.355);
    ctx.beginPath();
    ctx.moveTo(bx - 16, by + tilt);
    ctx.quadraticCurveTo(bx, by - 6 - Math.abs(tilt) * 0.2, bx + 16, by - tilt);
    ctx.stroke();
  }

  // Visible Expressive Anime Mouth (slightly higher & crisper contrast!)
  const mx = w * 0.5;
  const my = h * 0.695;
  ctx.strokeStyle = "#3a1622";
  ctx.lineWidth = 4.2;
  ctx.lineCap = "round";
  if (mouthAmt > 0.16) {
    const hOpen = 6 + mouthAmt * 13;
    ctx.fillStyle = "#c93858";
    ctx.beginPath();
    ctx.ellipse(mx, my + 2, 12, hOpen, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else if (expr === "clumsy") {
    ctx.beginPath();
    ctx.moveTo(mx - 13, my + 2);
    ctx.quadraticCurveTo(mx - 6, my - 5, mx, my + 2);
    ctx.quadraticCurveTo(mx + 6, my + 8, mx + 13, my);
    ctx.stroke();
  } else if (expr === "happy" || expr === "excited") {
    ctx.fillStyle = "#c93858";
    ctx.beginPath();
    ctx.moveTo(mx - 15, my - 2);
    ctx.quadraticCurveTo(mx, my + (expr === "excited" ? 19 : 16), mx + 15, my - 2);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  } else if (expr === "smug") {
    ctx.beginPath();
    ctx.moveTo(mx - 12, my + 3);
    ctx.quadraticCurveTo(mx + 3, my + 5, mx + 15, my - 5);
    ctx.stroke();
  } else if (expr === "proud") {
    ctx.beginPath();
    ctx.moveTo(mx - 13, my);
    ctx.quadraticCurveTo(mx, my + 10, mx + 13, my - 1);
    ctx.stroke();
  } else if (expr === "curious") {
    ctx.fillStyle = "#d95370";
    ctx.beginPath();
    ctx.ellipse(mx, my + 3, 5.5, 6.8, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else if (expr === "sleepy") {
    ctx.fillStyle = "#c93858";
    ctx.beginPath();
    ctx.ellipse(mx, my + 3, 6.5, 4.5, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  } else if (expr === "shy") {
    ctx.beginPath();
    ctx.moveTo(mx - 9, my + 2);
    ctx.quadraticCurveTo(mx - 3, my + 5, mx, my + 2);
    ctx.quadraticCurveTo(mx + 4, my - 1, mx + 9, my + 2);
    ctx.stroke();
  } else {
    // Cute expressive anime lip line + subtle rosy tint
    ctx.fillStyle = "rgba(235, 110, 132, 0.38)";
    ctx.beginPath();
    ctx.ellipse(mx, my + 3, 9, 4, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.moveTo(mx - 11, my + 1);
    ctx.quadraticCurveTo(mx + 1, my + 6, mx + 11, my - 2);
    ctx.stroke();
  }
}

function deformAnimeHeadVertex(v) {
  if (v.y < 0) {
    const k = Math.min(1, -v.y / 0.148);
    v.x *= 1.0 - k * 0.34;
    v.z *= 1.0 - k * 0.18;
    if (v.z > 0) v.z += k * 0.012;
  } else {
    v.z *= 0.96;
  }
}

function makeAnimeHeadGeometry(radius, wSeg, hSeg, phiStart = 0, phiLen = Math.PI * 2, thetaStart = 0, thetaLen = Math.PI, preRotateY = 0) {
  const geo = new THREE.SphereGeometry(radius, wSeg, hSeg, phiStart, phiLen, thetaStart, thetaLen);
  if (preRotateY) geo.rotateY(preRotateY);
  const pos = geo.attributes.position;
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    deformAnimeHeadVertex(v);
    pos.setXYZ(i, v.x, v.y, v.z);
  }
  geo.computeVertexNormals();
  return geo;
}

function makeSculptedTorsoGeometry() {
  const pts = [
    new THREE.Vector2(0.001, -0.055),
    new THREE.Vector2(0.132, -0.045),
    new THREE.Vector2(0.128, 0.0),
    new THREE.Vector2(0.084, 0.095),
    new THREE.Vector2(0.094, 0.155),
    new THREE.Vector2(0.118, 0.215),
    new THREE.Vector2(0.106, 0.265),
    new THREE.Vector2(0.072, 0.305),
    new THREE.Vector2(0.001, 0.312),
  ];
  const geo = new THREE.LatheGeometry(pts, 32);
  geo.scale(1.0, 1.0, 0.78);
  geo.computeVertexNormals();
  return geo;
}

function makeTaperedLimb(rTop, rBot, len) {
  // Points ordered bottom-to-top (-len -> 0) so Three.js LatheGeometry normals point OUTWARD!
  const pts = [
    new THREE.Vector2(0.001, -len),
    new THREE.Vector2(rBot, -len * 0.97),
    new THREE.Vector2((rTop + rBot) * 0.5, -len * 0.7),
    new THREE.Vector2(rTop * 0.95, -len * 0.35),
    new THREE.Vector2(rTop, -len * 0.03),
    new THREE.Vector2(0.001, 0),
  ];
  const geo = new THREE.LatheGeometry(pts, 18);
  geo.computeVertexNormals();
  return geo;
}

function makeTaperedStrand(points, rBase, rTip = 0.003, flatZ = 0.45) {
  const curve = new THREE.CatmullRomCurve3(points);
  const segs = 18;
  const radSegs = 8;
  const frames = curve.computeFrenetFrames(segs, false);
  const positions = [];
  const uvs = [];
  const indices = [];

  for (let i = 0; i <= segs; i++) {
    const t = i / segs;
    const p = curve.getPointAt(t);
    const radius = rBase * Math.sin(Math.min(1, t * 1.15) * Math.PI * 0.5 + 0.2) * (1 - t * 0.9) + rTip;
    const N = frames.normals[i];
    const B = frames.binormals[i];
    for (let j = 0; j <= radSegs; j++) {
      const a = (j / radSegs) * Math.PI * 2;
      const sin = Math.sin(a) * radius;
      const cos = Math.cos(a) * radius * flatZ;
      const vx = p.x + cos * N.x + sin * B.x;
      const vy = p.y + cos * N.y + sin * B.y;
      const vz = p.z + cos * N.z + sin * B.z;
      positions.push(vx, vy, vz);
      uvs.push(j / radSegs, 1 - t);
    }
  }
  for (let i = 0; i < segs; i++) {
    for (let j = 0; j < radSegs; j++) {
      const a = i * (radSegs + 1) + j;
      const b = (i + 1) * (radSegs + 1) + j;
      const c = (i + 1) * (radSegs + 1) + (j + 1);
      const d = i * (radSegs + 1) + (j + 1);
      // Outward CCW winding order (flipped so normals point outward!)
      indices.push(a, d, b, b, d, c);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setIndex(indices);
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.computeVertexNormals();
  return geo;
}

function makeZigzagBand(radius, height, teeth = 12, thick = 0.005) {
  const rOut = radius + thick;
  const geo = new THREE.CylinderGeometry(rOut, rOut, height, teeth * 2, 1, true);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const y = pos.getY(i);
    const angle = Math.atan2(pos.getZ(i), pos.getX(i));
    const idx = Math.round(((angle + Math.PI) / (Math.PI * 2)) * teeth * 2);
    const peak = idx % 2 === 0 ? height * 0.45 : -height * 0.12;
    if (y > 0) pos.setY(i, y + peak);
    else pos.setY(i, y - (idx % 2 === 1 ? height * 0.22 : 0));
  }
  geo.computeVertexNormals();
  return geo;
}

function buildStylizedAnimeHina(gradMap) {
  const root = new THREE.Group();
  const outlineMat = new THREE.MeshBasicMaterial({ color: 0x0b0b12, side: THREE.BackSide });
  const toon = (color, opts = {}) =>
    new THREE.MeshToonMaterial({ color, gradientMap: gradMap, ...opts });

  const addOutlined = (parent, geo, mat, outlineScale = 1.02) => {
    const mesh = new THREE.Mesh(geo, mat);
    parent.add(mesh);
    if (outlineScale > 1) {
      const ol = new THREE.Mesh(geo, outlineMat);
      ol.scale.setScalar(outlineScale);
      mesh.add(ol);
    }
    return mesh;
  };

  const hairTex = makeHairTexture(false);
  const bunTex = makeHairTexture(true);
  const torsoQipaoTex = makeTorsoQipaoTexture();
  const dressTex = makeGoldDragonDressTexture();

  const skinMat = toon(0xffe8dc);
  const hairMat = toon(0xffffff, { map: hairTex });
  const bunMat = toon(0xffffff, { map: bunTex });
  const hairBackMat = toon(0x7c98e8, { map: hairTex });
  const torsoMat = toon(0xffffff, { map: torsoQipaoTex });
  const dressMat = toon(0xffffff, { map: dressTex, side: THREE.DoubleSide });
  const blackMat = toon(0x13131d);
  const goldMat = toon(0xf5c842, { emissive: 0x452d04, side: THREE.DoubleSide });
  const whiteGloveMat = toon(0xf6f7fb);
  const ribbonMat = toon(0x111118, { side: THREE.DoubleSide });

  // Dynamic Face Canvas
  const faceCanvas = document.createElement("canvas");
  faceCanvas.width = 256;
  faceCanvas.height = 256;
  const faceCtx = faceCanvas.getContext("2d");
  drawAnimeFaceCanvas(faceCtx, "idle", 0, 0);
  const faceTex = new THREE.CanvasTexture(faceCanvas);
  faceTex.colorSpace = THREE.SRGBColorSpace;
  const faceMat = new THREE.MeshToonMaterial({ map: faceTex, gradientMap: gradMap });

  // Skeleton
  const hips = new THREE.Group();
  hips.position.y = 0.94;
  root.add(hips);

  // Sleek short hip brief + dramatic high-slit dress panels aligned flush with waist
  const hipBrief = addOutlined(hips, new THREE.CylinderGeometry(0.118, 0.122, 0.07, 24), blackMat, 1.02);
  hipBrief.position.y = 0.01;
  hipBrief.scale.set(1.0, 1.0, 0.80);

  const frontSkirt = new THREE.Mesh(
    new THREE.CylinderGeometry(0.12, 0.172, 0.45, 22, 1, true, -Math.PI * 0.27, Math.PI * 0.54),
    dressMat
  );
  frontSkirt.position.y = -0.165;
  frontSkirt.scale.set(1.0, 1.0, 0.80);
  hips.add(frontSkirt);

  const backSkirt = new THREE.Mesh(
    new THREE.CylinderGeometry(0.12, 0.192, 0.49, 22, 1, true, Math.PI * 0.72, Math.PI * 0.56),
    dressMat
  );
  backSkirt.position.y = -0.185;
  backSkirt.scale.set(1.0, 1.0, 0.80);
  hips.add(backSkirt);

  // Spine + Seamless Sculpted Feminine Torso with Painted Qipao Halter + Gold Dragon Motifs
  const spine = new THREE.Group();
  spine.position.y = 0.03;
  hips.add(spine);

  const chest = new THREE.Group();
  chest.position.y = 0.04;
  spine.add(chest);

  addOutlined(chest, makeSculptedTorsoGeometry(), torsoMat, 1.016);

  // Smooth collarbone & shoulder slope bridge so shoulders flow organically into upper arms
  const shoulderBridge = addOutlined(chest, new THREE.SphereGeometry(0.115, 22, 16), skinMat, 1.016);
  shoulderBridge.position.set(0, 0.278, -0.005);
  shoulderBridge.scale.set(1.18, 0.30, 0.58);

  // High Black Qipao Mandarin Collar + Gold Trim + Clasp + Halter Straps
  const neck = new THREE.Group();
  neck.position.y = 0.305;
  chest.add(neck);
  addOutlined(neck, new THREE.CylinderGeometry(0.035, 0.043, 0.095, 16), skinMat, 1.025);

  const choker = addOutlined(neck, new THREE.CylinderGeometry(0.044, 0.047, 0.052, 20), blackMat, 1.025);
  choker.position.y = -0.005;
  const chokerGoldTop = new THREE.Mesh(new THREE.TorusGeometry(0.045, 0.0045, 8, 24), goldMat);
  chokerGoldTop.rotation.x = Math.PI / 2;
  chokerGoldTop.position.y = 0.022;
  neck.add(chokerGoldTop);
  const chokerRing = new THREE.Mesh(new THREE.TorusGeometry(0.013, 0.004, 8, 16), goldMat);
  chokerRing.position.set(0, -0.026, 0.052);
  neck.add(chokerRing);

  for (const s of [-1, 1]) {
    const strap = new THREE.Mesh(
      new THREE.TubeGeometry(
        new THREE.CatmullRomCurve3([
          new THREE.Vector3(0, 0.275, 0.052),
          new THREE.Vector3(s * 0.05, 0.252, 0.072),
          new THREE.Vector3(s * 0.068, 0.205, 0.092),
        ]),
        8,
        0.005,
        6,
        false
      ),
      blackMat
    );
    chest.add(strap);
  }

  // Refined Anime Proportions Head (0.146 radius)
  const head = new THREE.Group();
  head.position.y = 0.165;
  neck.add(head);

  addOutlined(head, makeAnimeHeadGeometry(0.146, 36, 28), skinMat, 1.018);
  const faceGeo = makeAnimeHeadGeometry(0.149, 32, 26, -Math.PI * 0.33, Math.PI * 0.66, Math.PI * 0.20, Math.PI * 0.62, Math.PI / 2);
  const faceMesh = new THREE.Mesh(faceGeo, faceMat);
  head.add(faceMesh);

  for (const s of [-1, 1]) {
    const ear = addOutlined(head, new THREE.SphereGeometry(0.021, 10, 10), skinMat, 1.025);
    ear.scale.set(0.42, 1.18, 0.65);
    ear.position.set(s * 0.141, -0.02, 0.004);
    ear.rotation.z = s * -0.18;
  }

  const hairCap = addOutlined(
    head,
    new THREE.SphereGeometry(0.155, 28, 22, 0, Math.PI * 2, 0, Math.PI * 0.58),
    hairMat,
    1.018
  );
  hairCap.position.set(0, 0.012, -0.01);
  hairCap.rotation.x = -0.22;

  // Soft wispy feathered bangs (no dark vertical per-strand borders)
  const bangSpecs = [
    [-0.092, 0.002, 0.132],
    [-0.06, 0.014, 0.152],
    [-0.028, 0.022, 0.162],
    [0.002, 0.008, 0.166],
    [0.032, 0.022, 0.162],
    [0.062, 0.014, 0.152],
    [0.092, 0.002, 0.132],
  ];
  for (const [bx, tipY, bz] of bangSpecs) {
    const strand = makeTaperedStrand(
      [
        new THREE.Vector3(bx * 0.65, 0.138, 0.068),
        new THREE.Vector3(bx * 0.92, 0.09, bz),
        new THREE.Vector3(bx + (bx > 0 ? 0.006 : -0.006), tipY, bz - 0.004),
      ],
      0.024,
      0.002,
      0.42
    );
    head.add(new THREE.Mesh(strand, hairMat));
  }

  // Long cheek-framing strands draping past collarbones
  for (const s of [-1, 1]) {
    const cheekLock = makeTaperedStrand(
      [
        new THREE.Vector3(s * 0.125, 0.075, 0.048),
        new THREE.Vector3(s * 0.135, -0.045, 0.084),
        new THREE.Vector3(s * 0.088, -0.20, 0.102),
        new THREE.Vector3(s * 0.065, -0.31, 0.085),
      ],
      0.019,
      0.002,
      0.48
    );
    addOutlined(head, cheekLock, hairMat, 1.015);
  }

  // Twin Swirled Odango Hair Buns + Scalloped Black Ties + Flowing Ribbons + Long Hair Tails
  const hairTails = [];
  for (const s of [-1, 1]) {
    const bunGroup = new THREE.Group();
    bunGroup.position.set(s * 0.158, 0.145, -0.03);
    head.add(bunGroup);

    const bunMesh = addOutlined(bunGroup, new THREE.SphereGeometry(0.082, 22, 18), bunMat, 1.018);
    bunMesh.scale.set(1.04, 0.96, 0.95);

    for (let p = 0; p < 10; p++) {
      const ang = (p / 10) * Math.PI * 2;
      const bead = new THREE.Mesh(new THREE.SphereGeometry(0.015, 8, 8), blackMat);
      bead.position.set(
        -s * 0.038 + Math.cos(ang) * 0.024,
        -0.038 + Math.sin(ang) * 0.036,
        Math.sin(ang) * 0.034
      );
      bunGroup.add(bead);
    }

    const tailPivot = new THREE.Group();
    tailPivot.position.set(-s * 0.018, -0.048, -0.022);
    bunGroup.add(tailPivot);

    const longHair = makeTaperedStrand(
      [
        new THREE.Vector3(0, 0, 0),
        new THREE.Vector3(s * 0.048, -0.24, -0.05),
        new THREE.Vector3(s * 0.03, -0.54, -0.07),
        new THREE.Vector3(-s * 0.02, -0.78, -0.032),
      ],
      0.031,
      0.002,
      0.52
    );
    addOutlined(tailPivot, longHair, hairBackMat, 1.016);

    for (const rOffset of [-0.016, 0.016]) {
      const ribGeo = makeTaperedStrand(
        [
          new THREE.Vector3(0, 0, 0.022),
          new THREE.Vector3(s * 0.024 + rOffset, -0.13, 0.016),
          new THREE.Vector3(s * 0.038 + rOffset * 1.5, -0.26, -0.004),
        ],
        0.012,
        0.0025,
        0.22
      );
      tailPivot.add(new THREE.Mesh(ribGeo, ribbonMat));
    }
    hairTails.push(tailPivot);
  }

  // Slender Sculpted Arms (rounded shoulders + tapered skin upper arm + gold zig-zag cuff + chain + white opera glove)
  const makeArm = (side) => {
    const shoulder = new THREE.Group();
    shoulder.position.set(side * 0.125, 0.275, -0.006);
    chest.add(shoulder);

    const upper = new THREE.Group();
    shoulder.add(upper);

    addOutlined(upper, new THREE.SphereGeometry(0.033, 12, 12), skinMat, 1.022);
    addOutlined(upper, makeTaperedLimb(0.031, 0.024, 0.22), skinMat, 1.022);

    const armCuff = addOutlined(upper, makeZigzagBand(0.026, 0.032, 10, 0.0035), goldMat, 1.015);
    armCuff.position.y = -0.175;

    const chain = new THREE.Mesh(
      new THREE.TubeGeometry(
        new THREE.CatmullRomCurve3([
          new THREE.Vector3(0, -0.185, 0.025),
          new THREE.Vector3(side * 0.02, -0.225, 0.0),
          new THREE.Vector3(0, -0.19, -0.025),
        ]),
        10,
        0.003,
        6,
        false
      ),
      goldMat
    );
    upper.add(chain);

    const lower = new THREE.Group();
    lower.position.y = -0.22;
    upper.add(lower);

    addOutlined(lower, new THREE.SphereGeometry(0.025, 10, 10), whiteGloveMat, 1.02);
    addOutlined(lower, makeTaperedLimb(0.026, 0.019, 0.22), whiteGloveMat, 1.022);

    const hand = new THREE.Group();
    hand.position.y = -0.222;
    lower.add(hand);
    const palm = addOutlined(hand, new THREE.BoxGeometry(0.03, 0.042, 0.016), whiteGloveMat, 1.03);
    palm.position.y = -0.018;
    for (let f = -1; f <= 1; f++) {
      const finger = new THREE.Mesh(new THREE.CylinderGeometry(0.0042, 0.0028, 0.036, 6), whiteGloveMat);
      finger.position.set(f * 0.0085, -0.05, 0.002);
      hand.add(finger);
    }

    return { shoulder: upper, elbow: lower, hand };
  };

  // Sculpted Legs + Gold Zig-Zag Thigh Garter + Black Stockings + Gold-Trimmed Heels
  const makeLeg = (side) => {
    const hip = new THREE.Group();
    hip.position.set(side * 0.065, -0.04, 0);
    hips.add(hip);

    addOutlined(hip, makeTaperedLimb(0.058, 0.038, 0.39), skinMat, 1.018);

    const thighGarter = addOutlined(hip, makeZigzagBand(0.042, 0.034, 12, 0.004), goldMat, 1.015);
    thighGarter.position.y = -0.28;

    const blackGarterBand = new THREE.Mesh(new THREE.CylinderGeometry(0.041, 0.039, 0.055, 16), blackMat);
    blackGarterBand.position.y = -0.32;
    hip.add(blackGarterBand);

    const knee = new THREE.Group();
    knee.position.y = -0.39;
    hip.add(knee);

    addOutlined(knee, new THREE.SphereGeometry(0.037, 10, 10), blackMat, 1.02);
    addOutlined(knee, makeTaperedLimb(0.038, 0.024, 0.38), blackMat, 1.02);

    const foot = new THREE.Group();
    foot.position.y = -0.382;
    knee.add(foot);
    const heel = addOutlined(foot, new THREE.BoxGeometry(0.054, 0.042, 0.126), blackMat, 1.025);
    heel.position.set(0, -0.02, 0.032);
    const goldSole = new THREE.Mesh(new THREE.BoxGeometry(0.056, 0.011, 0.128), goldMat);
    goldSole.position.set(0, -0.04, 0.032);
    foot.add(goldSole);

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

  // 1. Sleek Holo-Laptop / Terminal positioned below chin cleanly
  const laptop = new THREE.Group();
  const kbBase = new THREE.Mesh(
    new THREE.BoxGeometry(0.44, 0.018, 0.24),
    new THREE.MeshBasicMaterial({ color: 0x141422, transparent: true, opacity: 0.94 })
  );
  const kbGlow = new THREE.Mesh(
    new THREE.PlaneGeometry(0.38, 0.18),
    new THREE.MeshBasicMaterial({ color: 0xfacc15, wireframe: true, transparent: true, opacity: 0.55 })
  );
  kbGlow.rotation.x = -Math.PI / 2;
  kbGlow.position.y = 0.011;
  kbBase.add(kbGlow);
  laptop.add(kbBase);

  const screen = new THREE.Mesh(
    new THREE.PlaneGeometry(0.42, 0.22),
    new THREE.MeshBasicMaterial({ color: 0x8ea8ea, transparent: true, opacity: 0.28, side: THREE.DoubleSide })
  );
  screen.position.set(0, 0.14, -0.12);
  screen.rotation.x = -0.22;
  const screenBorder = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.PlaneGeometry(0.42, 0.22)),
    new THREE.LineBasicMaterial({ color: 0xfacc15 })
  );
  screen.add(screenBorder);
  laptop.add(screen);
  laptop.visible = false;
  group.add(laptop);

  // 2. AR Scanner Reticle
  const scanner = new THREE.Group();
  const scanRing1 = new THREE.Mesh(
    new THREE.TorusGeometry(0.24, 0.008, 8, 36),
    new THREE.MeshBasicMaterial({ color: 0xfacc15, transparent: true, opacity: 0.85 })
  );
  const scanRing2 = new THREE.Mesh(
    new THREE.TorusGeometry(0.16, 0.007, 8, 6),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.82 })
  );
  scanner.add(scanRing1, scanRing2);
  scanner.visible = false;
  group.add(scanner);

  // 3. Holo-Phone (ADB)
  const phone = new THREE.Mesh(
    new THREE.BoxGeometry(0.105, 0.20, 0.014),
    new THREE.MeshBasicMaterial({ color: 0x22c55e, transparent: true, opacity: 0.78 })
  );
  phone.add(
    new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(0.107, 0.202, 0.016)),
      new THREE.LineBasicMaterial({ color: 0xfef08a })
    )
  );
  phone.visible = false;
  group.add(phone);

  // 4. Thinking Data Cubes
  const cubes = new THREE.Group();
  for (let i = 0; i < 3; i++) {
    const c = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.048, 0),
      new THREE.MeshBasicMaterial({ color: i === 1 ? 0xfacc15 : 0x8ea8ea, wireframe: true })
    );
    cubes.add(c);
  }
  cubes.visible = false;
  group.add(cubes);

  // 5. Celebration Sparkles
  const sparkles = new THREE.Group();
  for (let i = 0; i < 8; i++) {
    const sp = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.032, 0),
      new THREE.MeshBasicMaterial({ color: i % 2 === 0 ? 0xfacc15 : 0xf472b6 })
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
    this.camera = new THREE.PerspectiveCamera(33, 1, 0.1, 40);
    this.renderer = new THREE.WebGLRenderer({
      canvas,
      alpha: true,
      antialias: true,
      preserveDrawingBuffer: true,
      powerPreference: "high-performance",
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setClearColor(0x000000, 0);

    this.scene.add(new THREE.AmbientLight(0xffffff, 1.45));
    const key = new THREE.DirectionalLight(0xfffaf4, 1.35);
    key.position.set(2.2, 4.2, 4.2);
    this.scene.add(key);
    const rim = new THREE.DirectionalLight(0x9cb4ff, 0.9);
    rim.position.set(-3.2, 2.5, -2.5);
    this.scene.add(rim);

    this.gradMap = makeToonGradient();
    this.avatarGroup = new THREE.Group();
    this.scene.add(this.avatarGroup);
    this.props = buildWorkProps();
    this.scene.add(this.props.group);

    this.builtin = buildStylizedAnimeHina(this.gradMap);
    this.avatarGroup.add(this.builtin.root);
    this.vrm = null;
    this.customModel = null;
    this.mixer = null;
    this.vrmVersion = -1;

    this.worldSpanX = mode === "pet" ? 0.45 : 2.35;
    this.posX = mode === "pet" ? 0 : 1.75;
    this.posY = 0;
    this.targetX = this.posX;
    this.facing = -0.35;
    this.idleBehavior = "relax";
    this.behaviorUntil = 4.5;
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
        this.posY = 0.26;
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
      this.camera.position.set(0, 0.90, 3.65);
      this.camera.lookAt(0, 0.84, 0);
      this.worldSpanX = 0.45;
    } else {
      const compact = w < 520;
      const dist = compact ? 3.65 : 3.45;
      this.camera.position.set(0, 0.88, dist);
      this.camera.lookAt(0, 0.85, 0);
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
        this.loadAvatar(`${avatarUrl}?v=${avatarVersion}`);
      } else {
        this.unloadAvatar();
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
    this.unloadAvatar();
  }

  unloadAvatar() {
    if (this.mixer) {
      this.mixer.stopAllAction();
      this.mixer = null;
    }
    if (this.vrm) {
      this.avatarGroup.remove(this.vrm.scene);
      this.vrm = null;
    }
    if (this.customModel) {
      this.avatarGroup.remove(this.customModel);
      this.customModel = null;
    }
    this.builtin.root.visible = true;
  }

  async loadVRM(url) {
    return this.loadAvatar(url);
  }

  async loadAvatar(url) {
    try {
      const loader = new GLTFLoader();
      loader.register((parser) => new VRMLoaderPlugin(parser));
      const gltf = await loader.loadAsync(url);
      const vrm = gltf.userData && gltf.userData.vrm ? gltf.userData.vrm : null;
      const rootScene = vrm ? vrm.scene : gltf.scene;
      if (!rootScene) return;

      if (vrm) {
        VRMUtils.removeUnnecessaryVertices(gltf.scene);
        VRMUtils.rotateVRM0(vrm);
      }

      // Normalize any uploaded .vrm / .glb / .gltf scale cleanly while keeping meshes & materials as-is
      const box = new THREE.Box3().setFromObject(rootScene);
      const size = new THREE.Vector3();
      const center = new THREE.Vector3();
      box.getSize(size);
      box.getCenter(center);
      const maxDim = Math.max(size.y, size.x * 0.7, size.z * 0.7, 0.01);
      const targetH = size.y > 0.05 ? 1.64 / size.y : 1.5 / maxDim;
      rootScene.scale.multiplyScalar(targetH);
      rootScene.updateMatrixWorld(true);
      box.setFromObject(rootScene);
      box.getCenter(center);
      rootScene.position.x -= center.x;
      rootScene.position.z -= center.z;
      rootScene.position.y -= box.min.y;

      this.unloadAvatar();
      this.builtin.root.visible = false;
      this.avatarGroup.add(rootScene);

      if (vrm) {
        this.vrm = vrm;
      } else {
        this.customModel = rootScene;
        if (gltf.animations && gltf.animations.length > 0) {
          this.mixer = new THREE.AnimationMixer(rootScene);
          const idleClip =
            gltf.animations.find((c) => /idle|stand|breathe/i.test(c.name || "")) || gltf.animations[0];
          this.mixer.clipAction(idleClip).play();
        }
      }
    } catch (err) {
      console.warn("[HINA 3D] Failed to load 3D character (.vrm/.glb/.gltf), falling back to built-in Hina:", err);
      this.unloadAvatar();
    }
  }

  _updateBehavior(dt) {
    this.elapsed += dt;
    this.blinkTimer -= dt;
    if (this.blinkTimer <= 0) {
      this.blinkTimer = 2.8 + Math.random() * 2.5;
    }
    this.blinkAmt = this.blinkTimer < 0.14 ? Math.sin((this.blinkTimer / 0.14) * Math.PI) : 0;

    if (this.dragging) return;

    const act = this.activity;
    if (act !== "idle") {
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
        this.facing = THREE.MathUtils.lerp(this.facing, this.mouseNorm.x * 0.35 - 0.18, 0.08);
      }
      return;
    }

    if (this.elapsed > this.behaviorUntil) {
      const choices = ["walk", "sit", "relax", "vibe", "curious", "sleepy"];
      const next = choices[Math.floor(Math.random() * choices.length)];
      this.idleBehavior = next;
      if (next === "walk") {
        this.targetX = (Math.random() * 2 - 1) * this.worldSpanX * 0.85;
        this.behaviorUntil = this.elapsed + 4.5;
      } else {
        this.targetX = this.posX;
        this.behaviorUntil = this.elapsed + (4.5 + Math.random() * 4.5);
      }
    }

    if (this.idleBehavior === "walk") {
      const dx = this.targetX - this.posX;
      if (Math.abs(dx) > 0.05) {
        this.posX += Math.sign(dx) * Math.min(Math.abs(dx), dt * 0.68);
        this.facing = THREE.MathUtils.lerp(this.facing, Math.sign(dx) * 0.85, 0.14);
      } else {
        this.idleBehavior = Math.random() > 0.45 ? "sit" : "relax";
        this.behaviorUntil = this.elapsed + 5.0;
      }
    } else {
      const lookBias = this.idleBehavior === "relax" ? -0.35 : 0;
      this.facing = THREE.MathUtils.lerp(this.facing, lookBias + this.mouseNorm.x * 0.32, 0.07);
    }
  }

  _computePose() {
    const t = this.elapsed;
    const act = this.dragging ? "dangle" : (this.activity !== "idle" ? this.activity : this.idleBehavior);
    const p = {
      hipsY: 0.94,
      hipsRotY: 0,
      spineX: 0,
      chestY: 0,
      headX: -this.mouseNorm.y * 0.12,
      headY: this.mouseNorm.x * 0.25,
      headZ: 0,
      lShoulderX: 0.06, lShoulderZ: 0.11, lElbowX: -0.25,
      rShoulderX: 0.06, rShoulderZ: -0.11, rElbowX: -0.25,
      lHipX: 0, lHipZ: 0.03, lKneeX: 0.04,
      rHipX: 0, rHipZ: -0.03, rKneeX: 0.04,
      expr: "idle",
      prop: "none",
    };

    if (act === "dangle") {
      p.hipsY = 0.9;
      p.headZ = Math.sin(t * 7) * 0.15;
      p.lHipX = 0.25 + Math.sin(t * 11) * 0.34;
      p.rHipX = 0.25 - Math.sin(t * 11) * 0.34;
      p.lKneeX = 0.6;
      p.rKneeX = 0.6;
      p.lShoulderZ = 0.88 + Math.sin(t * 9) * 0.18;
      p.rShoulderZ = -0.88 - Math.sin(t * 9) * 0.18;
      p.expr = "clumsy";
    } else if (act === "walk") {
      const s = Math.sin(t * 6.5);
      p.hipsY = 0.94 + Math.abs(s) * 0.04;
      p.spineX = 0.06;
      p.lHipX = s * 0.52;
      p.rHipX = -s * 0.52;
      p.lKneeX = Math.max(0, -s * 0.55) + 0.06;
      p.rKneeX = Math.max(0, s * 0.55) + 0.06;
      p.lShoulderX = -s * 0.42;
      p.rShoulderX = s * 0.42;
      p.lElbowX = -0.3;
      p.rElbowX = -0.3;
    } else if (act === "sit") {
      p.hipsY = 0.47;
      p.spineX = -0.04 + Math.sin(t * 1.8) * 0.03;
      p.headZ = Math.sin(t * 1.4) * 0.06;
      p.lHipX = -1.36;
      p.rHipX = -1.36;
      p.lKneeX = 1.24 + Math.sin(t * 3.1) * 0.26;
      p.rKneeX = 1.24 - Math.sin(t * 3.1) * 0.26;
      p.lShoulderX = 0.12;
      p.lShoulderZ = 0.18;
      p.lElbowX = -0.45;
      p.rShoulderX = 0.12;
      p.rShoulderZ = -0.18;
      p.rElbowX = -0.45;
    } else if (act === "vibe") {
      const b = Math.sin(t * 5.0);
      p.hipsY = 0.92 + Math.abs(b) * 0.035;
      p.headZ = b * 0.11;
      p.chestY = b * 0.09;
      p.lShoulderX = -0.25;
      p.lShoulderZ = 0.35;
      p.lElbowX = -1.25;
      p.rShoulderZ = -0.22;
      p.rElbowX = -0.38 + b * 0.22;
      p.expr = "happy";
    } else if (act === "coding" || act === "working") {
      p.hipsY = 0.49;
      p.spineX = 0.16;
      p.headX = 0.18;
      p.lHipX = -1.36;
      p.rHipX = -1.36;
      p.lKneeX = 1.32;
      p.rKneeX = 1.32;
      const typeL = Math.sin(t * 18) * 0.12;
      const typeR = Math.cos(t * 19) * 0.12;
      p.lShoulderX = -0.78 + typeL;
      p.lShoulderZ = 0.04;
      p.lElbowX = -0.72 - typeL;
      p.rShoulderX = -0.78 + typeR;
      p.rShoulderZ = -0.04;
      p.rElbowX = -0.72 - typeR;
      p.expr = "coding";
      p.prop = "laptop";
    } else if (act === "scanning") {
      p.hipsY = 0.93 + Math.sin(t * 2.5) * 0.02;
      p.spineX = 0.13;
      p.headX = 0.08;
      p.headY = Math.sin(t * 1.9) * 0.34;
      p.rShoulderX = -1.05;
      p.rShoulderZ = -0.14;
      p.rElbowX = -1.2;
      p.lShoulderX = 0.15;
      p.lShoulderZ = 0.18;
      p.expr = "scanning";
      p.prop = "scanner";
    } else if (act === "mobile") {
      p.hipsY = 0.93;
      p.headX = 0.2;
      p.rShoulderX = -0.88;
      p.rElbowX = -0.92;
      p.lShoulderX = -0.65;
      p.lElbowX = -0.88 + Math.sin(t * 10) * 0.14;
      p.expr = "coding";
      p.prop = "phone";
    } else if (act === "thinking" || act === "browser" || act === "system") {
      p.hipsY = 0.94 + Math.sin(t * 2.2) * 0.015;
      p.headZ = 0.12 + Math.sin(t * 1.5) * 0.05;
      p.rShoulderX = -0.92;
      p.rElbowX = -1.32;
      p.lShoulderZ = 0.18;
      p.lElbowX = -0.58;
      p.expr = "coding";
      p.prop = "cubes";
    } else if (act === "happy") {
      const jump = Math.abs(Math.sin(t * 6.5)) * 0.16;
      p.hipsY = 0.94 + jump;
      p.lShoulderX = -2.42 + Math.sin(t * 8) * 0.15;
      p.lShoulderZ = 0.32;
      p.rShoulderX = -2.42 - Math.sin(t * 8) * 0.15;
      p.rShoulderZ = -0.32;
      p.lKneeX = jump * 1.1;
      p.rKneeX = jump * 1.1;
      p.expr = "happy";
      p.prop = "sparkles";
    } else if (act === "smug") {
      p.hipsY = 0.94;
      p.hipsRotY = 0.22;
      p.headY = -0.14 + this.mouseNorm.x * 0.22;
      p.headZ = -0.1 + Math.sin(t * 1.6) * 0.04;
      p.lShoulderZ = 0.52;
      p.lElbowX = -1.35;
      p.rShoulderX = -0.45;
      p.rShoulderZ = -0.25;
      p.rElbowX = -1.05 + Math.sin(t * 2.5) * 0.12;
      p.lHipZ = 0.06;
      p.rHipZ = -0.02;
      p.expr = "smug";
    } else if (act === "excited") {
      const jump = Math.abs(Math.sin(t * 9.0)) * 0.18;
      p.hipsY = 0.94 + jump;
      p.lShoulderX = -2.25 + Math.sin(t * 11) * 0.25;
      p.lShoulderZ = 0.36;
      p.rShoulderX = -2.25 - Math.sin(t * 11) * 0.25;
      p.rShoulderZ = -0.36;
      p.lKneeX = jump * 1.15;
      p.rKneeX = jump * 1.15;
      p.expr = "excited";
      p.prop = "sparkles";
    } else if (act === "curious") {
      p.hipsY = 0.94 + Math.sin(t * 1.8) * 0.015;
      p.headZ = 0.24 + Math.sin(t * 1.5) * 0.04;
      p.headY = Math.sin(t * 1.4) * 0.2 + this.mouseNorm.x * 0.18;
      p.rShoulderX = -0.85;
      p.rShoulderZ = -0.14;
      p.rElbowX = -1.38;
      p.lShoulderZ = 0.22;
      p.lElbowX = -0.4;
      p.expr = "curious";
      p.prop = "cubes";
    } else if (act === "shy") {
      p.hipsY = 0.92 + Math.sin(t * 2.2) * 0.01;
      p.spineX = 0.05;
      p.headX = 0.14;
      p.headZ = 0.16 + Math.sin(t * 2.4) * 0.05;
      p.lHipZ = -0.06;
      p.rHipZ = 0.06;
      p.lShoulderX = -0.48;
      p.lShoulderZ = -0.18;
      p.lElbowX = -0.95;
      p.rShoulderX = -0.48;
      p.rShoulderZ = 0.18;
      p.rElbowX = -0.95;
      p.expr = "shy";
    } else if (act === "proud") {
      p.hipsY = 0.96 + Math.sin(t * 2.6) * 0.02;
      p.spineX = -0.09;
      p.headX = -0.08;
      p.lShoulderZ = 0.56;
      p.lElbowX = -1.36;
      p.rShoulderZ = -0.56;
      p.rElbowX = -1.36;
      p.expr = "proud";
      p.prop = "sparkles";
    } else if (act === "sleepy") {
      const sway = Math.sin(t * 1.1);
      p.hipsY = 0.91 + sway * 0.012;
      p.spineX = 0.08;
      p.headX = 0.22 + Math.max(0, sway) * 0.12;
      p.headZ = Math.cos(t * 0.85) * 0.1;
      p.lShoulderX = 0.12;
      p.lShoulderZ = 0.08;
      p.lElbowX = -0.15;
      p.rShoulderX = 0.12;
      p.rShoulderZ = -0.08;
      p.rElbowX = -0.15;
      p.expr = "sleepy";
    } else if (act === "chat") {
      const talk = Math.sin(t * 3.8);
      p.hipsY = 0.94 + Math.sin(t * 2.2) * 0.014;
      p.headZ = talk * 0.06;
      p.rShoulderX = -0.58 + talk * 0.12;
      p.rShoulderZ = -0.22;
      p.rElbowX = -0.92 + talk * 0.18;
      p.lShoulderX = -0.24;
      p.lShoulderZ = 0.2;
      p.lElbowX = -0.55;
      p.expr = (this.mood && this.mood !== "idle") ? this.mood : "happy";
      if (p.expr === "happy" || p.expr === "excited" || p.expr === "proud") p.prop = "sparkles";
    } else if (act === "clumsy") {
      p.hipsY = 0.89;
      p.spineX = -0.08;
      p.headZ = Math.sin(t * 12) * 0.18;
      p.lShoulderX = -0.88 + Math.sin(t * 14) * 0.32;
      p.lShoulderZ = 0.55;
      p.rShoulderX = -0.88 - Math.sin(t * 14) * 0.32;
      p.rShoulderZ = -0.55;
      p.expr = "clumsy";
    } else {
      const breath = Math.sin(t * 2.0);
      p.hipsY = 0.94 + breath * 0.012;
      p.hipsRotY = -0.22;
      p.chestY = 0.18;
      p.headY = 0.24 + this.mouseNorm.x * 0.18;
      p.headZ = -0.06 + Math.sin(t * 1.1) * 0.035;
      p.lShoulderX = -0.18;
      p.lShoulderZ = -0.14;
      p.lElbowX = -0.55;
      p.rShoulderX = -0.22;
      p.rShoulderZ = 0.22;
      p.rElbowX = -0.42;
      p.lHipZ = 0.02;
      p.rHipZ = -0.06;
      p.rKneeX = 0.08;
      if (["happy", "smug", "excited", "curious", "shy", "proud", "sleepy"].includes(this.mood)) {
        p.expr = this.mood;
      }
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

    for (let i = 0; i < this.builtin.hairTails.length; i++) {
      const s = i === 0 ? -1 : 1;
      const tail = this.builtin.hairTails[i];
      tail.rotation.z = s * (0.06 + Math.sin(t * 3.1 + i) * 0.045);
      tail.rotation.x = Math.max(0.04, p.spineX + Math.abs(this.targetX - this.posX) * 0.22);
    }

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
    if (hipsNode) hipsNode.position.y = p.hipsY - 0.94;
    setBone("spine", -p.spineX, 0, 0);
    setBone("chest", 0, p.chestY, 0);
    setBone("head", -p.headX, p.headY, p.headZ);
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
      em.setValue("happy", ["happy", "excited", "proud", "smug"].includes(p.expr) ? 1 : 0);
      em.setValue("relaxed", ["sleepy", "smug"].includes(p.expr) ? 0.65 : 0);
      em.setValue("surprised", ["clumsy", "curious"].includes(p.expr) ? 0.8 : 0);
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
      pr.laptop.position.set(0, 0.50, 0.40);
      pr.screen.material.opacity = 0.25 + 0.12 * Math.sin(t * 7);
    }

    pr.scanner.visible = p.prop === "scanner";
    if (pr.scanner.visible) {
      pr.scanner.position.set(0, 1.25, 0.46);
      pr.scanRing1.rotation.z = t * 2.5;
      pr.scanRing2.rotation.z = -t * 3.8;
    }

    pr.phone.visible = p.prop === "phone";
    if (pr.phone.visible) {
      pr.phone.position.set(0.14, 1.06, 0.35);
      pr.phone.rotation.set(-0.35, -0.3, 0);
    }

    pr.cubes.visible = p.prop === "cubes";
    if (pr.cubes.visible) {
      pr.cubes.children.forEach((c, i) => {
        const ang = t * 1.8 + i * 2.1;
        c.position.set(Math.cos(ang) * 0.42, 1.24 + Math.sin(t * 3 + i) * 0.08, Math.sin(ang) * 0.25);
        c.rotation.set(t + i, t * 1.3, 0);
      });
    }

    pr.sparkles.visible = p.prop === "sparkles";
    if (pr.sparkles.visible) {
      pr.sparkles.children.forEach((sp, i) => {
        const ang = t * 2.6 + (i / 8) * Math.PI * 2;
        const rad = 0.42 + Math.sin(t * 4 + i) * 0.12;
        sp.position.set(Math.cos(ang) * rad, 1.12 + ((t * 0.6 + i * 0.15) % 0.7), Math.sin(ang) * 0.25);
        sp.rotation.y = t * 4;
      });
    }
  }

  _updateHitBoxOverlay() {
    if (!this.hitBoxEl) return;
    const worldCenter = new THREE.Vector3(this.posX, this.posY + (this.idleBehavior === "sit" || this.activity === "coding" ? 0.56 : 0.8), 0);
    worldCenter.project(this.camera);
    const cw = this.canvas.clientWidth || 1;
    const ch = this.canvas.clientHeight || 1;
    const sx = (worldCenter.x * 0.5 + 0.5) * cw;
    const sy = (-worldCenter.y * 0.5 + 0.5) * ch;
    const bw = this.mode === "pet" ? 170 : 124;
    const bh = this.mode === "pet" ? 215 : 185;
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
    } else if (this.customModel) {
      if (this.mixer) {
        this.mixer.update(dt);
      } else {
        this.avatarGroup.position.y = this.posY + Math.sin(this.elapsed * 2.1) * 0.012;
      }
    } else {
      this._applyBuiltinPose(pose);
    }

    this._updateProps(pose);
    this._updateHitBoxOverlay();
    this.renderer.render(this.scene, this.camera);
  }
}

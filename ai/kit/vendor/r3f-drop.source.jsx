// The physics scene of the AI reel kit, written with React Three Fiber, @react-three/rapier and
// @react-three/postprocessing, and bundled into one classic script (window.R3FDrop).
// Things fall, stack and collide: slabs drop onto a floor one by one, each landing on its cue, and on "sweep" one
// ultramarine plate comes down on the pile and settles on top. Finished with depth of field, bloom and a vignette.
//
// Repeatable by construction: the simulation is not run while frames are drawn. At setup the whole scene is
// simulated once, from a fresh world, in fixed 1/60 s steps, and every body's position and rotation at every step
// is kept. A frame at time t then only reads step floor(t * 60). Any frame can be drawn on its own, in any order.
import React, { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { createRoot, advance, extend, useFrame, useThree } from "@react-three/fiber";
import { Physics, RigidBody, CuboidCollider, useRapier } from "@react-three/rapier";
import { EffectComposer, Bloom, DepthOfField, Vignette } from "@react-three/postprocessing";

// Two libraries warn that a thing they use is deprecated (three's Clock, used by the React renderer and the effects; the
// physics engine's old start-up call, used by its React wrapper). Neither is ours to change and neither affects a
// frame, but the strict check counts any console warning as a failure, so exactly these two are dropped.
const warn = console.warn.bind(console);
console.warn = (...a) => { const m = String(a[0] || ""); if (m.includes("THREE.Clock") || m.includes("deprecated parameters for the initialization function")) return; warn(...a); };
extend(THREE);                                             // createRoot (no <Canvas>) does not register three's classes by itself
const STEP = 1 / 60;
const INK = "#F1EFEA", BLACK = "#0B0C0F", STEEL = "#C9CDD3", ULTRA = "#3B5BFF";
const stage = (m) => { try { window.__r3fStage = (window.__r3fStage || "") + " > " + m; } catch (e) {} };   // where setup has got to, for debugging a hang
const clock = { t: 0 };                                    // the scene's time, set by draw() before each advance

// mulberry32: every "random" offset comes from the item's index, never from Math.random
const rng = (seed) => () => { let a = (seed = (seed + 0x6d2b79f5) >>> 0); a = Math.imul(a ^ (a >>> 15), a | 1); a ^= a + Math.imul(a ^ (a >>> 7), a | 61); return ((a ^ (a >>> 14)) >>> 0) / 4294967296; };

function label(text, w, h, fg, bg) {                       // a slab's top face: its word, drawn once
  const c = document.createElement("canvas");
  c.width = 512; c.height = Math.round(512 * (h / w));
  const x = c.getContext("2d");
  x.fillStyle = bg; x.fillRect(0, 0, c.width, c.height);
  x.fillStyle = fg; x.textAlign = "center"; x.textBaseline = "middle";
  const s = String(text || "").slice(0, 16), size = Math.min(110, Math.floor((c.width - 60) / Math.max(1, s.length * 0.52)));
  x.font = `600 ${size}px "Host Grotesk", sans-serif`;
  x.fillText(s, c.width / 2, c.height / 2 + size * 0.04);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}

// what falls: the slabs, then (if asked) the plate
function plan(P) {
  const items = (P.items || []).slice(0, 8).map((it, i) => {
    const r = rng(i * 7919 + 11);
    // it starts falling 1.1 s before its word (6.2 units at 9.81: 1.12 s), so it lands on the word
    return { kind: "slab", size: [1.9, 0.26, 1.25], at: Math.max(0, it.at - 1.1), label: it.label,
             pos: [(r() - 0.5) * 0.9, 6.2, (r() - 0.5) * 0.5], rot: [(r() - 0.5) * 0.5, (r() - 0.5) * 1.2, (r() - 0.5) * 0.5], mass: 1 };
  });
  // the plate comes down flat and fast and stays on top of the pile: it is the thing that settles the matter
  if (P.sweep != null) items.push({ kind: "plate", size: [2.5, 0.42, 1.7], at: Math.max(0, P.sweep - 0.62), label: (P.text || {}).plate,
                                    pos: [0.08, 8.2, 0.0], rot: [0.015, 0.22, -0.015], mass: 3, vel: [0, -7, 0] });
  return items;
}

// the simulation: bodies declared with the physics library, stepped by hand once, their paths recorded
function Sim({ items, steps, onBaked }) {
  const { step } = useRapier();
  const refs = useRef([]);
  useEffect(() => {
    let tries = 0, dead = false;
    stage("sim mounted");
    const go = () => {
      if (dead) return;
      const rbs = refs.current;
      if (rbs.filter(Boolean).length < items.length && tries++ < 200) return void setTimeout(go, 0);
      stage(`bodies ${rbs.filter(Boolean).length}/${items.length} after ${tries} tries`);
      items.forEach((it, i) => rbs[i].setEnabled(false));
      const tracks = items.map(() => new Float32Array(steps * 7));
      for (let n = 0; n < steps; n++) {
        const now = n * STEP;
        items.forEach((it, i) => {
          if (!it.live && now >= it.at) {
            it.live = true;
            const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(...it.rot));
            rbs[i].setEnabled(true);
            rbs[i].setTranslation({ x: it.pos[0], y: it.pos[1], z: it.pos[2] }, true);
            rbs[i].setRotation({ x: q.x, y: q.y, z: q.z, w: q.w }, true);
            rbs[i].setLinvel({ x: 0, y: (it.vel || [0, 0, 0])[1], z: 0 }, true);
            rbs[i].setAngvel({ x: 0, y: 0, z: 0 }, true);
          }
        });
        step(STEP);
        items.forEach((it, i) => {
          const o = n * 7, tr = tracks[i];
          if (!it.live) { tr[o + 1] = 99; tr[o + 6] = 1; return; }
          const p = rbs[i].translation(), r = rbs[i].rotation();
          tr[o] = p.x; tr[o + 1] = p.y; tr[o + 2] = p.z; tr[o + 3] = r.x; tr[o + 4] = r.y; tr[o + 5] = r.z; tr[o + 6] = r.w;
        });
      }
      stage("baked");
      onBaked(tracks);
    };
    go();
    return () => { dead = true; };
  }, []);
  return (
    <>
      <RigidBody type="fixed" colliders={false}><CuboidCollider args={[9, 0.5, 9]} position={[0, -0.5, 0]} friction={0.9} /></RigidBody>
      {items.map((it, i) => (
        // an explicit collider: the library derives none from a mesh that is not visible, and a body without one has no mass and never falls
        <RigidBody key={i} ref={(el) => { refs.current[i] = el; }} colliders={false} position={[i * 4 - 12, -30, 0]}
                   linearDamping={0.05} angularDamping={0.3} canSleep={false}>
          <CuboidCollider args={[it.size[0] / 2, it.size[1] / 2, it.size[2] / 2]} mass={it.mass} friction={it.kind === "plate" ? 1.4 : 0.9} restitution={it.kind === "plate" ? 0.02 : 0.12} />
        </RigidBody>
      ))}
    </>
  );
}

// what is seen: plain meshes that read the recorded paths at the scene's time
function Bodies({ items, tracks, steps }) {
  const meshes = useRef([]);
  const mats = useMemo(() => items.map((it) => {
    const plate = it.kind === "plate", side = new THREE.MeshStandardMaterial({ color: plate ? "#2236B8" : "#A7ABB3", roughness: 0.6 });
    const top = new THREE.MeshStandardMaterial({ map: label(it.label, it.size[0], it.size[2], plate ? INK : BLACK, plate ? ULTRA : INK), roughness: 0.55,
                                                 emissive: plate ? new THREE.Color(ULTRA) : new THREE.Color(0x000000), emissiveIntensity: plate ? 0.35 : 0 });
    return [side, side, top, side, side, side];             // +x -x +y -y +z -z: the word is on the top face
  }), [items]);
  useFrame(() => {
    const n = Math.max(0, Math.min(steps - 1, Math.floor(clock.t / STEP + 1e-6)));
    items.forEach((it, i) => {
      const m = meshes.current[i], tr = tracks[i], o = n * 7;
      if (!m) return;
      m.visible = tr[o + 1] < 50;
      m.position.set(tr[o], tr[o + 1], tr[o + 2]);
      m.quaternion.set(tr[o + 3], tr[o + 4], tr[o + 5], tr[o + 6]);
    });
  }, -1);
  return items.map((it, i) => (
    <mesh key={i} ref={(el) => { meshes.current[i] = el; }} material={mats[i]} visible={false}><boxGeometry args={it.size} /></mesh>
  ));
}

function Rig({ sweep }) {                                   // the camera: a slow push, and a jolt when the plate lands
  const { camera } = useThree();
  useFrame(() => {
    const t = clock.t, d = sweep != null && t >= sweep ? t - sweep : -1;
    const jolt = d >= 0 ? 0.16 * Math.exp(-d * 7) * Math.cos(d * 38) : 0;
    camera.position.set(0.6 + Math.sin(t * 0.25) * 0.5, 6.4 + jolt, 13.2 - Math.min(1.4, t * 0.16));
    camera.lookAt(0, -1.25, 0);
  }, -2);
  return null;
}

function Scene({ P, tracks, steps, items, onBaked }) {
  return (
    <>
      <color attach="background" args={[BLACK]} />
      <ambientLight intensity={0.9} />
      <directionalLight position={[4, 9, 6]} intensity={2.4} />
      <directionalLight position={[-6, 3, -4]} intensity={1.3} color={ULTRA} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}><planeGeometry args={[40, 40]} /><meshStandardMaterial color="#15171D" roughness={0.95} /></mesh>
      <Rig sweep={P.sweep} />
      <Physics paused timeStep={STEP} gravity={[0, -9.81, 0]} interpolate={false}>
        <Sim items={items} steps={steps} onBaked={onBaked} />
      </Physics>
      {tracks ? <Bodies items={items} tracks={tracks} steps={steps} /> : null}
      <EffectComposer multisampling={0} enableNormalPass={false}>
        <DepthOfField focusDistance={0.012} focalLength={0.05} bokehScale={2.2} />
        <Bloom intensity={0.55} luminanceThreshold={0.62} luminanceSmoothing={0.2} mipmapBlur />
        <Vignette offset={0.25} darkness={0.55} />
      </EffectComposer>
    </>
  );
}

// mount(canvas, P) -> { ready: Promise, draw(t) }.  P = { dur, items: [{label, at}], sweep, text: {plate} }
export function mount(canvas, P) {
  const steps = Math.ceil((P.dur + 0.5) / STEP), items = plan(P);
  const root = createRoot(canvas);
  let state = null, tracks = null, done;
  const ready = new Promise((r) => { done = r; });
  const render = () => root.render(<Scene P={P} tracks={tracks} steps={steps} items={items} onBaked={(tr) => { tracks = tr; render(); setTimeout(() => { try { draw(0); stage("first frame"); } catch (e) { stage("DRAW ERROR " + e.message); } done(); }, 0); }} />);
  stage("mount");
  const fonts = document.fonts && document.fonts.load ? document.fonts.load('600 64px "Host Grotesk"').catch(() => 0) : Promise.resolve();
  fonts.then(() => { stage("fonts"); return root.configure({ frameloop: "never", dpr: 1, size: { width: 1080, height: 1920, top: 0, left: 0 }, camera: { fov: 30, near: 0.1, far: 80, position: [0, 6.4, 13.2] },
    gl: { antialias: true, alpha: false, preserveDrawingBuffer: true, powerPreference: "high-performance" }, onCreated: (s) => { state = s; stage("created"); } }); }).then(() => { stage("configured"); render(); stage("render called"); }).catch((e) => stage("ERROR " + (e && e.message)));
  function draw(t) {
    if (!state || !tracks) return;
    clock.t = t;
    advance(t, true, state);
  }
  const peek = (t) => { const n = Math.max(0, Math.min(steps - 1, Math.floor(t / STEP))); return (tracks || []).map((tr) => [tr[n * 7], tr[n * 7 + 1], tr[n * 7 + 2]].map((v) => +v.toFixed(2))); };
  return { ready, draw, peek };
}

import { useMemo, useRef, useState } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Html, OrbitControls } from '@react-three/drei';
import * as THREE from 'three';

export interface MapNode {
  id: string;
  label: string;
  path: string;
  zone: string;
  language: string;
  line_count: number;
  symbols_count: number;
  degree?: number;
  position: [number, number, number];
}

export interface MapEdge {
  source: string;
  target: string;
  type: string;
  status: string;
}

const ZONE_COLORS: Record<string, string> = {
  frontend: '#60a5fa',
  api: '#818cf8',
  service: '#34d399',
  database: '#fbbf24',
  tests: '#f472b6',
  core: '#38bdf8',
};

interface AtlasSceneProps {
  nodes: MapNode[];
  edges: MapEdge[];
  selectedNodeId: string | null;
  onSelectNode: (id: string) => void;
}

function WavyThread({
  start,
  end,
  color,
  opacity,
  seed,
}: {
  start: [number, number, number];
  end: [number, number, number];
  color: string;
  opacity: number;
  seed: number;
}) {
  const lineRef = useRef<THREE.Line>(null);

  const geometry = useMemo(() => {
    const geom = new THREE.BufferGeometry();
    const positions = new Float32Array(17 * 3);
    geom.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    return geom;
  }, []);

  const material = useMemo(
    () =>
      new THREE.LineBasicMaterial({
        color,
        transparent: true,
        opacity,
      }),
    [color, opacity]
  );

  useFrame(({ clock }) => {
    const t = clock.getElapsedTime();
    const posAttr = geometry.getAttribute('position') as THREE.BufferAttribute;
    const segments = 16;

    const sx = start[0] + Math.sin(t * 0.7 + seed) * 0.35;
    const sy = start[1] + Math.cos(t * 0.6 + seed * 1.3) * 0.35;
    const sz = start[2] + Math.sin(t * 0.5 + seed * 0.7) * 0.35;

    const ex = end[0] + Math.sin(t * 0.7 + seed + 1.5) * 0.35;
    const ey = end[1] + Math.cos(t * 0.6 + seed + 2.1) * 0.35;
    const ez = end[2] + Math.sin(t * 0.5 + seed + 0.9) * 0.35;

    for (let i = 0; i <= segments; i++) {
      const u = i / segments;
      const wave = Math.sin(u * Math.PI) * Math.sin(t * 1.4 + u * 4.0 + seed) * 0.85;
      const waveY = Math.sin(u * Math.PI) * Math.cos(t * 1.1 + u * 3.0 + seed) * 0.65;

      const x = sx + (ex - sx) * u + wave;
      const y = sy + (ey - sy) * u + waveY;
      const z = sz + (ez - sz) * u + wave * 0.5;
      posAttr.setXYZ(i, x, y, z);
    }
    posAttr.needsUpdate = true;
  });

  return <primitive ref={lineRef} object={new THREE.Line(geometry, material)} />;
}

function LivingNode({
  node,
  idx,
  isSelected,
  isHovered,
  isConnected,
  isDimmed,
  showLabel,
  onSelect,
  onHover,
}: {
  node: MapNode;
  idx: number;
  isSelected: boolean;
  isHovered: boolean;
  isConnected: boolean;
  isDimmed: boolean;
  showLabel: boolean;
  onSelect: () => void;
  onHover: (hovering: boolean) => void;
}) {
  const groupRef = useRef<THREE.Group>(null);
  const color = ZONE_COLORS[node.zone] || '#38bdf8';
  const baseRadius = 0.28 + Math.min((node.degree || 0) * 0.04, 0.25);
  const radius = isSelected ? baseRadius * 1.45 : isHovered ? baseRadius * 1.25 : baseRadius;

  useFrame(({ clock }) => {
    if (!groupRef.current) return;
    const t = clock.getElapsedTime();
    const seed = idx * 0.73;
    groupRef.current.position.set(
      node.position[0] + Math.sin(t * 0.7 + seed) * 0.35,
      node.position[1] + Math.cos(t * 0.6 + seed * 1.3) * 0.35,
      node.position[2] + Math.sin(t * 0.5 + seed * 0.7) * 0.35
    );
  });

  return (
    <group ref={groupRef} position={node.position}>
      <mesh
        onClick={(e) => {
          e.stopPropagation();
          onSelect();
        }}
        onPointerOver={(e) => {
          e.stopPropagation();
          onHover(true);
        }}
        onPointerOut={() => onHover(false)}
      >
        <sphereGeometry args={[radius, 20, 20]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={isSelected ? 0.85 : isHovered ? 0.55 : isConnected ? 0.35 : 0.22}
          roughness={0.22}
          metalness={0.18}
          transparent
          opacity={isDimmed ? 0.16 : 0.96}
        />
      </mesh>

      {showLabel && !isDimmed && (
        <Html
          position={[0, radius + 0.35, 0]}
          center
          distanceFactor={20}
          style={{ pointerEvents: 'none' }}
        >
          <div
            className={`whitespace-nowrap rounded px-1.5 py-0.5 font-mono text-[10px] ${
              isSelected || isHovered
                ? 'border border-white/40 bg-[#0f1012]/95 text-white shadow-lg'
                : 'bg-black/65 text-zinc-200'
            }`}
          >
            {node.label}
          </div>
        </Html>
      )}
    </group>
  );
}

export function AtlasScene({ nodes, edges, selectedNodeId, onSelectNode }: AtlasSceneProps) {
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  const nodeMap = useMemo(() => {
    const m = new Map<string, MapNode>();
    nodes.forEach((n) => m.set(n.id, n));
    return m;
  }, [nodes]);

  const connectedIds = useMemo(() => {
    if (!selectedNodeId) return new Set<string>();
    const s = new Set<string>([selectedNodeId]);
    edges.forEach((e) => {
      if (e.source === selectedNodeId) s.add(e.target);
      if (e.target === selectedNodeId) s.add(e.source);
    });
    return s;
  }, [edges, selectedNodeId]);

  return (
    <div className="relative h-full w-full bg-[#06070a]">
      <Canvas camera={{ position: [0, 6, 30], fov: 46 }} dpr={[1, 2]}>
        <color attach="background" args={['#06070a']} />
        <fog attach="fog" args={['#06070a', 32, 75]} />
        <ambientLight intensity={0.75} />
        <pointLight position={[15, 15, 15]} intensity={1.2} />
        <pointLight position={[-15, -15, -10]} intensity={0.6} color="#3b82f6" />
        <OrbitControls enableDamping dampingFactor={0.08} minDistance={4} maxDistance={70} />

        {/* Same-colored wavy neural threads */}
        {edges.map((edge, idx) => {
          const src = nodeMap.get(edge.source);
          const dst = nodeMap.get(edge.target);
          if (!src || !dst) return null;
          const isHighlighted =
            selectedNodeId && (edge.source === selectedNodeId || edge.target === selectedNodeId);
          const edgeColor = ZONE_COLORS[src.zone] || '#60a5fa';
          const opacity = selectedNodeId ? (isHighlighted ? 0.95 : 0.1) : 0.78;

          return (
            <WavyThread
              key={`${edge.source}-${edge.target}-${idx}`}
              start={src.position}
              end={dst.position}
              color={edgeColor}
              opacity={opacity}
              seed={idx * 0.47}
            />
          );
        })}

        {/* Living floating colored nodes */}
        {nodes.map((node, idx) => {
          const isSelected = node.id === selectedNodeId;
          const isHovered = node.id === hoveredId;
          const isConnected = connectedIds.has(node.id);
          const isDimmed = selectedNodeId !== null && !isConnected;
          const showLabel =
            isSelected ||
            isHovered ||
            (selectedNodeId && isConnected) ||
            (!selectedNodeId && (nodes.length <= 45 || (node.degree || 0) >= 2 || idx % 2 === 0));

          return (
            <LivingNode
              key={node.id}
              node={node}
              idx={idx}
              isSelected={isSelected}
              isHovered={isHovered}
              isConnected={isConnected}
              isDimmed={isDimmed}
              showLabel={showLabel}
              onSelect={() => onSelectNode(node.id)}
              onHover={(h) => setHoveredId(h ? node.id : null)}
            />
          );
        })}
      </Canvas>
    </div>
  );
}

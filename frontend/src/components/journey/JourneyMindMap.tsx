"use client";

import { NodeSummary, NodeState, NodeType } from "@/lib/api";

const STATE_CONFIG: Record<NodeState, {
  card: string;
  dot: string;
  badge: string;
  label: string;
}> = {
  passed:      { card: "bg-brand-green2 border-brand-green/30",      dot: "bg-brand-green",   badge: "pill bg-brand-green2 text-brand-green",   label: "Tamamlandı" },
  skipped:     { card: "bg-brand-green2 border-brand-green/20",      dot: "bg-brand-green/60",badge: "pill bg-brand-green2 text-brand-green/70", label: "Atlandı"    },
  available:   { card: "bg-white border-brand-primary/30 shadow-lift cursor-pointer hover:shadow-amber hover:-translate-y-0.5", dot: "bg-brand-primary animate-pulse-slow", badge: "pill bg-brand-light text-brand-primary", label: "Sıradaki"   },
  in_progress: { card: "bg-brand-amber2 border-brand-amber/40 cursor-pointer hover:-translate-y-0.5", dot: "bg-brand-amber", badge: "pill bg-brand-amber2 text-brand-amber", label: "Devam ediyor" },
  locked:      { card: "bg-gray-50 border-gray-100 cursor-not-allowed opacity-60",          dot: "bg-gray-300",      badge: "pill bg-gray-100 text-gray-400",          label: "Kilitli"    },
};

const TYPE_ICONS: Record<NodeType, string> = {
  diagnostic:   "🔍",
  video:        "🎥",
  stage:        "🏁",
  sales_module: "💼",
};

const STATE_ICONS: Record<NodeState, string> = {
  passed:      "✓",
  skipped:     "⏭",
  available:   "▶",
  in_progress: "…",
  locked:      "🔒",
};

interface Props {
  nodes: NodeSummary[];
  onNodeClick: (node: NodeSummary) => void;
}

export function JourneyMindMap({ nodes, onNodeClick }: Props) {
  const roots = nodes.filter((n) => n.parent_id === null);

  return (
    <div className="card p-4 sm:p-6 overflow-auto">
      <div className="flex flex-col gap-3">
        {roots.map((root) => (
          <TreeNode
            key={root.node_id}
            node={root}
            nodes={nodes}
            onNodeClick={onNodeClick}
            depth={0}
          />
        ))}
      </div>
    </div>
  );
}

function TreeNode({
  node,
  nodes,
  onNodeClick,
  depth,
}: {
  node: NodeSummary;
  nodes: NodeSummary[];
  onNodeClick: (n: NodeSummary) => void;
  depth: number;
}) {
  const children = nodes
    .filter((n) => n.parent_id === node.node_id)
    .sort((a, b) => a.position - b.position);

  const cfg       = STATE_CONFIG[node.state];
  const stateIcon = STATE_ICONS[node.state];
  const typeIcon  = TYPE_ICONS[node.type];

  return (
    <div className="flex flex-col gap-2" style={{ marginLeft: depth * 28 }}>
      {/* Node card */}
      <div
        className={`flex items-center gap-3 border-2 rounded-2xl px-4 py-3.5 transition-all duration-150 select-none ${cfg.card}`}
        onClick={() => onNodeClick(node)}
      >
        {/* Status dot */}
        <div className={`w-2.5 h-2.5 rounded-full flex-shrink-0 ${cfg.dot}`} />

        {/* Type icon */}
        <span className="text-xl flex-shrink-0">{typeIcon}</span>

        {/* Text */}
        <div className="flex-1 min-w-0">
          <div className="font-semibold text-sm text-gray-800 truncate">{node.title}</div>

          <div className="flex flex-wrap items-center gap-1.5 mt-1">
            <span className={`${cfg.badge} text-[10px]`}>{cfg.label}</span>

            {node.badge_reward && (
              <span className="pill bg-brand-amber2 text-brand-amber text-[10px]">
                🏅 {node.badge_reward}
              </span>
            )}
            {node.has_badge_to_unlock && (
              <span className="pill bg-brand-rose2 text-brand-rose text-[10px]">
                🔑 Rozet gerekli
              </span>
            )}
          </div>
        </div>

        {/* State icon */}
        <span
          className={`text-sm font-bold flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center ${
            node.state === "passed" || node.state === "skipped"
              ? "bg-brand-green text-white"
              : node.state === "available"
              ? "bg-brand-primary text-white"
              : node.state === "in_progress"
              ? "bg-brand-amber text-white"
              : "bg-gray-200 text-gray-400"
          }`}
        >
          {stateIcon}
        </span>
      </div>

      {/* Connector + children */}
      {children.length > 0 && (
        <div className="flex flex-col gap-2 ml-5 pl-4 border-l-2 border-dashed border-gray-200">
          {children.map((child) => (
            <TreeNode
              key={child.node_id}
              node={child}
              nodes={nodes}
              onNodeClick={onNodeClick}
              depth={0}
            />
          ))}
        </div>
      )}
    </div>
  );
}

"use client";

import { NodeSummary, NodeState, NodeType } from "@/lib/api";

const STATE_DOT: Record<NodeState, string> = {
  passed:      "bg-brand-green",
  skipped:     "bg-brand-green/60",
  available:   "bg-brand-primary animate-pulse",
  in_progress: "bg-brand-amber",
  locked:      "bg-gray-300",
};

const STATE_CARD: Record<NodeState, string> = {
  passed:      "bg-brand-green2 border-brand-green/30",
  skipped:     "bg-brand-green2 border-brand-green/20",
  available:   "bg-white border-brand-primary/40 shadow-lift cursor-pointer hover:-translate-y-0.5",
  in_progress: "bg-brand-amber2 border-brand-amber/40 cursor-pointer hover:-translate-y-0.5",
  locked:      "bg-gray-50 border-gray-100 opacity-50 cursor-not-allowed",
};

const STATE_BADGE: Record<NodeState, { cls: string; label: string }> = {
  passed:      { cls: "bg-brand-green2 text-brand-green",    label: "Tamamlandı"   },
  skipped:     { cls: "bg-brand-green2 text-brand-green/70", label: "Atlandı"      },
  available:   { cls: "bg-brand-light text-brand-primary",   label: "Sıradaki"     },
  in_progress: { cls: "bg-brand-amber2 text-brand-amber",    label: "Devam ediyor" },
  locked:      { cls: "bg-gray-100 text-gray-400",           label: "Kilitli"      },
};

const TYPE_ICONS: Record<NodeType, string> = {
  diagnostic:   "🔍",
  video:        "🎥",
  stage:        "🏁",
  sales_module: "💼",
};

interface Props {
  nodes: NodeSummary[];
  onNodeClick: (node: NodeSummary) => void;
}

interface FlatNode extends NodeSummary {
  isStage: boolean;
}

export function JourneyZigzag({ nodes, onNodeClick }: Props) {
  // Build ordered flat list: stage → its children → next stage → ...
  const roots = nodes
    .filter((n) => n.parent_id === null)
    .sort((a, b) => a.position - b.position);

  const flat: FlatNode[] = [];
  for (const root of roots) {
    flat.push({ ...root, isStage: true });
    const children = nodes
      .filter((n) => n.parent_id === root.node_id)
      .sort((a, b) => a.position - b.position);
    for (const child of children) {
      flat.push({ ...child, isStage: false });
    }
  }

  return (
    <div className="relative py-4">
      {/* Center vertical line */}
      <div className="absolute left-1/2 top-0 bottom-0 w-0.5 bg-gray-200 -translate-x-1/2" />

      <div className="flex flex-col gap-8">
        {flat.map((node, i) => {
          const isLeft = i % 2 === 0;
          const dotSize = node.isStage ? "w-5 h-5" : "w-3 h-3";

          return (
            <div
              key={node.node_id}
              className={`flex items-center ${isLeft ? "flex-row" : "flex-row-reverse"}`}
            >
              {/* Card side — w-5/12 */}
              <div className="w-5/12">
                <div
                  onClick={() => onNodeClick(node)}
                  className={`border-2 rounded-2xl transition-all duration-150 select-none
                    ${node.isStage ? "px-5 py-4" : "px-4 py-3"}
                    ${STATE_CARD[node.state]}`}
                >
                  <div className="flex items-center gap-2.5">
                    {node.isStage && (
                      <span className="text-xl flex-shrink-0">{TYPE_ICONS[node.type]}</span>
                    )}
                    <div className="flex-1 min-w-0">
                      <p className={`font-bold text-gray-900 truncate ${node.isStage ? "text-sm" : "text-xs"}`}>
                        {node.title}
                      </p>
                      <div className="flex flex-wrap gap-1 mt-1">
                        <span className={`pill text-[10px] ${STATE_BADGE[node.state].cls}`}>
                          {STATE_BADGE[node.state].label}
                        </span>
                        {node.badge_reward && (
                          <span className="pill bg-brand-amber2 text-brand-amber text-[10px]">
                            🏅 {node.badge_reward}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Center dot + connector */}
              <div className="w-2/12 flex items-center justify-center relative z-10">
                <div
                  className={`${dotSize} rounded-full flex-shrink-0 ring-4 ring-white ${STATE_DOT[node.state]}`}
                />
              </div>

              {/* Empty side — w-5/12 */}
              <div className="w-5/12" />
            </div>
          );
        })}
      </div>
    </div>
  );
}

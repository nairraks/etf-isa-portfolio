import { AssetClassHeatmapCard } from "./components/AssetClassHeatmapCard";
import { MonthlyPnlChart } from "./components/MonthlyPnlChart";
import { PortfolioComparisonCard } from "./components/PortfolioComparisonCard";
import { RiskDecompositionPanel } from "./components/RiskDecompositionPanel";
import { SnapshotActionFooter } from "./components/SnapshotActionFooter";
import type { A2UIComponentNode, A2UISurface, SnapshotDraft } from "./types";

interface Props {
  surface: A2UISurface;
  readOnly?: boolean;
  onRequestSnapshot?: (draft: SnapshotDraft) => void;
}

export function A2UIRenderer({ surface, readOnly = false, onRequestSnapshot }: Props) {
  const components = surface.surfaceUpdate?.components ?? [];
  const byId = new Map<string, A2UIComponentNode>();
  for (const node of components) {
    byId.set(node.id, node);
  }

  const renderNode = (id: string): React.ReactNode => {
    const node = byId.get(id);
    if (!node) return null;

    const entries = Object.entries(node.component);
    if (entries.length === 0) return null;
    const [type, props] = entries[0];

    switch (type) {
      case "Column": {
        const children = (props.children as string[]) ?? [];
        return (
          <div key={id} className="flex flex-col gap-3">
            {children.map((childId) => renderNode(childId))}
          </div>
        );
      }
      case "PortfolioComparisonCard":
        return (
          <PortfolioComparisonCard
            key={id}
            title={String(props.title ?? "Portfolio")}
            year={Number(props.year ?? 2025)}
            isLocked={Boolean(props.isLocked)}
            totalInvestment={Number(props.totalInvestment ?? 0)}
            holdingsCount={Number(props.holdingsCount ?? 0)}
            assetClasses={(props.assetClasses as never[]) ?? []}
            holdings={(props.holdings as never[]) ?? []}
          />
        );
      case "RiskDecompositionPanel":
        return (
          <RiskDecompositionPanel
            key={id}
            title={String(props.title ?? "Risk & Performance")}
            year={Number(props.year ?? 2025)}
            periodStart={props.periodStart ? String(props.periodStart) : undefined}
            periodEnd={props.periodEnd ? String(props.periodEnd) : undefined}
            cumulativeReturnPct={Number(props.cumulativeReturnPct ?? 0)}
            annualizedReturnPct={Number(props.annualizedReturnPct ?? 0)}
            annualizedVolPct={Number(props.annualizedVolPct ?? 0)}
            sharpeRatio={Number(props.sharpeRatio ?? 0)}
            maxDrawdownPct={Number(props.maxDrawdownPct ?? 0)}
            benchmarkReturnPct={props.benchmarkReturnPct as number | null | undefined}
            beta={props.beta as number | null | undefined}
            trackingErrorPct={props.trackingErrorPct as number | null | undefined}
            informationRatio={props.informationRatio as number | null | undefined}
            series={(props.series as never[]) ?? []}
          />
        );
      case "MonthlyPnlChart":
        return (
          <MonthlyPnlChart
            key={id}
            title={String(props.title ?? "Monthly P&L")}
            year={Number(props.year ?? 2026)}
            periodStart={props.periodStart ? String(props.periodStart) : undefined}
            periodEnd={props.periodEnd ? String(props.periodEnd) : undefined}
            totalReturnPct={Number(props.totalReturnPct ?? 0)}
            months={(props.months as never[]) ?? []}
          />
        );
      case "AssetClassHeatmapCard":
        return (
          <AssetClassHeatmapCard
            key={id}
            title={String(props.title ?? "Asset-Class Heatmap & Correlations")}
            year={Number(props.year ?? 2026)}
            periodStart={props.periodStart ? String(props.periodStart) : undefined}
            periodEnd={props.periodEnd ? String(props.periodEnd) : undefined}
            assetClasses={(props.assetClasses as string[]) ?? []}
            matrix={(props.matrix as never[]) ?? []}
            correlations={(props.correlations as never[]) ?? []}
            negativePairs={(props.negativePairs as never[]) ?? []}
          />
        );
      case "SnapshotActionFooter":
        return (
          <SnapshotActionFooter
            key={id}
            readOnly={readOnly}
            suggestedTitle={String(props.suggestedTitle ?? "Analysis Snapshot")}
            suggestedTags={(props.suggestedTags as string[]) ?? []}
            onCapture={
              onRequestSnapshot
                ? () =>
                    onRequestSnapshot({
                      surface,
                      portfolioYear: Number(props.portfolioYear ?? 2025),
                      analysisType: String(props.analysisType ?? "volatility_risk"),
                      questionPrompt: String(props.questionPrompt ?? ""),
                      suggestedTitle: String(props.suggestedTitle ?? "Analysis Snapshot"),
                      suggestedTags: (props.suggestedTags as string[]) ?? [],
                      metricsSummary: (props.metricsSummary as Record<string, unknown>) ?? {},
                    })
                : undefined
            }
          />
        );
      default:
        return (
          <div key={id} className="rounded border border-slate-200 bg-slate-50 p-2 text-xs text-slate-600">
            Unsupported A2UI component: {type}
          </div>
        );
    }
  };

  return <div className="w-full">{renderNode(surface.beginRendering.root)}</div>;
}

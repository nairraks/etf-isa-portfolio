import { useEffect, useState } from "react";
import { PortfolioComparisonCard } from "../a2ui/components/PortfolioComparisonCard";
import { RiskDecompositionPanel } from "../a2ui/components/RiskDecompositionPanel";

interface Props {
  year: number;
  onAskAnalyst: (prompt: string) => void;
}

export function YearAnalysisTab({ year, onAskAnalyst }: Props) {
  const [summary, setSummary] = useState<Record<string, unknown> | null>(null);
  const [perf, setPerf] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    Promise.all([
      fetch(`/api/analysis/${year}/summary`).then((r) => r.json()),
      fetch(`/api/analysis/${year}/performance`).then((r) => r.json()),
    ])
      .then(([s, p]) => {
        if (!active) return;
        setSummary(s);
        setPerf(p);
      })
      .catch((err) => {
        if (!active) return;
        setError(String(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [year]);

  if (loading) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 shadow-sm">
        Loading {year} portfolio & performance analytics...
      </div>
    );
  }

  if (error || !summary || !perf) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
        Failed to load {year} analysis: {error ?? "Unknown error"}
      </div>
    );
  }

  const metrics = (perf.metrics as Record<string, number | null | undefined>) ?? {};

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">FY{year} Portfolio Analysis</h2>
          <p className="text-xs text-slate-500">
            Source: {String(perf.source ?? "database")} • Backed by `etf_utils` & `etf_portfolio.db`
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => onAskAnalyst(`What was my ${year} volatility, Sharpe ratio, and max drawdown?`)}
            className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 transition hover:bg-indigo-100"
          >
            Ask Analyst about {year} Risk →
          </button>
        </div>
      </div>

      <RiskDecompositionPanel
        title={`${year} Performance, Volatility & Benchmark Comparison`}
        year={year}
        periodStart={String(perf.start_date ?? "")}
        periodEnd={String(perf.end_date ?? "")}
        cumulativeReturnPct={Number(metrics.cumulative_return_pct ?? 0)}
        annualizedReturnPct={Number(metrics.annualized_return_pct ?? 0)}
        annualizedVolPct={Number(metrics.annualized_vol_pct ?? 0)}
        sharpeRatio={Number(metrics.sharpe_ratio ?? 0)}
        maxDrawdownPct={Number(metrics.max_drawdown_pct ?? 0)}
        benchmarkReturnPct={metrics.benchmark_return_pct}
        beta={metrics.beta}
        trackingErrorPct={metrics.tracking_error_pct}
        informationRatio={metrics.information_ratio}
        series={(perf.series as never[]) ?? []}
      />

      <PortfolioComparisonCard
        title={`${year} Holdings & Asset-Class Split`}
        year={year}
        isLocked={Boolean(summary.is_locked)}
        totalInvestment={Number(summary.total_investment ?? 0)}
        holdingsCount={Number(summary.holdings_count ?? 0)}
        assetClasses={(summary.asset_classes as never[]) ?? []}
        holdings={(summary.holdings as never[]) ?? []}
      />
    </div>
  );
}

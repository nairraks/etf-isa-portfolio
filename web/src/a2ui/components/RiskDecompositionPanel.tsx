import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface SeriesPoint {
  date: string;
  portfolio_cum_pct: number;
  benchmark_cum_pct?: number;
}

interface Props {
  title: string;
  year: number;
  periodStart?: string;
  periodEnd?: string;
  cumulativeReturnPct?: number;
  annualizedReturnPct?: number;
  annualizedVolPct?: number;
  sharpeRatio?: number;
  maxDrawdownPct?: number;
  benchmarkReturnPct?: number | null;
  beta?: number | null;
  trackingErrorPct?: number | null;
  informationRatio?: number | null;
  series?: SeriesPoint[];
}

export function RiskDecompositionPanel({
  title,
  periodStart,
  periodEnd,
  cumulativeReturnPct = 0,
  annualizedReturnPct = 0,
  annualizedVolPct = 0,
  sharpeRatio = 0,
  maxDrawdownPct = 0,
  benchmarkReturnPct,
  beta,
  trackingErrorPct,
  informationRatio,
  series = [],
}: Props) {
  const kpis = [
    { label: "Cumulative Return", value: `${cumulativeReturnPct.toFixed(2)}%`, tone: "text-emerald-600" },
    { label: "Annualized Return", value: `${annualizedReturnPct.toFixed(2)}%`, tone: "text-emerald-600" },
    { label: "Annualized Vol", value: `${annualizedVolPct.toFixed(2)}%`, tone: "text-amber-600" },
    { label: "Sharpe Ratio", value: sharpeRatio.toFixed(2), tone: "text-indigo-600" },
    { label: "Max Drawdown", value: `${maxDrawdownPct.toFixed(2)}%`, tone: "text-rose-600" },
  ];

  if (beta !== null && beta !== undefined) {
    kpis.push({ label: "Beta vs VEVE", value: beta.toFixed(2), tone: "text-cyan-700" });
  }
  if (trackingErrorPct !== null && trackingErrorPct !== undefined) {
    kpis.push({ label: "Tracking Error", value: `${trackingErrorPct.toFixed(2)}%`, tone: "text-slate-800" });
  }
  if (informationRatio !== null && informationRatio !== undefined) {
    kpis.push({ label: "Info Ratio", value: informationRatio.toFixed(2), tone: "text-slate-800" });
  }
  if (benchmarkReturnPct !== null && benchmarkReturnPct !== undefined) {
    kpis.push({ label: "VEVE Return", value: `${benchmarkReturnPct.toFixed(2)}%`, tone: "text-slate-700" });
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-semibold text-slate-900">{title}</h3>
        {periodStart && periodEnd && (
          <span className="text-xs text-slate-500">
            {periodStart} → {periodEnd}
          </span>
        )}
      </div>

      <div className="mb-4 grid grid-cols-2 gap-2.5 sm:grid-cols-5">
        {kpis.map((k) => (
          <div key={k.label} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
            <div className="text-[11px] uppercase tracking-wide text-slate-500">{k.label}</div>
            <div className={`mt-1 text-lg font-semibold ${k.tone}`}>{k.value}</div>
          </div>
        ))}
      </div>

      {series.length > 0 && (
        <div className="h-64 w-full rounded-lg border border-slate-200 bg-slate-50/50 p-2">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={series}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" stroke="#64748b" tick={{ fontSize: 11 }} minTickGap={24} />
              <YAxis stroke="#64748b" tick={{ fontSize: 11 }} tickFormatter={(v) => `${v}%`} />
              <Tooltip
                contentStyle={{ backgroundColor: "#ffffff", borderColor: "#cbd5e1", color: "#0f172a", fontSize: 12 }}
                formatter={(value: number) => `${value.toFixed(2)}%`}
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line
                type="monotone"
                dataKey="portfolio_cum_pct"
                name="Portfolio TWR"
                stroke="#4f46e5"
                strokeWidth={2}
                dot={false}
              />
              {series.some((s) => s.benchmark_cum_pct !== undefined) && (
                <Line
                  type="monotone"
                  dataKey="benchmark_cum_pct"
                  name="VEVE Benchmark"
                  stroke="#059669"
                  strokeWidth={1.8}
                  dot={false}
                />
              )}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}

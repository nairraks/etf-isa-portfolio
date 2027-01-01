interface MatrixRow {
  month: string;
  values: Record<string, number>;
}

interface CorrRow {
  asset_class: string;
  values: Record<string, number>;
}

interface NegativePair {
  pair: string;
  correlation: number;
}

interface Props {
  title: string;
  year: number;
  periodStart?: string;
  periodEnd?: string;
  assetClasses?: string[];
  matrix?: MatrixRow[];
  correlations?: CorrRow[];
  negativePairs?: NegativePair[];
}

function heatCellClass(val: number): string {
  if (val >= 3) return "bg-emerald-500 text-white font-semibold";
  if (val >= 1) return "bg-emerald-200 text-emerald-950 font-medium";
  if (val > 0) return "bg-emerald-50 text-emerald-800";
  if (val <= -3) return "bg-rose-500 text-white font-semibold";
  if (val <= -1) return "bg-rose-200 text-rose-950 font-medium";
  if (val < 0) return "bg-rose-50 text-rose-800";
  return "bg-slate-50 text-slate-600";
}

function corrCellClass(val: number): string {
  if (val >= 0.7) return "bg-indigo-600 text-white font-semibold";
  if (val >= 0.3) return "bg-indigo-100 text-indigo-900";
  if (val < -0.1) return "bg-emerald-200 text-emerald-950 font-semibold";
  if (val < 0) return "bg-emerald-50 text-emerald-800 font-medium";
  return "bg-slate-50 text-slate-700";
}

export function AssetClassHeatmapCard({
  title,
  periodStart,
  periodEnd,
  assetClasses = [],
  matrix = [],
  correlations = [],
  negativePairs = [],
}: Props) {
  return (
    <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-slate-900">{title}</h3>
          {periodStart && periodEnd && (
            <p className="text-xs text-slate-500">
              {periodStart} → {periodEnd} • Monthly compounded asset-class returns & daily return correlations
            </p>
          )}
        </div>
        {negativePairs.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {negativePairs.map((np) => (
              <span
                key={np.pair}
                className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-[11px] font-medium text-emerald-800"
              >
                {np.pair}: {np.correlation.toFixed(2)}
              </span>
            ))}
          </div>
        )}
      </div>

      {matrix.length > 0 && (
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Monthly Return Heatmap (%)
          </h4>
          <div className="overflow-auto rounded-lg border border-slate-200">
            <table className="w-full text-center text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-3 py-2 text-left">Month</th>
                  {assetClasses.map((ac) => (
                    <th key={ac} className="px-3 py-2 capitalize">
                      {ac}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {matrix.map((row) => (
                  <tr key={row.month}>
                    <td className="bg-white px-3 py-2 text-left font-medium text-slate-800">{row.month}</td>
                    {assetClasses.map((ac) => {
                      const v = row.values[ac] ?? 0;
                      return (
                        <td key={ac} className={`px-3 py-2 ${heatCellClass(v)}`}>
                          {v >= 0 ? "+" : ""}
                          {v.toFixed(2)}%
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {correlations.length > 0 && (
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Asset-Class Pairwise Correlation Matrix (Negative = Diversifier)
          </h4>
          <div className="overflow-auto rounded-lg border border-slate-200">
            <table className="w-full text-center text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-3 py-2 text-left">Asset Class</th>
                  {assetClasses.map((ac) => (
                    <th key={ac} className="px-3 py-2 capitalize">
                      {ac}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {correlations.map((row) => (
                  <tr key={row.asset_class}>
                    <td className="bg-white px-3 py-2 text-left font-medium capitalize text-slate-800">
                      {row.asset_class}
                    </td>
                    {assetClasses.map((ac) => {
                      const v = row.values[ac] ?? 0;
                      return (
                        <td key={ac} className={`px-3 py-2 ${corrCellClass(v)}`}>
                          {v.toFixed(2)}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

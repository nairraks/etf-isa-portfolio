import { useState } from "react";

interface AssetClassItem {
  asset_class: string;
  count: number;
  cash_weight_pct?: number;
  risk_weight_pct?: number;
  investment?: number;
}

interface HoldingItem {
  ticker: string;
  name: string;
  asset_class: string;
  region?: string;
  ter?: number;
  cash_weight_pct?: number;
  risk_weight_pct?: number;
  investment?: number;
  last_year_return?: number;
  last_year_volatility?: number;
}

interface Props {
  title: string;
  year: number;
  isLocked?: boolean;
  totalInvestment?: number;
  holdingsCount?: number;
  assetClasses?: AssetClassItem[];
  holdings?: HoldingItem[];
}

export function PortfolioComparisonCard({
  title,
  year,
  isLocked,
  totalInvestment = 0,
  holdingsCount = 0,
  assetClasses = [],
  holdings = [],
}: Props) {
  const [weightMode, setWeightMode] = useState<"cash" | "risk">("cash");

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-slate-900">{title}</h3>
          <p className="text-xs text-slate-500">
            Year {year} {isLocked ? "• Locked" : "• Draft"} • {holdingsCount} ETFs
            {totalInvestment > 0 ? ` • £${totalInvestment.toLocaleString()}` : ""}
          </p>
        </div>
        <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 text-xs">
          <button
            type="button"
            onClick={() => setWeightMode("cash")}
            className={`rounded-md px-2.5 py-1 transition ${
              weightMode === "cash" ? "bg-indigo-600 text-white shadow-xs" : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Cash Weights
          </button>
          <button
            type="button"
            onClick={() => setWeightMode("risk")}
            className={`rounded-md px-2.5 py-1 transition ${
              weightMode === "risk" ? "bg-indigo-600 text-white shadow-xs" : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Risk Weights
          </button>
        </div>
      </div>

      {assetClasses.length > 0 && (
        <div className="mb-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
          {assetClasses.map((ac) => {
            const pct = weightMode === "cash" ? ac.cash_weight_pct : ac.risk_weight_pct;
            return (
              <div key={ac.asset_class} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                <div className="text-xs uppercase tracking-wide text-slate-500">{ac.asset_class}</div>
                <div className="mt-1 text-lg font-semibold text-indigo-600">
                  {pct !== undefined ? `${pct.toFixed(1)}%` : `${ac.count} ETFs`}
                </div>
                <div className="text-[11px] text-slate-500">{ac.count} holdings</div>
              </div>
            );
          })}
        </div>
      )}

      {holdings.length > 0 && (
        <div className="max-h-72 overflow-auto rounded-lg border border-slate-200">
          <table className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-slate-50 text-slate-600">
              <tr>
                <th className="px-3 py-2">Ticker</th>
                <th className="px-3 py-2">Name</th>
                <th className="px-3 py-2">Class</th>
                <th className="px-3 py-2 text-right">Weight</th>
                <th className="px-3 py-2 text-right">1Y Ret</th>
                <th className="px-3 py-2 text-right">1Y Vol</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {holdings.map((h) => {
                const w = weightMode === "cash" ? h.cash_weight_pct : h.risk_weight_pct;
                return (
                  <tr key={h.ticker} className="hover:bg-slate-50">
                    <td className="px-3 py-2 font-mono font-semibold text-indigo-600">{h.ticker}</td>
                    <td className="px-3 py-2 text-slate-800">{h.name}</td>
                    <td className="px-3 py-2 text-slate-500">{h.asset_class}</td>
                    <td className="px-3 py-2 text-right text-slate-800">
                      {w !== undefined ? `${w.toFixed(1)}%` : "—"}
                    </td>
                    <td className="px-3 py-2 text-right font-medium text-emerald-600">
                      {h.last_year_return !== undefined ? `${h.last_year_return.toFixed(1)}%` : "—"}
                    </td>
                    <td className="px-3 py-2 text-right font-medium text-amber-600">
                      {h.last_year_volatility !== undefined ? `${h.last_year_volatility.toFixed(1)}%` : "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

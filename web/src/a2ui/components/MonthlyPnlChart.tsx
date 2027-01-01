import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface MonthRow {
  month: string;
  monthly_return_pct: number;
  cumulative_return_pct: number;
  monthly_pnl_gbp: number;
}

interface Props {
  title: string;
  year: number;
  periodStart?: string;
  periodEnd?: string;
  totalReturnPct?: number;
  months?: MonthRow[];
}

export function MonthlyPnlChart({
  title,
  periodStart,
  periodEnd,
  totalReturnPct = 0,
  months = [],
}: Props) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-slate-900">{title}</h3>
          {periodStart && periodEnd && (
            <p className="text-xs text-slate-500">
              {periodStart} → {periodEnd} • Total TWR:{" "}
              <span className="font-semibold text-indigo-600">{totalReturnPct.toFixed(2)}%</span>
            </p>
          )}
        </div>
      </div>

      {months.length > 0 && (
        <>
          <div className="mb-4 h-64 w-full rounded-lg border border-slate-200 bg-slate-50/50 p-2">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={months}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" stroke="#64748b" tick={{ fontSize: 11 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 11 }} tickFormatter={(v) => `${v}%`} />
                <ReferenceLine y={0} stroke="#94a3b8" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#ffffff",
                    borderColor: "#cbd5e1",
                    color: "#0f172a",
                    fontSize: 12,
                  }}
                  formatter={(value: number, name: string) =>
                    name === "monthly_return_pct"
                      ? [`${value.toFixed(2)}%`, "Monthly Return"]
                      : [`£${value.toFixed(0)}`, "Est. P&L"]
                  }
                />
                <Bar dataKey="monthly_return_pct" name="monthly_return_pct" radius={[4, 4, 0, 0]}>
                  {months.map((m) => (
                    <Cell
                      key={m.month}
                      fill={m.monthly_return_pct >= 0 ? "#10b981" : "#f43f5e"}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="overflow-auto rounded-lg border border-slate-200">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-3 py-2">Month</th>
                  <th className="px-3 py-2 text-right">Monthly Return</th>
                  <th className="px-3 py-2 text-right">Est. Monthly P&L</th>
                  <th className="px-3 py-2 text-right">Cumulative TWR</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {months.map((m) => (
                  <tr key={m.month} className="hover:bg-slate-50">
                    <td className="px-3 py-1.5 font-medium text-slate-800">{m.month}</td>
                    <td
                      className={`px-3 py-1.5 text-right font-medium ${
                        m.monthly_return_pct >= 0 ? "text-emerald-600" : "text-rose-600"
                      }`}
                    >
                      {m.monthly_return_pct >= 0 ? "+" : ""}
                      {m.monthly_return_pct.toFixed(2)}%
                    </td>
                    <td
                      className={`px-3 py-1.5 text-right ${
                        m.monthly_pnl_gbp >= 0 ? "text-emerald-600" : "text-rose-600"
                      }`}
                    >
                      {m.monthly_pnl_gbp >= 0 ? "+" : ""}£{m.monthly_pnl_gbp.toFixed(0)}
                    </td>
                    <td className="px-3 py-1.5 text-right text-slate-700">
                      {m.cumulative_return_pct >= 0 ? "+" : ""}
                      {m.cumulative_return_pct.toFixed(2)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}

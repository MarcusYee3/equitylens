import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

function ChartTooltip({ active, payload, label, formatValue }) {
  if (!active || !payload || !payload.length) return null;
  const value = payload[0].value;
  if (value === null || value === undefined) return null;
  return (
    <div className="chart-tooltip">
      <div className="muted" style={{ marginBottom: 2 }}>{label}</div>
      <div>{formatValue(value)}</div>
    </div>
  );
}

function EndDot(props) {
  const { cx, cy, index, dataLength, color } = props;
  if (index !== dataLength - 1 || cx == null || cy == null) return null;
  return (
    <circle cx={cx} cy={cy} r={5} fill={color} stroke="var(--surface-1)" strokeWidth={2} />
  );
}

export default function TimeSeriesPanel({ title, data, dataKey, color, formatValue, formatAxis }) {
  const dataLength = data.length;
  const last = [...data].reverse().find((d) => d[dataKey] !== null && d[dataKey] !== undefined);

  return (
    <div>
      <div className="panel-title">
        {title}
        {last && (
          <span className="secondary" style={{ fontWeight: 400, marginLeft: 8 }}>
            latest: {formatValue(last[dataKey])}
          </span>
        )}
      </div>
      <ResponsiveContainer width="100%" height={140}>
        <AreaChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="var(--gridline)" vertical={false} strokeWidth={1} />
          <XAxis
            dataKey="date"
            tick={{ fill: "var(--text-muted)", fontSize: 11 }}
            axisLine={{ stroke: "var(--baseline)" }}
            tickLine={false}
            minTickGap={40}
          />
          <YAxis
            tick={{ fill: "var(--text-muted)", fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            width={48}
            tickFormatter={formatAxis}
          />
          <Tooltip
            content={<ChartTooltip formatValue={formatValue} />}
            cursor={{ stroke: "var(--baseline)", strokeWidth: 1 }}
          />
          <Area
            type="monotone"
            dataKey={dataKey}
            stroke={color}
            strokeWidth={2}
            fill={color}
            fillOpacity={0.1}
            connectNulls
            dot={({ key, ...dotProps }) => (
              <EndDot key={key ?? dotProps.index} {...dotProps} dataLength={dataLength} color={color} />
            )}
            activeDot={{ r: 5, fill: color, stroke: "var(--surface-1)", strokeWidth: 2 }}
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

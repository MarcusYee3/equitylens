export default function SentimentBadge({ score }) {
  if (score === null || score === undefined) {
    return <span className="muted">no data</span>;
  }
  let tone = "neutral";
  if (score > 0.15) tone = "positive";
  else if (score < -0.15) tone = "negative";

  return (
    <span className={`badge ${tone}`}>
      <span className="badge-dot" />
      {tone} ({score.toFixed(2)})
    </span>
  );
}

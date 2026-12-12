import React from 'react';

const LABEL = { high: 'High', medium: 'Medium', low: 'Low' };

export default function RiskBadge({ level, risk }) {
  if (!level) return <span className="badge badge-none">No prediction</span>;
  const pct = typeof risk === 'number' ? ' ' + Math.round(risk * 100) + '%' : '';
  return <span className={'badge badge-' + level}>{LABEL[level] || level}{pct}</span>;
}

import React from 'react';

export function Loading({ label = 'Loading...' }) {
  return (
    <div className="state">
      <div className="spinner" />
      <p className="muted">{label}</p>
    </div>
  );
}

export function ErrorBox({ message, onRetry }) {
  return (
    <div className="state state-error">
      <p><strong>Something went wrong.</strong></p>
      <p className="muted">{message}</p>
      {onRetry && <button className="btn btn-primary" onClick={onRetry}>Retry</button>}
    </div>
  );
}

export function Empty({ title, hint }) {
  return (
    <div className="state">
      <p><strong>{title}</strong></p>
      {hint && <p className="muted">{hint}</p>}
    </div>
  );
}

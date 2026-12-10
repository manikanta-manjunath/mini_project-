'use client';

import React from 'react';

interface RecoveryBarProps {
  value: number | null;
}

export function RecoveryBar({ value }: RecoveryBarProps) {
  if (value === null || !Number.isFinite(value)) {
    return <span className="lab-caption">—</span>;
  }

  const percentage = Math.max(0, Math.min(100, value));

  return (
    <div className="lab-meter">
      <span>{percentage.toFixed(2)}%</span>
      <span className="lab-meter-track" aria-hidden="true">
        <span className="lab-meter-fill" style={{ inlineSize: percentage + '%' }} />
      </span>
    </div>
  );
}

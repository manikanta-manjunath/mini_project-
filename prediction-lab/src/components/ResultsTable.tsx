'use client';

import React from 'react';
import { BatchCsvPredictionResult, TARGET_METALS } from '@/lib/types';
import { RecoveryBar } from './RecoveryBar';

interface ResultsTableProps {
  result: BatchCsvPredictionResult;
  onDownloadResults: () => void;
}

function formatHeaderLabel(key: string): string {
  const knownLabels: Record<string, string> = {
    temperature_C: 'Temperature (°C)',
    reaction_time_min: 'Time (min)',
    acid_concentration_mol_L: 'Acid conc. (mol/L)',
    acid_name: 'Acid',
    h2o2_concentration_vol_pct: 'Peroxide (vol%)',
    solid_to_liquid_ratio_g_L: 'S/L ratio (g/L)',
    battery_chemistry: 'Feed chemistry',
  };
  return knownLabels[key] ?? key;
}

export function ResultsTable({ result, onDownloadResults }: ResultsTableProps) {
  const inputColumns: string[] = [];
  const seen = new Set<string>();
  for (const row of result.rows) {
    for (const key of Object.keys(row.inputs)) {
      if (!seen.has(key)) {
        seen.add(key);
        inputColumns.push(key);
      }
    }
  }

  const modelVersionEntries = Object.entries(result.modelVersions);
  const hasWarnings = result.rows.some((r) => r.warnings.length > 0);

  return (
    <section className="lab-results" aria-labelledby="results-heading">
      <div className="lab-results-heading">
        <div>
          <h2 id="results-heading">Predicted metal recovery</h2>
          <p className="lab-caption">
            {result.rows.length} {result.rows.length === 1 ? 'condition' : 'conditions'} on a 0–100% scale
          </p>
        </div>
        <button type="button" onClick={onDownloadResults} className="lab-button">
          Download results CSV
        </button>
      </div>

      {modelVersionEntries.length > 0 && (
        <dl className="lab-version-list" aria-label="Model versions used">
          {modelVersionEntries.map(([metal, version]) => (
            <div key={metal}>
              <dt>{metal === 'default' ? 'Model' : metal}</dt>
              <dd>{version}</dd>
            </div>
          ))}
        </dl>
      )}

      <div
        tabIndex={0}
        role="region"
        aria-labelledby="results-table-caption"
        className="lab-table-scroll lab-results-scroll"
      >
        <table className="lab-table">
          <caption id="results-table-caption" className="visually-hidden">
            Predicted recovery percentages and submitted leaching conditions by CSV line
          </caption>
          <thead>
            <tr>
              <th scope="col" className="lab-row-number">CSV line</th>
              {TARGET_METALS.map((metal) => (
                <th key={metal} scope="col" className="lab-metal-column" aria-label={metal + ' recovery'}>
                  <span className="lab-metal-symbol">{metal}</span>
                </th>
              ))}
              {inputColumns.map((column, index) => (
                <th key={column} scope="col" className={index === 0 ? 'lab-input-start' : undefined}>
                  {formatHeaderLabel(column)}
                </th>
              ))}
              {hasWarnings && <th scope="col">Warnings</th>}
            </tr>
          </thead>
          <tbody>
            {result.rows.map((row) => (
              <tr key={row.rowNumber}>
                <th scope="row" className="lab-row-number lab-number">{row.rowNumber}</th>
                {TARGET_METALS.map((metal) => (
                  <td key={metal} className="lab-metal-column">
                    <RecoveryBar value={row.recoveries[metal]} />
                  </td>
                ))}
                {inputColumns.map((column, index) => (
                  <td key={column} className={index === 0 ? 'lab-number lab-input-start' : 'lab-number'}>
                    {row.inputs[column]?.trim() || <span className="lab-caption">Default</span>}
                  </td>
                ))}
                {hasWarnings && (
                  <td className="lab-warning-cell">
                    {row.warnings.length ? row.warnings.join(' · ') : '—'}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="lab-caption lab-result-note">Recovery estimates require experimental validation</p>
    </section>
  );
}

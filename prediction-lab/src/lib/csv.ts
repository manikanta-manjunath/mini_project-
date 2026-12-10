import { FieldKey, ParsedConditions, PredictionResultRow, TARGET_METALS } from './types';

export const MAX_CSV_FILE_BYTES = 2 * 1024 * 1024; // 2 MB
export const MAX_CSV_ROWS = 100;

export interface ParsedCsvDocument {
  headers: string[];
  rows: string[][];
}

/**
 * RFC-4180 compliant CSV parser handling quotes, escaped double-quotes,
 * CRLF/LF line endings, and leading UTF-8 BOM.
 */
export function parseCsvText(rawText: string): ParsedCsvDocument {
  const text = rawText.replace(/^\uFEFF/, '');
  const records: string[][] = [];
  let row: string[] = [];
  let cell = '';
  let inQuotes = false;

  for (let i = 0; i < text.length; i++) {
    const ch = text[i];

    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          cell += '"';
          i++;
        } else {
          inQuotes = false;
        }
      } else {
        cell += ch;
      }
      continue;
    }

    if (ch === '"') {
      inQuotes = true;
    } else if (ch === ',') {
      row.push(cell);
      cell = '';
    } else if (ch === '\r') {
      if (text[i + 1] === '\n') i++;
      row.push(cell);
      records.push(row);
      row = [];
      cell = '';
    } else if (ch === '\n') {
      row.push(cell);
      records.push(row);
      row = [];
      cell = '';
    } else {
      cell += ch;
    }
  }

  if (cell.length > 0 || row.length > 0) {
    row.push(cell);
    records.push(row);
  }

  // Drop trailing blank lines
  const nonEmptyRecords = records.filter((r) => r.some((value) => value.trim() !== ''));
  if (nonEmptyRecords.length === 0) {
    return { headers: [], rows: [] };
  }

  const headers = nonEmptyRecords[0].map((h) => h.trim());
  const rows = nonEmptyRecords.slice(1);
  return { headers, rows };
}

/**
 * Extract the exact column headers from the first line of the downloaded CSV template.
 */
export function parseCsvHeaderLine(templateCsvText: string): string[] {
  const parsed = parseCsvText(templateCsvText);
  return parsed.headers;
}

function normalizeHeaderToken(header: string): string {
  return header
    .trim()
    .toLowerCase()
    .replace(/°/g, '')
    .replace(/₂/g, '2')
    .replace(/%/g, 'pct')
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '');
}

const HEADER_MATCHERS: Record<FieldKey, readonly string[]> = {
  temperature_C: ['temperature_c', 'temperature', 'temp_c', 'temp'],
  reaction_time_min: ['reaction_time_min', 'reaction_time', 'time_min', 'duration_min'],
  acid_concentration_mol_L: [
    'acid_concentration_mol_l',
    'acid_concentration',
    'acid_conc_mol_l',
    'acid_conc',
    'concentration_mol_l',
  ],
  acid_name: ['acid_name', 'acid', 'acid_type', 'leachant_acid'],
  h2o2_concentration_vol_pct: [
    'h2o2_concentration_vol_pct',
    'peroxide_concentration_vol_pct',
    'h2o2_vol_pct',
    'peroxide_vol_pct',
    'peroxide_concentration',
    'h2o2_concentration',
    'peroxide',
    'h2o2',
  ],
  solid_to_liquid_ratio_g_L: [
    'solid_to_liquid_ratio_g_l',
    'solid_to_liquid_g_l',
    'solid_to_liquid_ratio',
    'sl_ratio_g_l',
    's_l_ratio',
    'solid_liquid_ratio',
  ],
  battery_chemistry: [
    'battery_chemistry',
    'feed_chemistry',
    'cathode_chemistry',
    'chemistry',
  ],
};

/**
 * Match a runtime CSV template header to our logical FieldKey.
 * Uses the exact header strings from GET /api/v1/predictions/batch/csv-template
 * without hardcoding column order or fixed header spellings.
 */
export function matchTemplateHeaderToField(header: string): FieldKey | null {
  const exactOrder: FieldKey[] = [
    'temperature_C',
    'reaction_time_min',
    'acid_concentration_mol_L',
    'acid_name',
    'h2o2_concentration_vol_pct',
    'solid_to_liquid_ratio_g_L',
    'battery_chemistry',
  ];

  // 1. Exact match first
  for (const key of exactOrder) {
    if (header.trim() === key) return key;
  }

  // 2. Normalized token match
  const token = normalizeHeaderToken(header);
  for (const key of exactOrder) {
    if (HEADER_MATCHERS[key].includes(token)) return key;
  }

  // 3. Substring fallback for descriptive template headers like "Temperature (°C)"
  if (token.includes('temperature')) return 'temperature_C';
  if (token.includes('reaction_time') || token === 'time') return 'reaction_time_min';
  if (token.includes('acid') && token.includes('conc')) return 'acid_concentration_mol_L';
  if (token.includes('acid')) return 'acid_name';
  if (token.includes('peroxide') || token.includes('h2o2')) return 'h2o2_concentration_vol_pct';
  if (token.includes('solid') && token.includes('liquid')) return 'solid_to_liquid_ratio_g_L';
  if (token.includes('chemistry')) return 'battery_chemistry';

  return null;
}

export function escapeCsvCell(value: unknown, protectFormulas = false): string {
  const raw = value === null || value === undefined ? '' : String(value);
  const safe = protectFormulas && /^[=+\-@]/.test(raw) ? `'${raw}` : raw;
  if (/[",\r\n]/.test(safe)) {
    return `"${safe.replace(/"/g, '""')}"`;
  }
  return safe;
}

/**
 * Convert confirmed editable fields into a one-row CSV using the exact
 * column headers fetched from the template at runtime.
 * Blank optional fields are serialized as empty cells ("") so model defaults apply.
 */
export function buildOneRowCsvFromTemplate(
  templateHeaders: string[],
  conditions: ParsedConditions
): string {
  const headerLine = templateHeaders.map((h) => escapeCsvCell(h)).join(',');
  const rowCells = templateHeaders.map((header) => {
    const fieldKey = matchTemplateHeaderToField(header);
    if (!fieldKey) return '';
    const val = conditions[fieldKey].value.trim();
    return escapeCsvCell(val);
  });
  return `${headerLine}\n${rowCells.join(',')}\n`;
}

/**
 * Build a downloadable results CSV from returned rows, predictions, and model versions.
 */
export function buildResultsCsv(
  rows: PredictionResultRow[],
  modelVersions: Record<string, string>
): string {
  const inputHeaders: string[] = [];
  const seen = new Set<string>();
  for (const row of rows) {
    for (const key of Object.keys(row.inputs)) {
      if (!seen.has(key)) {
        seen.add(key);
        inputHeaders.push(key);
      }
    }
  }

  const metalPredictionHeaders = TARGET_METALS.map((m) => `${m}_predicted_recovery_pct`);
  const modelVersionHeaders = TARGET_METALS.map((m) => `${m}_model_version`);
  const extraVersionHeaders = Object.keys(modelVersions)
    .filter((k) => !(TARGET_METALS as readonly string[]).includes(k))
    .map((k) => `model_version_${k}`);

  const allHeaders = [
    'row_number',
    ...inputHeaders,
    ...metalPredictionHeaders,
    ...modelVersionHeaders,
    ...extraVersionHeaders,
    'warnings',
  ];

  const lines: string[] = [allHeaders.map((h) => escapeCsvCell(h, true)).join(',')];

  for (const row of rows) {
    const cells: string[] = [
      escapeCsvCell(row.rowNumber, true),
      ...inputHeaders.map((key) => escapeCsvCell(row.inputs[key] ?? '', true)),
      ...TARGET_METALS.map((metal) => {
        const val = row.recoveries[metal];
        return escapeCsvCell(val === null ? '' : val.toFixed(2), true);
      }),
      ...TARGET_METALS.map((metal) => escapeCsvCell(modelVersions[metal] ?? modelVersions.default ?? '', true)),
      ...Object.keys(modelVersions)
        .filter((k) => !(TARGET_METALS as readonly string[]).includes(k))
        .map((k) => escapeCsvCell(modelVersions[k] ?? '', true)),
      escapeCsvCell(row.warnings.join('; '), true),
    ];
    lines.push(cells.join(','));
  }

  return `${lines.join('\n')}\n`;
}

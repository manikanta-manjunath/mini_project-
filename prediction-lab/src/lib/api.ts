import { parseCsvHeaderLine } from './csv';
import {
  BatchCsvPredictionResult,
  FastApiValidationErrorResponse,
  FieldKey,
  NormalizedApiError,
  OpenApiErrorResponse,
  ParsedCsvError,
  PredictionResultRow,
  TARGET_METALS,
  TargetMetal,
} from './types';

export function getApiBaseUrl(): string {
  const configuredUrl = (process.env.NEXT_PUBLIC_API_BASE_URL ?? '').trim().replace(/\/+$/, '');
  return configuredUrl || 'http://127.0.0.1:8000';
}

function buildApiUrl(path: string): string {
  return `${getApiBaseUrl()}${path}`;
}

const KNOWN_FIELD_ALIASES: Record<string, FieldKey> = {
  temperature_c: 'temperature_C',
  temperature: 'temperature_C',
  reaction_time_min: 'reaction_time_min',
  reaction_time: 'reaction_time_min',
  acid_concentration_mol_l: 'acid_concentration_mol_L',
  acid_concentration: 'acid_concentration_mol_L',
  acid_name: 'acid_name',
  acid: 'acid_name',
  h2o2_concentration_vol_pct: 'h2o2_concentration_vol_pct',
  peroxide_concentration: 'h2o2_concentration_vol_pct',
  solid_to_liquid_ratio_g_l: 'solid_to_liquid_ratio_g_L',
  solid_to_liquid_ratio: 'solid_to_liquid_ratio_g_L',
  battery_chemistry: 'battery_chemistry',
  feed_chemistry: 'battery_chemistry',
};

function mapColumnToFieldKey(name?: string | null): FieldKey | null {
  if (!name) return null;
  const cleaned = name
    .trim()
    .toLowerCase()
    .replace(/^items\[\d+\]\./, '')
    .replace(/^rows\[\d+\]\./, '')
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '');
  return KNOWN_FIELD_ALIASES[cleaned] ?? null;
}

function extractRowAndColumn(
  fieldStr?: string | null,
  issue?: string,
  explicitRow?: number | null,
  explicitCol?: string | null
): { row?: number; column?: string } {
  let row = typeof explicitRow === 'number' ? explicitRow : undefined;
  let column = explicitCol || undefined;

  if (row === undefined && fieldStr) {
    const bracketMatch = fieldStr.match(/(items|rows)\[(\d+)\]/i);
    if (bracketMatch) {
      const number = Number(bracketMatch[2]);
      row = bracketMatch[1].toLowerCase() === 'items' ? number + 1 : number;
    } else {
      const rowMatch = fieldStr.match(/row[_\s#]*(\d+)/i);
      if (rowMatch) row = Number(rowMatch[1]);
    }
  }

  if (row === undefined && issue) {
    const issueRowMatch = issue.match(/row[_\s#]*(\d+)/i);
    if (issueRowMatch) row = Number(issueRowMatch[1]);
  }

  if (!column && fieldStr) {
    const stripped = fieldStr
      .replace(/(?:items|rows)\[\d+\]\.?/i, '')
      .replace(/row[_\s#]*\d+[:.,\s]*/i, '')
      .trim();
    if (stripped) column = stripped;
  }

  return { row, column };
}

export function normalizeApiError(
  status: number | undefined,
  payload: unknown,
  fallbackMessage = 'An unexpected error occurred while contacting the prediction API.'
): NormalizedApiError {
  const fieldErrors: Partial<Record<FieldKey, string>> = {};
  const csvErrors: ParsedCsvError[] = [];

  if (payload && typeof payload === 'object') {
    // 1. OpenAPI ErrorResponse envelope: { error: { code, message, details }, request_id }
    if ('error' in payload && payload.error && typeof payload.error === 'object') {
      const errObj = (payload as OpenApiErrorResponse).error;
      const details = Array.isArray(errObj.details) ? errObj.details : [];

      for (const detail of details) {
        const issue = detail.issue || errObj.message || fallbackMessage;
        const { row, column } = extractRowAndColumn(
          detail.field,
          issue,
          detail.row,
          detail.column
        );
        const mappedKey = mapColumnToFieldKey(column ?? detail.field);
        if (mappedKey && !fieldErrors[mappedKey]) {
          fieldErrors[mappedKey] = issue;
        }
        csvErrors.push({
          row,
          column,
          message: issue,
        });
      }

      return {
        status,
        code: errObj.code,
        message: errObj.message || fallbackMessage,
        requestId: (payload as OpenApiErrorResponse).request_id,
        fieldErrors,
        csvErrors,
        isNetworkError: false,
      };
    }

    // 2. FastAPI HTTPValidationError: { detail: [{ loc, msg, type }] }
    if ('detail' in payload && Array.isArray((payload as FastApiValidationErrorResponse).detail)) {
      const detailList = (payload as FastApiValidationErrorResponse).detail ?? [];
      for (const entry of detailList) {
        const locPath = entry.loc.map(String).join('.');
        const { row, column } = extractRowAndColumn(locPath, entry.msg);
        const mappedKey = mapColumnToFieldKey(column ?? String(entry.loc.at(-1) ?? ''));
        if (mappedKey && !fieldErrors[mappedKey]) {
          fieldErrors[mappedKey] = entry.msg;
        }
        csvErrors.push({
          row,
          column,
          message: entry.msg,
        });
      }
      return {
        status,
        code: 'VALIDATION_ERROR',
        message: detailList[0]?.msg || 'Validation failed.',
        fieldErrors,
        csvErrors,
        isNetworkError: false,
      };
    }
  }

  return {
    status,
    message: fallbackMessage,
    fieldErrors,
    csvErrors,
    isNetworkError: false,
  };
}

export interface CsvTemplateResult {
  headers: string[];
  rawCsv: string;
  filename: string;
}

/**
 * Fetches GET /api/v1/predictions/batch/csv-template and reads exact column
 * headers from its first line at runtime.
 */
export async function fetchCsvTemplate(signal?: AbortSignal): Promise<CsvTemplateResult> {
  const url = buildApiUrl('/api/v1/predictions/batch/csv-template');
  let res: Response;
  try {
    res = await fetch(url, {
      method: 'GET',
      headers: { Accept: 'text/csv, text/plain, */*' },
      signal,
    });
  } catch (err) {
    if ((err as Error)?.name === 'AbortError') throw err;
    throw {
      message: 'Could not reach the backend API to download the CSV template. Check your connection and retry.',
      fieldErrors: {},
      csvErrors: [],
      isNetworkError: true,
    } satisfies NormalizedApiError;
  }

  if (!res.ok) {
    let payload: unknown = null;
    try {
      payload = await res.json();
    } catch {
      payload = null;
    }
    throw normalizeApiError(
      res.status,
      payload,
      `Failed to fetch CSV template (HTTP ${res.status}).`
    );
  }

  const rawCsv = await res.text();
  const mediaType = res.headers.get('Content-Type')?.split(';', 1)[0];
  const headers = mediaType === 'text/csv' || mediaType === 'text/plain'
    ? parseCsvHeaderLine(rawCsv)
    : [];
  if (headers.length === 0) {
    throw {
      status: res.status,
      message: 'The downloaded CSV template did not contain a valid header row.',
      fieldErrors: {},
      csvErrors: [],
      isNetworkError: false,
    } satisfies NormalizedApiError;
  }

  const disposition = res.headers.get('Content-Disposition') ?? '';
  const match = disposition.match(/filename="?([^";]+)"?/i);
  const filename = match?.[1] || 'leaching-conditions-template.csv';

  return { headers, rawCsv, filename };
}

function toFiniteRecovery(value: unknown): number | null {
  if (typeof value === 'number' && Number.isFinite(value)) return value;
  if (typeof value === 'string' && value.trim() !== '') {
    const n = Number(value);
    if (Number.isFinite(n)) return n;
  }
  return null;
}

/** Normalize the backend's CSV rows for display and export. */
export function normalizeBatchCsvResponse(
  payload: unknown,
  fallbackInputs?: Record<string, string>[]
): BatchCsvPredictionResult {
  const root = (payload && typeof payload === 'object' ? payload : {}) as Record<string, unknown>;

  const rawList = Array.isArray(payload)
    ? payload
    : Array.isArray(root.rows)
      ? root.rows
      : Array.isArray(root.results)
        ? root.results
        : Array.isArray(root.predictions)
          ? root.predictions
          : [];

  const modelVersions: Record<string, string> = {};
  if (root.model_versions && typeof root.model_versions === 'object' && !Array.isArray(root.model_versions)) {
    for (const [k, v] of Object.entries(root.model_versions as Record<string, unknown>)) {
      if (typeof v === 'string' && v.trim()) modelVersions[k] = v;
    }
  } else if (typeof root.model_version === 'string' && root.model_version.trim()) {
    if (typeof root.metal === 'string' && (TARGET_METALS as readonly string[]).includes(root.metal)) {
      modelVersions[root.metal] = root.model_version;
    } else {
      modelVersions.default = root.model_version;
    }
  }

  const rows: PredictionResultRow[] = rawList.map((entry, idx) => {
    const item = (entry && typeof entry === 'object' ? entry : {}) as Record<string, unknown>;

    const inputsObj =
      item.inputs && typeof item.inputs === 'object'
        ? (item.inputs as Record<string, unknown>)
        : fallbackInputs?.[idx] ?? {};

    const inputs: Record<string, string> = {};
    for (const [k, v] of Object.entries(inputsObj)) {
      inputs[k] = v === null || v === undefined ? '' : String(v);
    }

    const recoveries: Record<TargetMetal, number | null> = {
      Li: null,
      Co: null,
      Ni: null,
      Mn: null,
    };

    const warnings = new Set(
      Array.isArray(item.warnings)
        ? item.warnings.filter((warning): warning is string => typeof warning === 'string')
        : []
    );
    const predObj =
      item.predictions && typeof item.predictions === 'object'
        ? (item.predictions as Record<string, unknown>)
        : item.recoveries && typeof item.recoveries === 'object'
          ? (item.recoveries as Record<string, unknown>)
          : item;

    for (const metal of TARGET_METALS) {
      const candidate =
        predObj[metal] ??
        predObj[metal.toLowerCase()] ??
        predObj[`${metal}_recovery_pct`] ??
        predObj[`${metal.toLowerCase()}_recovery_pct`];

      if (candidate && typeof candidate === 'object') {
        const nested = candidate as Record<string, unknown>;
        recoveries[metal] = toFiniteRecovery(nested.predicted_recovery_pct ?? nested.value);
        if (typeof nested.model_version === 'string' && !modelVersions[metal]) {
          modelVersions[metal] = nested.model_version;
        }
        if (Array.isArray(nested.warnings)) {
          for (const warning of nested.warnings) {
            if (typeof warning === 'string') warnings.add(warning);
          }
        }
      } else {
        recoveries[metal] = toFiniteRecovery(candidate);
      }
    }

    // Support single-metal BatchPredictionResponse shape if returned
    if (
      typeof item.predicted_recovery_pct === 'number' &&
      typeof root.metal === 'string' &&
      (TARGET_METALS as readonly string[]).includes(root.metal)
    ) {
      recoveries[root.metal as TargetMetal] = toFiniteRecovery(item.predicted_recovery_pct);
    }

    if (item.model_versions && typeof item.model_versions === 'object') {
      for (const [k, v] of Object.entries(item.model_versions as Record<string, unknown>)) {
        if (typeof v === 'string' && v.trim() && !modelVersions[k]) {
          modelVersions[k] = v;
        }
      }
    }

    const rowNumber =
      typeof item.row_number === 'number'
        ? item.row_number
        : typeof item.row === 'number'
          ? item.row
          : idx + 1;

    return { rowNumber, inputs, recoveries, warnings: [...warnings] };
  });

  return {
    rows,
    modelVersions,
    rawPayload: payload,
  };
}

/**
 * Sends a CSV file (from upload or generated from typed inputs) under the
 * multipart form field named "file" to POST /api/v1/predictions/batch/csv.
 */
export async function submitBatchCsv(
  file: Blob,
  filename: string,
  fallbackInputs?: Record<string, string>[],
  signal?: AbortSignal
): Promise<BatchCsvPredictionResult> {
  const url = buildApiUrl('/api/v1/predictions/batch/csv');
  const formData = new FormData();
  formData.append('file', file, filename);

  let res: Response;
  try {
    res = await fetch(url, {
      method: 'POST',
      body: formData,
      signal,
    });
  } catch (err) {
    if ((err as Error)?.name === 'AbortError') throw err;
    throw {
      message: 'Network error while running predictions. Your inputs have been preserved — please retry.',
      fieldErrors: {},
      csvErrors: [],
      isNetworkError: true,
    } satisfies NormalizedApiError;
  }

  let payload: unknown = null;
  try {
    payload = await res.json();
  } catch {
    payload = null;
  }

  if (!res.ok) {
    throw normalizeApiError(
      res.status,
      payload,
      `Prediction request failed (HTTP ${res.status}).`
    );
  }

  const result = normalizeBatchCsvResponse(payload, fallbackInputs);
  if (!result.rows.length || result.rows.some((row) => TARGET_METALS.some((metal) => row.recoveries[metal] === null))) {
    throw normalizeApiError(res.status, null, 'The prediction API did not return all four metal estimates.');
  }
  return result;
}

export type TargetMetal = 'Li' | 'Co' | 'Ni' | 'Mn';

export const TARGET_METALS: readonly TargetMetal[] = ['Li', 'Co', 'Ni', 'Mn'] as const;

export const ACCEPTED_ACIDS = ['HCl', 'H2SO4', 'HNO3', 'Citric_acid'] as const;
export type AcceptedAcid = (typeof ACCEPTED_ACIDS)[number];

export const ACCEPTED_CHEMISTRIES = ['NMC', 'LCO', 'LFP'] as const;
export type AcceptedChemistry = (typeof ACCEPTED_CHEMISTRIES)[number];

export interface ChemistryInfo {
  code: AcceptedChemistry;
  abbreviation: string;
  fullName: string;
  formula: string;
  meaning: string;
}

export const FEED_CHEMISTRY_INFO: Record<AcceptedChemistry, ChemistryInfo> = {
  NMC: {
    code: 'NMC',
    abbreviation: 'Nickel Manganese Cobalt',
    fullName: 'Lithium Nickel Manganese Cobalt Oxide',
    formula: 'LiNiₓMnᵧCo_zO₂',
    meaning:
      'Layered oxide cathode containing lithium, nickel, manganese, and cobalt; common in EV battery packs.',
  },
  LCO: {
    code: 'LCO',
    abbreviation: 'Lithium Cobalt Oxide',
    fullName: 'Lithium Cobalt(III) Oxide',
    formula: 'LiCoO₂',
    meaning:
      'Cobalt-rich layered oxide cathode commonly used in laptops, phones, and portable electronics.',
  },
  LFP: {
    code: 'LFP',
    abbreviation: 'Lithium Iron Phosphate',
    fullName: 'Lithium Iron(II) Phosphate',
    formula: 'LiFePO₄',
    meaning:
      'Cobalt- and nickel-free olivine phosphate cathode known for high thermal stability and long cycle life.',
  },
};

export type FieldKey =
  | 'temperature_C'
  | 'reaction_time_min'
  | 'acid_concentration_mol_L'
  | 'acid_name'
  | 'h2o2_concentration_vol_pct'
  | 'solid_to_liquid_ratio_g_L'
  | 'battery_chemistry';

export type ParseStatus = 'found' | 'missing' | 'unclear';

export interface ParsedField<T extends string = string> {
  value: T;
  status: ParseStatus;
  note?: string;
}

export type ParsedConditions = {
  [K in FieldKey]: ParsedField;
};

export interface FieldDefinition {
  key: FieldKey;
  label: string;
  unit?: string;
  required: boolean;
  type: 'number' | 'select';
  options?: readonly string[];
  helperText: string;
}

export const FIELD_DEFINITIONS: readonly FieldDefinition[] = [
  {
    key: 'temperature_C',
    label: 'Temperature',
    unit: '°C',
    required: true,
    type: 'number',
    helperText: 'Leaching temperature in degrees Celsius.',
  },
  {
    key: 'reaction_time_min',
    label: 'Reaction time',
    unit: 'min',
    required: true,
    type: 'number',
    helperText: 'Duration in minutes (hours from text are converted automatically).',
  },
  {
    key: 'acid_concentration_mol_L',
    label: 'Acid concentration',
    unit: 'mol/L',
    required: true,
    type: 'number',
    helperText: 'Molar concentration of the leaching acid.',
  },
  {
    key: 'acid_name',
    label: 'Acid name',
    required: true,
    type: 'select',
    options: ACCEPTED_ACIDS,
    helperText: 'Accepted: HCl, H2SO4, HNO3, Citric_acid.',
  },
  {
    key: 'h2o2_concentration_vol_pct',
    label: 'Peroxide concentration',
    unit: 'vol%',
    required: false,
    type: 'number',
    helperText: 'Optional. Leave blank to use model default.',
  },
  {
    key: 'solid_to_liquid_ratio_g_L',
    label: 'Solid-to-liquid ratio',
    unit: 'g/L',
    required: false,
    type: 'number',
    helperText: 'Optional. Leave blank to use model default.',
  },
  {
    key: 'battery_chemistry',
    label: 'Feed chemistry',
    required: false,
    type: 'select',
    options: ACCEPTED_CHEMISTRIES,
    helperText: 'Optional (NMC, LCO, LFP). Leave blank to use model default.',
  },
] as const;

/**
 * Matches ErrorDetail in backend openapi.json.
 * TODO(openapi): Confirm whether batch/csv validation errors also emit explicit
 * `row` and `column` properties once POST /api/v1/predictions/batch/csv is
 * added to documentation/05-deployment/web-integration/openapi.json.
 */
export interface OpenApiErrorDetail {
  field?: string | null;
  issue: string;
  /** TODO(openapi): Optional row index if batch/csv error envelope adds it. */
  row?: number | null;
  /** TODO(openapi): Optional column name if batch/csv error envelope adds it. */
  column?: string | null;
}

/**
 * Matches ErrorResponse in backend openapi.json.
 */
export interface OpenApiErrorResponse {
  error: {
    code: string;
    message: string;
    details?: OpenApiErrorDetail[];
  };
  request_id?: string;
}

/**
 * Matches HTTPValidationError in backend openapi.json.
 */
export interface FastApiValidationErrorResponse {
  detail?: Array<{
    loc: Array<string | number>;
    msg: string;
    type: string;
  }>;
}

export interface ParsedCsvError {
  row?: number;
  column?: string;
  message: string;
}

export interface NormalizedApiError {
  status?: number;
  code?: string;
  message: string;
  requestId?: string;
  fieldErrors: Partial<Record<FieldKey, string>>;
  csvErrors: ParsedCsvError[];
  isNetworkError: boolean;
}

/**
 * Normalized prediction row rendered in the Prediction Lab results table.
 *
 * TODO(openapi): Confirm exact JSON response schema for POST /api/v1/predictions/batch/csv
 * once it is documented in documentation/05-deployment/web-integration/openapi.json.
 * Existing openapi.json documents BatchPredictionResponse for single-metal JSON batches
 * ({ metal, model_version, predictions: [{ prediction_id, predicted_recovery_pct, warnings }] }),
 * whereas batch/csv returns multi-metal recovery (Li, Co, Ni, Mn) per input row.
 */
export interface PredictionResultRow {
  rowNumber: number;
  inputs: Record<string, string>;
  recoveries: Record<TargetMetal, number | null>;
  warnings: string[];
}

export interface BatchCsvPredictionResult {
  rows: PredictionResultRow[];
  /**
   * TODO(openapi): Confirm whether model versions are returned as a map
   * ({ Li: "...", Co: "...", ... }) or per-row / array metadata in batch/csv.
   */
  modelVersions: Partial<Record<TargetMetal, string>> & Record<string, string>;
  rawPayload: unknown;
}

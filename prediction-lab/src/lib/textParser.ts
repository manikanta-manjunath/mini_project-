import {
  ACCEPTED_ACIDS,
  ACCEPTED_CHEMISTRIES,
  AcceptedAcid,
  AcceptedChemistry,
  FieldKey,
  ParsedConditions,
  ParsedField,
} from './types';

const SUBSCRIPT_MAP: Record<string, string> = {
  '₀': '0',
  '₁': '1',
  '₂': '2',
  '₃': '3',
  '₄': '4',
  '₅': '5',
  '₆': '6',
  '₇': '7',
  '₈': '8',
  '₉': '9',
};

export function normalizeUnicodeFormulas(input: string): string {
  return input.replace(/[₀-₉]/g, (ch) => SUBSCRIPT_MAP[ch] ?? ch);
}

function emptyField(status: 'missing' | 'unclear' = 'missing', note?: string): ParsedField {
  return { value: '', status, note };
}

export function createEmptyParsedConditions(): ParsedConditions {
  return {
    temperature_C: emptyField('missing'),
    reaction_time_min: emptyField('missing'),
    acid_concentration_mol_L: emptyField('missing'),
    acid_name: emptyField('missing'),
    h2o2_concentration_vol_pct: emptyField('missing'),
    solid_to_liquid_ratio_g_L: emptyField('missing'),
    battery_chemistry: emptyField('missing'),
  };
}

function formatNumber(n: number): string {
  if (!Number.isFinite(n)) return '';
  const rounded = Math.round(n * 10000) / 10000;
  return String(rounded);
}

interface AcidMatch {
  canonical?: AcceptedAcid;
  raw: string;
}

function detectAcids(normalized: string): {
  accepted: AcceptedAcid[];
  unrecognized: string[];
} {
  const acceptedSet = new Set<AcceptedAcid>();
  const unrecognized: string[] = [];

  const synonymPatterns: Array<{ pattern: RegExp; acid: AcceptedAcid }> = [
    { pattern: /\b(?:hydrochloric\s+acid|hcl)\b/gi, acid: 'HCl' },
    { pattern: /\b(?:sulph?uric\s+acid|h2so4)\b/gi, acid: 'H2SO4' },
    { pattern: /\b(?:nitric\s+acid|hno3)\b/gi, acid: 'HNO3' },
    { pattern: /\b(?:citric[\s_]+acid|c6h8o7)\b/gi, acid: 'Citric_acid' },
  ];

  for (const { pattern, acid } of synonymPatterns) {
    if (pattern.test(normalized)) {
      acceptedSet.add(acid);
    }
  }

  // Detect other named organic/mineral acids so we mark "unclear" instead of ignoring silently
  const unsupportedAcidRegex =
    /\b(acetic|oxalic|phosphoric|formic|tartaric|malic|lactic|ascorbic|succinic|hydrofluoric|hf)\s+acid\b/gi;
  let match: RegExpExecArray | null;
  while ((match = unsupportedAcidRegex.exec(normalized)) !== null) {
    unrecognized.push(match[0]);
  }

  return {
    accepted: Array.from(acceptedSet),
    unrecognized,
  };
}

/**
 * Strip chemical formulas before scanning for numeric quantities so digits inside
 * H2SO4, HNO3, H2O2, C6H8O7, or NMC811 are never mistaken for measurements.
 */
function maskChemicalFormulas(text: string): string {
  return text
    .replace(/\bH2SO4\b/gi, ' __ACID_H2SO4__ ')
    .replace(/\bHNO3\b/gi, ' __ACID_HNO3__ ')
    .replace(/\bC6H8O7\b/gi, ' __ACID_CITRIC__ ')
    .replace(/\bH2O2\b/gi, ' __PEROXIDE__ ')
    .replace(/\bNMC\d{3}\b/gi, ' __CHEM_VARIANT__ ');
}

function uniqueNumericMatches(values: number[]): number[] {
  const seen = new Set<string>();
  const out: number[] = [];
  for (const v of values) {
    const key = formatNumber(v);
    if (key && !seen.has(key)) {
      seen.add(key);
      out.push(v);
    }
  }
  return out;
}

function parseTemperature(masked: string): ParsedField {
  // Check for unsupported temperature units first
  const unsupportedTemp = masked.match(/(-?\d+(?:\.\d+)?)\s*(?:°?\s*F\b|K\b|kelvin|fahrenheit)/i);
  if (unsupportedTemp) {
    return emptyField(
      'unclear',
      `Detected "${unsupportedTemp[0]}" — please enter temperature in °C.`
    );
  }

  const values: number[] = [];
  const patterns = [
    // "80 °C", "80°C", "80 C", "80 deg C", "80°"
    /(-?\d+(?:\.\d+)?)(?!\d)\s*(?:°\s*C|deg(?:rees?)?\s*C|°|(?<![a-zA-Z])C\b)/gi,
  ];

  for (const re of patterns) {
    let m: RegExpExecArray | null;
    while ((m = re.exec(masked)) !== null) {
      const n = Number(m[1]);
      if (Number.isFinite(n)) values.push(n);
    }
  }

  // Unitless keyword fallback only when no explicit °C unit was found
  if (values.length === 0) {
    const kw = /\b(?:temperature|temp)\s*(?:[:=]|of|is)?\s*(-?\d+(?:\.\d+)?)(?!\d|\s*(?:min|minutes?|hrs?|hours?|h\b|m\b|mol|vol%|%|g\/L))/gi;
    let m: RegExpExecArray | null;
    while ((m = kw.exec(masked)) !== null) {
      const n = Number(m[1]);
      if (Number.isFinite(n)) values.push(n);
    }
  }

  const unique = uniqueNumericMatches(values);
  if (unique.length === 0) return emptyField('missing');
  if (unique.length > 1) {
    return emptyField(
      'unclear',
      `Multiple temperatures found (${unique.map(formatNumber).join(', ')} °C). Please confirm one.`
    );
  }
  return { value: formatNumber(unique[0]), status: 'found' };
}

function parseReactionTime(masked: string): ParsedField {
  const unsupportedTime = masked.match(/(\d+(?:\.\d+)?)\s*(?:sec(?:onds?)?|s\b|days?)/i);

  const values: number[] = [];
  // Minutes: "60 min", "60 mins", "60 minutes"
  const minRegex = /(\d+(?:\.\d+)?)(?!\d)\s*(?:minutes?|mins?\.?|min\b)/gi;
  let m: RegExpExecArray | null;
  while ((m = minRegex.exec(masked)) !== null) {
    const n = Number(m[1]);
    if (Number.isFinite(n)) values.push(n);
  }

  // Hours: "1 h", "1.5 hr", "2 hours" -> convert to minutes
  const hrRegex = /(\d+(?:\.\d+)?)(?!\d)\s*(?:hours?|hrs?\.?|h\b)/gi;
  while ((m = hrRegex.exec(masked)) !== null) {
    const n = Number(m[1]);
    if (Number.isFinite(n)) values.push(n * 60);
  }

  // Unitless keyword fallback only when no explicit time unit was found
  if (values.length === 0) {
    const keywordRegex =
      /\b(?:reaction\s*time|time|duration)\s*(?:[:=]|of|is)?\s*(\d+(?:\.\d+)?)(?!\d|\s*(?:°|C\b|mol|M\b|vol%|%|g\/L|hours?|hrs?|h\b|min|minutes?|mins?))/gi;
    while ((m = keywordRegex.exec(masked)) !== null) {
      const n = Number(m[1]);
      if (Number.isFinite(n)) values.push(n);
    }
  }

  const unique = uniqueNumericMatches(values);
  if (unique.length === 0) {
    if (unsupportedTime) {
      return emptyField(
        'unclear',
        `Detected "${unsupportedTime[0]}" — please enter reaction time in minutes.`
      );
    }
    return emptyField('missing');
  }
  if (unique.length > 1) {
    return emptyField(
      'unclear',
      `Multiple reaction times found (${unique.map(formatNumber).join(', ')} min). Please confirm one.`
    );
  }
  return { value: formatNumber(unique[0]), status: 'found' };
}

function parseAcidConcentration(masked: string): ParsedField {
  const values: number[] = [];
  // "2 mol/L", "2 mol L-1", "2 M", "2M" (case-sensitive M to avoid "60 m" or "min")
  const unitRegex = /(\d+(?:\.\d+)?)(?!\d)\s*(?:mol\s*\/\s*[lL]|mol\s*[lL](?:\^-?1|-1)|M\b)/g;
  let m: RegExpExecArray | null;
  while ((m = unitRegex.exec(masked)) !== null) {
    const n = Number(m[1]);
    if (Number.isFinite(n)) values.push(n);
  }

  // Unitless keyword fallback only when no explicit M / mol/L unit was found
  if (values.length === 0) {
    const keywordRegex =
      /\b(?:acid\s*concentration|concentration)\s*(?:[:=]|of|is)?\s*(\d+(?:\.\d+)?)(?!\d|\s*(?:°|C\b|min|minutes?|h\b|hours?|vol%|%|g\/L|mol|M\b))/gi;
    while ((m = keywordRegex.exec(masked)) !== null) {
      const n = Number(m[1]);
      if (Number.isFinite(n)) values.push(n);
    }
  }

  const unique = uniqueNumericMatches(values);
  if (unique.length === 0) return emptyField('missing');
  if (unique.length > 1) {
    return emptyField(
      'unclear',
      `Multiple acid concentrations found (${unique.map(formatNumber).join(', ')} mol/L). Please confirm one.`
    );
  }
  return { value: formatNumber(unique[0]), status: 'found' };
}

function parseAcidName(normalized: string): ParsedField {
  const { accepted, unrecognized } = detectAcids(normalized);
  if (accepted.length === 1 && unrecognized.length === 0) {
    return { value: accepted[0], status: 'found' };
  }
  if (accepted.length > 1) {
    return emptyField(
      'unclear',
      `Multiple acids detected (${accepted.join(', ')}). Select one.`
    );
  }
  if (unrecognized.length > 0) {
    return emptyField(
      'unclear',
      `Detected "${unrecognized[0]}". Accepted acids: ${ACCEPTED_ACIDS.join(', ')}.`
    );
  }
  return emptyField('missing');
}

function parsePeroxideConcentration(masked: string): ParsedField {
  const values: number[] = [];
  const patterns = [
    // "peroxide 2 vol%", "H2O2 2%", "H2O2 concentration 1.5 vol%"
    /(?:peroxide(?:\s+concentration)?|__PEROXIDE__)\s*(?:[:=]|of|is)?\s*(\d+(?:\.\d+)?)\s*(?:vol\s*%|v\/v\s*%|%)?/gi,
    // "2 vol% H2O2", "2 vol% peroxide", "2 vol%"
    /(\d+(?:\.\d+)?)\s*(?:vol\s*%|v\/v\s*%)(?:\s*(?:of\s*)?(?:peroxide|__PEROXIDE__))?/gi,
    // "2% H2O2", "2% peroxide"
    /(\d+(?:\.\d+)?)\s*%\s*(?:of\s*)?(?:peroxide|__PEROXIDE__)/gi,
  ];

  for (const re of patterns) {
    let m: RegExpExecArray | null;
    while ((m = re.exec(masked)) !== null) {
      const n = Number(m[1]);
      if (Number.isFinite(n)) values.push(n);
    }
  }

  const unique = uniqueNumericMatches(values);
  if (unique.length === 0) return emptyField('missing');
  if (unique.length > 1) {
    return emptyField(
      'unclear',
      `Multiple peroxide values found (${unique.map(formatNumber).join(', ')} vol%). Please confirm one.`
    );
  }
  return { value: formatNumber(unique[0]), status: 'found' };
}

function parseSolidToLiquidRatio(masked: string): ParsedField {
  const values: number[] = [];
  const unitRegex = /(\d+(?:\.\d+)?)(?!\d)\s*g\s*\/\s*[lL]\b/g;
  let m: RegExpExecArray | null;
  while ((m = unitRegex.exec(masked)) !== null) {
    const n = Number(m[1]);
    if (Number.isFinite(n)) values.push(n);
  }

  if (values.length === 0) {
    const keywordRegex =
      /\b(?:solid[-\s]*to[-\s]*liquid(?:\s*ratio)?|s\s*\/\s*l(?:\s*ratio)?)\s*(?:[:=]|of|is)?\s*(\d+(?:\.\d+)?)(?!\d|\s*(?:°|C\b|min|h\b|mol|M\b|vol%|%))/gi;
    while ((m = keywordRegex.exec(masked)) !== null) {
      const n = Number(m[1]);
      if (Number.isFinite(n)) values.push(n);
    }
  }

  const unique = uniqueNumericMatches(values);
  if (unique.length === 0) return emptyField('missing');
  if (unique.length > 1) {
    return emptyField(
      'unclear',
      `Multiple solid-to-liquid ratios found (${unique.map(formatNumber).join(', ')} g/L). Please confirm one.`
    );
  }
  return { value: formatNumber(unique[0]), status: 'found' };
}

function parseFeedChemistry(normalized: string): ParsedField {
  const found = new Set<AcceptedChemistry>();
  for (const chem of ACCEPTED_CHEMISTRIES) {
    const re = new RegExp(`\\b${chem}\\b`, 'i');
    if (re.test(normalized)) found.add(chem);
  }

  const variants = normalized.match(/\b(NMC\d{3}|NCA|LMO)\b/gi) ?? [];

  if (found.size === 1 && variants.length === 0) {
    return { value: Array.from(found)[0], status: 'found' };
  }
  if (found.size > 1) {
    return emptyField(
      'unclear',
      `Multiple feed chemistries detected (${Array.from(found).join(', ')}). Select one.`
    );
  }
  if (variants.length > 0) {
    return emptyField(
      'unclear',
      `Detected "${variants[0]}". Confirm whether to map to NMC, LCO, or LFP (or leave blank).`
    );
  }
  return emptyField('missing');
}

export function parseLeachingText(rawText: string): ParsedConditions {
  const trimmed = rawText.trim();
  if (!trimmed) {
    return createEmptyParsedConditions();
  }

  const normalized = normalizeUnicodeFormulas(trimmed);
  const masked = maskChemicalFormulas(normalized);

  return {
    temperature_C: parseTemperature(masked),
    reaction_time_min: parseReactionTime(masked),
    acid_concentration_mol_L: parseAcidConcentration(masked),
    acid_name: parseAcidName(normalized),
    h2o2_concentration_vol_pct: parsePeroxideConcentration(masked),
    solid_to_liquid_ratio_g_L: parseSolidToLiquidRatio(masked),
    battery_chemistry: parseFeedChemistry(normalized),
  };
}

export function hasAnyUnclearField(parsed: ParsedConditions): boolean {
  return (Object.keys(parsed) as FieldKey[]).some((key) => parsed[key].status === 'unclear');
}

import test from 'node:test';
import assert from 'node:assert/strict';
import { parseLeachingText } from '../src/lib/textParser';
import {
  buildOneRowCsvFromTemplate,
  buildResultsCsv,
  parseCsvHeaderLine,
  parseCsvText,
} from '../src/lib/csv';
import { getApiBaseUrl, normalizeApiError, normalizeBatchCsvResponse } from '../src/lib/api';
import { ACCEPTED_CHEMISTRIES, FEED_CHEMISTRY_INFO } from '../src/lib/types';

test('FEED_CHEMISTRY_INFO defines abbreviations and meanings for NMC, LCO, and LFP', () => {
  for (const code of ACCEPTED_CHEMISTRIES) {
    const info = FEED_CHEMISTRY_INFO[code];
    assert.equal(info.code, code);
    assert.ok(info.abbreviation.length > 0);
    assert.ok(info.fullName.length > 0);
    assert.ok(info.formula.length > 0);
    assert.ok(info.meaning.length > 0);
  }
});

test('uses the local backend by default and accepts a configured API URL', () => {
  const original = process.env.NEXT_PUBLIC_API_BASE_URL;
  try {
    delete process.env.NEXT_PUBLIC_API_BASE_URL;
    assert.equal(getApiBaseUrl(), 'http://127.0.0.1:8000');
    process.env.NEXT_PUBLIC_API_BASE_URL = ' https://api.example.com/ ';
    assert.equal(getApiBaseUrl(), 'https://api.example.com');
  } finally {
    if (original === undefined) delete process.env.NEXT_PUBLIC_API_BASE_URL;
    else process.env.NEXT_PUBLIC_API_BASE_URL = original;
  }
});

test('parseLeachingText parses example and forgiving variants', () => {
  const ex = parseLeachingText(
    'Temperature 80 °C, reaction time 60 min, acid concentration 2 mol/L, acid HCl.'
  );
  assert.equal(ex.temperature_C.value, '80');
  assert.equal(ex.temperature_C.status, 'found');
  assert.equal(ex.reaction_time_min.value, '60');
  assert.equal(ex.reaction_time_min.status, 'found');
  assert.equal(ex.acid_concentration_mol_L.value, '2');
  assert.equal(ex.acid_concentration_mol_L.status, 'found');
  assert.equal(ex.acid_name.value, 'HCl');
  assert.equal(ex.acid_name.status, 'found');
  assert.equal(ex.h2o2_concentration_vol_pct.status, 'missing');

  const alt = parseLeachingText('80C, 1 h, 2 M H₂SO₄, 1.5 vol% H2O2, 50 g/L, NMC');
  assert.equal(alt.temperature_C.value, '80');
  assert.equal(alt.reaction_time_min.value, '60');
  assert.equal(alt.acid_concentration_mol_L.value, '2');
  assert.equal(alt.acid_name.value, 'H2SO4');
  assert.equal(alt.h2o2_concentration_vol_pct.value, '1.5');
  assert.equal(alt.solid_to_liquid_ratio_g_L.value, '50');
  assert.equal(alt.battery_chemistry.value, 'NMC');

  const synonyms = parseLeachingText('60 minutes, citric acid, 1.5 hours? no just 90 min, hydrochloric acid');
  assert.equal(synonyms.acid_name.status, 'unclear');
});

test('parseLeachingText marks unclear instead of silently guessing', () => {
  const multiTemp = parseLeachingText('80 °C or 90 °C, 60 min, 2 M, HCl');
  assert.equal(multiTemp.temperature_C.status, 'unclear');
  assert.equal(multiTemp.temperature_C.value, '');

  const unknownAcid = parseLeachingText('80C, 60 min, 2 M, acetic acid');
  assert.equal(unknownAcid.acid_name.status, 'unclear');

  const variantChem = parseLeachingText('80C, 60 min, 2 M, HCl, NMC811');
  assert.equal(variantChem.battery_chemistry.status, 'unclear');
});

test('runtime template headers drive one-row CSV serialization with blank optionals', () => {
  const templateCsv =
    'acid_name,Temperature (°C),reaction_time_min,acid_concentration_mol_L,peroxide_concentration_vol_pct,solid_to_liquid_ratio_g_L,feed_chemistry\n' +
    'HCl,80,60,2,,,\n';
  const headers = parseCsvHeaderLine(templateCsv);
  assert.equal(headers.length, 7);

  const parsed = parseLeachingText(
    'Temperature 80 °C, reaction time 60 min, acid concentration 2 mol/L, acid citric acid.'
  );
  const oneRow = buildOneRowCsvFromTemplate(headers, parsed);
  const doc = parseCsvText(oneRow);
  assert.deepEqual(doc.headers, headers);
  assert.deepEqual(doc.rows[0], ['Citric_acid', '80', '60', '2', '', '', '']);
});

test('normalizeApiError extracts row, column, and field errors', () => {
  const err = normalizeApiError(422, {
    error: {
      code: 'VALIDATION_ERROR',
      message: 'Validation failed',
      details: [
        { field: 'items[1].temperature_C', issue: 'Must be between 20 and 100 °C.' },
        { field: 'rows[4].acid_name', issue: 'Choose a supported acid.' },
        { field: 'rows[5]', issue: 'Expected seven columns.' },
      ],
    },
    request_id: 'req-123',
  });
  assert.equal(err.fieldErrors.temperature_C, 'Must be between 20 and 100 °C.');
  assert.equal(err.csvErrors[0].row, 2);
  assert.equal(err.csvErrors[0].column, 'temperature_C');
  assert.equal(err.csvErrors[1].row, 4);
  assert.equal(err.csvErrors[1].column, 'acid_name');
  assert.equal(err.csvErrors[2].row, 5);
  assert.equal(err.csvErrors[2].column, undefined);
  assert.equal(err.requestId, 'req-123');
});

test('normalizeBatchCsvResponse & buildResultsCsv handle multi-metal output', () => {
  const normalized = normalizeBatchCsvResponse({
    model_versions: { Li: 'krr-li-v1', Co: 'krr-co-v1', Ni: 'krr-ni-v1', Mn: 'krr-mn-v1' },
    rows: [
      {
        row_number: 2,
        predictions: {
          Li: { prediction_id: 'li-prediction', predicted_recovery_pct: 88.2, warnings: ['Reference model'] },
          Co: { prediction_id: 'co-prediction', predicted_recovery_pct: 76.4, warnings: ['Reference model'] },
          Ni: { prediction_id: 'ni-prediction', predicted_recovery_pct: 79.1, warnings: [] },
          Mn: { prediction_id: 'mn-prediction', predicted_recovery_pct: 74.5, warnings: [] },
        },
      },
    ],
  }, [{ temperature_C: '80', acid_name: 'HCl' }]);
  assert.equal(normalized.rows.length, 1);
  assert.equal(normalized.rows[0].rowNumber, 2);
  assert.equal(normalized.rows[0].recoveries.Li, 88.2);
  assert.deepEqual(normalized.rows[0].warnings, ['Reference model']);
  const csvOut = buildResultsCsv(normalized.rows, normalized.modelVersions);
  assert.match(csvOut, /Li_predicted_recovery_pct/);
  assert.match(csvOut, /krr-li-v1/);
  assert.match(csvOut, /88\.20/);
});

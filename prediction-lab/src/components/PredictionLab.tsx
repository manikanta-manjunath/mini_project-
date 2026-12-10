'use client';

import React, { useCallback, useEffect, useId, useRef, useState } from 'react';
import {
  fetchCsvTemplate,
  submitBatchCsv,
} from '@/lib/api';
import {
  buildOneRowCsvFromTemplate,
  buildResultsCsv,
  MAX_CSV_FILE_BYTES,
  MAX_CSV_ROWS,
  parseCsvText,
} from '@/lib/csv';
import {
  createEmptyParsedConditions,
  parseLeachingText,
} from '@/lib/textParser';
import {
  ACCEPTED_ACIDS,
  AcceptedChemistry,
  BatchCsvPredictionResult,
  FEED_CHEMISTRY_INFO,
  FIELD_DEFINITIONS,
  FieldKey,
  NormalizedApiError,
  ParsedConditions,
} from '@/lib/types';
import { ChemistryGuide } from './ChemistryGuide';
import { ResultsTable } from './ResultsTable';

type InputMode = 'text' | 'csv';

interface CsvPreviewState {
  file: File;
  headers: string[];
  totalRows: number;
  previewRows: string[][];
  inputRecords: Record<string, string>[];
}

const EXAMPLE_TEXT =
  'Temperature 80 °C, reaction time 60 min, acid concentration 2 mol/L, acid HCl.';

const FIELD_GROUPS = [
  {
    label: 'Required inputs',
    className: 'lab-required-fields',
    fields: FIELD_DEFINITIONS.filter((field) => field.required),
  },
  {
    label: 'Optional inputs',
    hint: 'Blank fields use model defaults',
    className: 'lab-optional-fields',
    fields: FIELD_DEFINITIONS.filter((field) => !field.required),
  },
];

function triggerBlobDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function PredictionLab() {
  const headingId = useId();
  const statusRegionId = useId();
  const basePath = process.env.NEXT_PUBLIC_BASE_PATH || '';

  const [mode, setMode] = useState<InputMode>('text');

  // Typed mode state
  const [rawText, setRawText] = useState('');
  const [parsedFields, setParsedFields] = useState<ParsedConditions>(
    () => createEmptyParsedConditions()
  );
  const [fieldErrors, setFieldErrors] = useState<Partial<Record<FieldKey, string>>>({});

  // CSV upload mode state
  const [csvState, setCsvState] = useState<CsvPreviewState | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [csvClientError, setCsvClientError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  // Runtime template headers from GET /api/v1/predictions/batch/csv-template
  const [templateHeaders, setTemplateHeaders] = useState<string[] | null>(null);
  const [templateLoading, setTemplateLoading] = useState(false);
  const [templateError, setTemplateError] = useState<string | null>(null);

  // Submission & results state
  const [isRunning, setIsRunning] = useState(false);
  const [apiError, setApiError] = useState<NormalizedApiError | null>(null);
  const [results, setResults] = useState<BatchCsvPredictionResult | null>(null);
  const [announcement, setAnnouncement] = useState('');
  const [theme, setTheme] = useState<'light' | 'dark'>('light');

  useEffect(() => {
    const current = document.documentElement.getAttribute('data-theme');
    if (current === 'dark' || current === 'light') {
      setTheme(current);
    }

    const isEmbedded = window.location.search.includes('embed=1');
    if (!isEmbedded) return;

    const postHeight = () => {
      const h = document.documentElement.scrollHeight;
      window.parent.postMessage({ type: 'lithio-lab-height', height: h }, '*');
    };

    postHeight();
    const ro = new ResizeObserver(postHeight);
    ro.observe(document.body);

    const onMessage = (event: MessageEvent) => {
      const data = event.data as { type?: string; theme?: string } | null;
      if (data?.type === 'lithio-theme' && (data.theme === 'dark' || data.theme === 'light')) {
        setTheme(data.theme);
        document.documentElement.setAttribute('data-theme', data.theme);
        document.documentElement.style.colorScheme = data.theme;
      }
    };
    window.addEventListener('message', onMessage);

    return () => {
      ro.disconnect();
      window.removeEventListener('message', onMessage);
    };
  }, []);

  const toggleTheme = () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
    document.documentElement.setAttribute('data-theme', next);
    document.documentElement.style.colorScheme = next;
    try {
      window.localStorage.setItem('site-theme', next);
    } catch {
      // ignore storage failure
    }
  };

  const submitControllerRef = useRef<AbortController | null>(null);
  const fieldRefs = useRef<Partial<Record<FieldKey, HTMLInputElement | HTMLSelectElement | null>>>(
    {}
  );

  // Preload template headers on mount so exact CSV column headers are ready at runtime
  useEffect(() => {
    const controller = new AbortController();
    fetchCsvTemplate(controller.signal)
      .then((tpl) => {
        setTemplateHeaders(tpl.headers);
        setTemplateError(null);
      })
      .catch((err) => {
        if ((err as Error)?.name === 'AbortError') return;
        const normalized = err as NormalizedApiError;
        setTemplateError(normalized.message || 'Unable to load CSV template headers.');
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    return () => {
      submitControllerRef.current?.abort();
    };
  }, []);

  const clearSubmissionFeedback = useCallback(() => {
    setApiError(null);
    setFieldErrors({});
  }, []);

  // Selecting one input clears the other
  const switchMode = useCallback(
    (nextMode: InputMode) => {
      if (nextMode === mode) return;
      submitControllerRef.current?.abort();
      submitControllerRef.current = null;
      setIsRunning(false);
      setApiError(null);
      setFieldErrors({});
      setCsvClientError(null);
      setResults(null);

      if (nextMode === 'csv') {
        setRawText('');
        setParsedFields(createEmptyParsedConditions());
      } else {
        setCsvState(null);
        if (fileInputRef.current) fileInputRef.current.value = '';
      }

      setMode(nextMode);
      setAnnouncement(
        nextMode === 'text'
          ? 'Switched to typed leaching conditions. Uploaded CSV cleared.'
          : 'Switched to CSV upload. Typed conditions cleared.'
      );
    },
    [mode]
  );

  const handleModeKeyDown = (event: React.KeyboardEvent<HTMLButtonElement>, current: InputMode) => {
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight' || event.key === 'Home' || event.key === 'End') {
      event.preventDefault();
      const target: InputMode =
        event.key === 'Home'
          ? 'text'
          : event.key === 'End'
            ? 'csv'
            : current === 'text'
              ? 'csv'
              : 'text';
      switchMode(target);
      const nextTabId = target === 'text' ? 'tab-mode-text' : 'tab-mode-csv';
      document.getElementById(nextTabId)?.focus();
    }
  };

  const applyTextParse = useCallback((textValue: string) => {
    const parsed = parseLeachingText(textValue);
    setParsedFields(parsed);
    setFieldErrors({});
    setApiError(null);
    return parsed;
  }, []);

  const handleTextChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const val = e.target.value;
    setRawText(val);
    applyTextParse(val);
  };

  const handleUseExample = () => {
    setRawText(EXAMPLE_TEXT);
    const parsed = applyTextParse(EXAMPLE_TEXT);
    const foundCount = Object.values(parsed).filter((f) => f.status === 'found').length;
    setAnnouncement(`Example conditions loaded and parsed (${foundCount} fields found).`);
  };

  const handleFieldChange = (key: FieldKey, value: string) => {
    setParsedFields((prev) => ({
      ...prev,
      [key]: {
        value,
        status: value.trim() === '' ? 'missing' : 'found',
      },
    }));
    setFieldErrors((prev) => {
      if (!prev[key]) return prev;
      const next = { ...prev };
      delete next[key];
      return next;
    });
    setApiError(null);
  };

  const handleDownloadTemplate = async () => {
    setTemplateLoading(true);
    setTemplateError(null);
    setAnnouncement('Downloading CSV template.');
    try {
      const tpl = await fetchCsvTemplate();
      setTemplateHeaders(tpl.headers);
      const blob = new Blob([tpl.rawCsv], { type: 'text/csv;charset=utf-8' });
      triggerBlobDownload(blob, tpl.filename);
      setAnnouncement(
        `CSV template downloaded with ${tpl.headers.length} columns.`
      );
    } catch (err) {
      const normalized = err as NormalizedApiError;
      setTemplateError(normalized.message);
      setAnnouncement(`Template download failed: ${normalized.message}`);
    } finally {
      setTemplateLoading(false);
    }
  };

  const processCsvFile = async (file: File) => {
    setCsvClientError(null);
    setApiError(null);
    setResults(null);

    if (!file.name.toLowerCase().endsWith('.csv')) {
      const msg = 'Only .csv files are accepted. Please select a CSV file.';
      setCsvClientError(msg);
      setCsvState(null);
      setAnnouncement(msg);
      return;
    }

    if (file.size === 0) {
      const msg = 'The selected CSV file is empty.';
      setCsvClientError(msg);
      setCsvState(null);
      setAnnouncement(msg);
      return;
    }

    if (file.size > MAX_CSV_FILE_BYTES) {
      const msg = `File exceeds the ${formatFileSize(MAX_CSV_FILE_BYTES)} limit (${formatFileSize(file.size)}).`;
      setCsvClientError(msg);
      setCsvState(null);
      setAnnouncement(msg);
      return;
    }

    try {
      const content = await file.text();
      const parsed = parseCsvText(content);

      if (parsed.headers.length === 0) {
        const msg = 'CSV file has no header row.';
        setCsvClientError(msg);
        setCsvState(null);
        setAnnouncement(msg);
        return;
      }

      if (parsed.rows.length < 1) {
        const msg = 'CSV file contains headers only and no data rows (1 to 100 rows required).';
        setCsvClientError(msg);
        setCsvState(null);
        setAnnouncement(msg);
        return;
      }

      if (parsed.rows.length > MAX_CSV_ROWS) {
        const msg = `CSV contains ${parsed.rows.length} rows. Maximum allowed per batch is ${MAX_CSV_ROWS} rows.`;
        setCsvClientError(msg);
        setCsvState(null);
        setAnnouncement(msg);
        return;
      }

      const inputRecords = parsed.rows.map((row) => {
        const obj: Record<string, string> = {};
        parsed.headers.forEach((header, idx) => {
          obj[header] = row[idx] ?? '';
        });
        return obj;
      });

      setCsvState({
        file,
        headers: parsed.headers,
        totalRows: parsed.rows.length,
        previewRows: parsed.rows.slice(0, 5),
        inputRecords,
      });
      setAnnouncement(
        `Loaded ${file.name} with ${parsed.rows.length} ${parsed.rows.length === 1 ? 'row' : 'rows'}.`
      );
    } catch {
      const msg = 'Unable to read the CSV file. Verify it is UTF-8 encoded text.';
      setCsvClientError(msg);
      setCsvState(null);
      setAnnouncement(msg);
    }
  };

  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) void processCsvFile(file);
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) void processCsvFile(file);
  };

  const validateTypedFieldsClientSide = (): Partial<Record<FieldKey, string>> => {
    const errors: Partial<Record<FieldKey, string>> = {};

    for (const def of FIELD_DEFINITIONS) {
      const field = parsedFields[def.key];
      const raw = field.value.trim();

      if (field.status === 'unclear' && !raw) {
        errors[def.key] = field.note || `Please clarify ${def.label.toLowerCase()}.`;
        continue;
      }

      if (def.required && !raw) {
        errors[def.key] = `${def.label} is required.`;
        continue;
      }

      if (raw && def.type === 'number') {
        const n = Number(raw);
        if (!Number.isFinite(n)) {
          errors[def.key] = `${def.label} must be a valid number.`;
        }
      }

      if (def.key === 'acid_name' && raw) {
        if (!(ACCEPTED_ACIDS as readonly string[]).includes(raw)) {
          errors[def.key] = `Acid must be one of: ${ACCEPTED_ACIDS.join(', ')}.`;
        }
      }
    }

    return errors;
  };

  const focusFirstInvalidField = (errors: Partial<Record<FieldKey, string>>) => {
    for (const def of FIELD_DEFINITIONS) {
      if (errors[def.key]) {
        fieldRefs.current[def.key]?.focus();
        break;
      }
    }
  };

  const runPredictions = async () => {
    if (submitControllerRef.current) return;
    clearSubmissionFeedback();
    setResults(null);

    if (mode === 'text') {
      const clientErrors = validateTypedFieldsClientSide();
      if (Object.keys(clientErrors).length > 0) {
        setFieldErrors(clientErrors);
        const firstMsg = Object.values(clientErrors)[0] ?? 'Please check the highlighted fields.';
        setAnnouncement(`Validation error: ${firstMsg}`);
        focusFirstInvalidField(clientErrors);
        return;
      }
    } else {
      if (!csvState) {
        const msg = 'Upload a .csv file (1 to 100 rows) before running predictions.';
        setCsvClientError(msg);
        setAnnouncement(msg);
        fileInputRef.current?.focus();
        return;
      }
    }

    const controller = new AbortController();
    submitControllerRef.current = controller;

    setIsRunning(true);
    setAnnouncement('Running predictions. Please wait.');

    try {
      let uploadBlob: Blob;
      let uploadFilename: string;
      let fallbackInputs: Record<string, string>[];

      if (mode === 'text') {
        // Ensure we have exact column headers read from GET /api/v1/predictions/batch/csv-template
        let headers = templateHeaders;
        if (!headers || headers.length === 0) {
          const tpl = await fetchCsvTemplate(controller.signal);
          if (controller.signal.aborted) return;
          headers = tpl.headers;
          setTemplateHeaders(headers);
          setTemplateError(null);
        }

        const oneRowCsv = buildOneRowCsvFromTemplate(headers, parsedFields);
        const parsedPreview = parseCsvText(oneRowCsv);
        const record: Record<string, string> = {};
        parsedPreview.headers.forEach((h, i) => {
          record[h] = parsedPreview.rows[0]?.[i] ?? '';
        });

        fallbackInputs = [record];
        uploadBlob = new Blob([oneRowCsv], { type: 'text/csv;charset=utf-8' });
        uploadFilename = 'leaching_condition.csv';
      } else {
        if (!csvState) return;
        uploadBlob = csvState.file;
        uploadFilename = csvState.file.name;
        fallbackInputs = csvState.inputRecords;
      }

      const response = await submitBatchCsv(
        uploadBlob,
        uploadFilename,
        fallbackInputs,
        controller.signal
      );
      if (controller.signal.aborted) return;
      setResults(response);
      setAnnouncement(
        `Predictions complete for ${response.rows.length} ${
          response.rows.length === 1 ? 'row' : 'rows'
        }.`
      );
    } catch (err) {
      if (controller.signal.aborted || (err as Error)?.name === 'AbortError') return;
      const normalized = err as NormalizedApiError;
      setApiError(normalized);

      if (mode === 'text' && Object.keys(normalized.fieldErrors).length > 0) {
        setFieldErrors(normalized.fieldErrors);
        focusFirstInvalidField(normalized.fieldErrors);
      }

      setAnnouncement(`Prediction error: ${normalized.message}`);
    } finally {
      if (submitControllerRef.current === controller) {
        submitControllerRef.current = null;
        setIsRunning(false);
      }
    }
  };

  const handleFormSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    void runPredictions();
  };

  const handleDownloadResults = () => {
    if (!results) return;
    const csvText = buildResultsCsv(results.rows, results.modelVersions);
    const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8' });
    const stamp = new Date().toISOString().slice(0, 10);
    triggerBlobDownload(blob, `lithio-predictions-${stamp}.csv`);
    setAnnouncement('Results CSV downloaded.');
  };

  return (
    <div className="lab-shell">
      <header className="lab-header">
        <div className="lab-frame lab-nav-row">
          {/* eslint-disable-next-line @next/next/no-html-link-for-pages -- The LITHIO landing page is outside the lab's Next.js base path. */}
          <a href="/" className="lab-wordmark" aria-label="LITHIO home">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={basePath + '/icons/lithio-mark.png'} alt="" width={28} height={28} />
            <span>LITHIO</span>
          </a>
          <button
            type="button"
            onClick={toggleTheme}
            aria-pressed={theme === 'dark'}
            aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            className="lab-button lab-theme-button"
          >
            {theme === 'dark' ? 'Light mode' : 'Dark mode'}
          </button>
        </div>
      </header>

      <main className="lab-frame lab-main">
        <div className="lab-intro">
          <div>
            <h1 id={headingId}>Prediction Lab</h1>
            <p>Estimate lithium, cobalt, nickel, and manganese recovery from battery leaching conditions</p>
          </div>
          <button
            type="button"
            onClick={handleDownloadTemplate}
            disabled={templateLoading}
            className="lab-button"
          >
            {templateLoading ? 'Downloading template…' : 'Download CSV template'}
          </button>
        </div>

        <div id={statusRegionId} aria-live="polite" className="visually-hidden">
          {announcement}
        </div>

        {templateError && (
          <div role="alert" className="lab-message lab-template-error">
            <div>
              <p className="lab-message-title">CSV template unavailable</p>
              <p>{templateError}</p>
            </div>
            <button type="button" onClick={handleDownloadTemplate} className="lab-button">
              Retry template
            </button>
          </div>
        )}

        <form
          onSubmit={handleFormSubmit}
          noValidate
          aria-labelledby={headingId}
          aria-busy={isRunning}
          className="lab-panel"
        >
          <div className="lab-panel-header">
            <div role="tablist" aria-label="Prediction input method" className="lab-tabs">
              <button
                id="tab-mode-text"
                type="button"
                role="tab"
                aria-selected={mode === 'text'}
                aria-controls="panel-mode-text"
                tabIndex={mode === 'text' ? 0 : -1}
                onClick={() => switchMode('text')}
                onKeyDown={(event) => handleModeKeyDown(event, 'text')}
              >
                Type conditions
              </button>
              <button
                id="tab-mode-csv"
                type="button"
                role="tab"
                aria-selected={mode === 'csv'}
                aria-controls="panel-mode-csv"
                tabIndex={mode === 'csv' ? 0 : -1}
                onClick={() => switchMode('csv')}
                onKeyDown={(event) => handleModeKeyDown(event, 'csv')}
              >
                Upload CSV batch
              </button>
            </div>
            <p className="lab-tab-hint">Switching tabs clears the current input</p>
          </div>

          {mode === 'text' && (
            <div
              id="panel-mode-text"
              role="tabpanel"
              aria-labelledby="tab-mode-text"
              className="lab-typed"
            >
              <div className="lab-text-entry">
                <div className="lab-section-heading lab-entry-heading">
                  <label htmlFor="conditions-text">Leaching conditions</label>
                  <button type="button" onClick={handleUseExample} className="lab-text-button">
                    Use example
                  </button>
                </div>
                <p className="lab-caption">Type or paste one experiment to fill the review fields</p>
                <textarea
                  id="conditions-text"
                  name="conditions_text"
                  rows={4}
                  value={rawText}
                  onChange={handleTextChange}
                  aria-describedby="conditions-example"
                  placeholder="Temperature, reaction time, acid concentration, acid name"
                  className="lab-control lab-textarea"
                />
                <div className="lab-example" id="conditions-example">
                  <span>Example input</span>
                  <p>{EXAMPLE_TEXT}</p>
                </div>
              </div>

              <div className="lab-review">
                <h2 className="lab-section-heading">Review conditions</h2>

                {FIELD_GROUPS.map((group) => (
                  <fieldset className="lab-field-group" key={group.label}>
                    <legend>{group.label}</legend>
                    {group.hint && <p className="lab-caption">{group.hint}</p>}
                    <div className={'lab-field-grid ' + group.className}>
                      {group.fields.map((def) => {
                        const parsed = parsedFields[def.key];
                        const errText = fieldErrors[def.key];
                        const inputId = 'field-' + def.key;
                        const noteId = 'note-' + def.key;
                        const errorId = 'error-' + def.key;
                        const describedBy = errText ? errorId : parsed.note ? noteId : undefined;
                        const needsReview = parsed.status === 'unclear' && !errText;

                        return (
                          <div key={def.key} className="lab-field" data-needs-review={needsReview || undefined}>
                            <label htmlFor={inputId} className="lab-field-label">
                              <span>{def.label}</span>
                              {def.unit && <span className="lab-unit">{def.unit}</span>}
                            </label>

                            {def.type === 'select' ? (
                              <>
                                <select
                                  id={inputId}
                                  name={def.key}
                                  ref={(element) => {
                                    fieldRefs.current[def.key] = element;
                                  }}
                                  value={parsed.value}
                                  required={def.required}
                                  aria-invalid={Boolean(errText)}
                                  aria-describedby={describedBy}
                                  onChange={(event) => handleFieldChange(def.key, event.target.value)}
                                  className="lab-control"
                                >
                                  <option value="">{def.required ? 'Select acid' : 'Model default'}</option>
                                  {def.options?.map((option) => {
                                    const chemistry =
                                      def.key === 'battery_chemistry'
                                        ? FEED_CHEMISTRY_INFO[option as AcceptedChemistry]
                                        : undefined;
                                    return (
                                      <option
                                        key={option}
                                        value={option}
                                        title={chemistry ? chemistry.fullName + ' (' + chemistry.formula + ')' : undefined}
                                      >
                                        {chemistry ? option + ' — ' + chemistry.abbreviation : option}
                                      </option>
                                    );
                                  })}
                                </select>
                                {def.key === 'battery_chemistry' && (
                                  <ChemistryGuide
                                    selectedValue={parsed.value}
                                    onSelect={(value) => handleFieldChange('battery_chemistry', value)}
                                  />
                                )}
                              </>
                            ) : (
                              <input
                                id={inputId}
                                name={def.key}
                                ref={(element) => {
                                  fieldRefs.current[def.key] = element;
                                }}
                                type="text"
                                inputMode="decimal"
                                value={parsed.value}
                                required={def.required}
                                aria-invalid={Boolean(errText)}
                                aria-describedby={describedBy}
                                placeholder={def.required ? undefined : 'Model default'}
                                onChange={(event) => handleFieldChange(def.key, event.target.value)}
                                className="lab-control lab-number"
                              />
                            )}

                            {parsed.note && !errText && (
                              <p id={noteId} className="lab-caption lab-review-note">{parsed.note}</p>
                            )}
                            {errText && (
                              <p id={errorId} className="lab-caption lab-error-text">{errText}</p>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </fieldset>
                ))}
              </div>
            </div>
          )}

          {mode === 'csv' && (
            <div id="panel-mode-csv" role="tabpanel" aria-labelledby="tab-mode-csv" className="lab-csv">
              <div>
                <label htmlFor="batch-csv-upload" className="lab-section-heading">Leaching conditions CSV</label>
                <p className="lab-caption" id="batch-csv-instructions">
                  Use the template headers and include 1–{MAX_CSV_ROWS} data rows
                </p>
              </div>
              <div
                className="lab-dropzone"
                data-dragging={isDragging || undefined}
                onDragOver={(event) => {
                  event.preventDefault();
                  setIsDragging(true);
                }}
                onDragLeave={() => setIsDragging(false)}
                onDrop={handleDrop}
              >
                <div>
                  <p>Drop a CSV here or choose a file</p>
                  <p className="lab-caption">.csv files up to {formatFileSize(MAX_CSV_FILE_BYTES)}</p>
                </div>
                <input
                  ref={fileInputRef}
                  id="batch-csv-upload"
                  name="file"
                  type="file"
                  accept=".csv,text/csv"
                  onChange={handleFileInputChange}
                  aria-invalid={Boolean(csvClientError)}
                  aria-describedby={csvClientError ? 'batch-csv-instructions csv-client-error' : 'batch-csv-instructions'}
                  className="lab-file"
                />
              </div>

              {csvClientError && (
                <p id="csv-client-error" role="alert" className="lab-error-text">{csvClientError}</p>
              )}

              {templateHeaders && (
                <details className="lab-csv-format">
                  <summary>CSV column names</summary>
                  <code>{templateHeaders.join(', ')}</code>
                </details>
              )}

              {csvState && (
                <section className="lab-csv-preview" aria-label="Uploaded CSV">
                  <div className="lab-preview-heading">
                    <div>
                      <h2>{csvState.file.name}</h2>
                      <p className="lab-caption">
                        {csvState.totalRows} {csvState.totalRows === 1 ? 'row' : 'rows'}
                        {' · '}{formatFileSize(csvState.file.size)}
                        {csvState.totalRows > 5 && ' · Showing the first 5'}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        setCsvState(null);
                        setCsvClientError(null);
                        setApiError(null);
                        if (fileInputRef.current) fileInputRef.current.value = '';
                      }}
                      className="lab-button lab-small-button"
                    >
                      Clear file
                    </button>
                  </div>

                  <div tabIndex={0} role="region" aria-label="CSV preview" className="lab-table-scroll">
                    <table className="lab-table">
                      <thead>
                        <tr>
                          <th scope="col">Data row</th>
                          {csvState.headers.map((column, index) => (
                            <th key={column + '-' + index} scope="col" className="lab-mono">{column}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {csvState.previewRows.map((row, rowIndex) => (
                          <tr key={rowIndex}>
                            <th scope="row" className="lab-number">{rowIndex + 1}</th>
                            {csvState.headers.map((_, columnIndex) => (
                              <td key={columnIndex} className="lab-number">
                                {row[columnIndex]?.trim() || <span className="lab-caption">—</span>}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}
            </div>
          )}

          {apiError && (
            <div role="alert" className="lab-message lab-request-error">
              <div>
                <p className="lab-message-title">{apiError.message}</p>

                {mode === 'csv' && apiError.csvErrors.length > 0 && (
                  <ul className="lab-message-list">
                    {apiError.csvErrors.map((error, index) => (
                      <li key={index}>
                        {error.row !== undefined && <strong>Row {error.row}</strong>}
                        {error.column && <code>{error.column}</code>}
                        <span>{error.message}</span>
                      </li>
                    ))}
                  </ul>
                )}
                {apiError.requestId && <p className="lab-caption">Request ID <code>{apiError.requestId}</code></p>}
              </div>

              <button type="button" onClick={() => void runPredictions()} disabled={isRunning} className="lab-button">
                Retry
              </button>
            </div>
          )}

          <div className="lab-submit">
            <p className="lab-caption">The bundled demo models were trained on synthetic leaching data.</p>
            <button type="submit" disabled={isRunning} className="lab-button lab-primary-button">
              {isRunning ? 'Running predictions…' : 'Run predictions'}
            </button>
          </div>
        </form>

        {results && <ResultsTable result={results} onDownloadResults={handleDownloadResults} />}
      </main>

      <footer className="lab-footer">
        <div className="lab-frame lab-footer-row">
          <p>Global Academy of Technology, Bengaluru · Department of CSE (AI &amp; ML)</p>
          {/* eslint-disable-next-line @next/next/no-html-link-for-pages -- The LITHIO landing page is outside the lab's Next.js base path. */}
          <a href="/#contact">Back to LITHIO overview</a>
        </div>
      </footer>
    </div>
  );
}

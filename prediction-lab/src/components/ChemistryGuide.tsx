'use client';

import React, { useEffect, useId, useRef, useState } from 'react';
import {
  ACCEPTED_CHEMISTRIES,
  AcceptedChemistry,
  FEED_CHEMISTRY_INFO,
} from '@/lib/types';

interface ChemistryGuideProps {
  selectedValue: string;
  onSelect: (value: string) => void;
}

export function ChemistryGuide({ selectedValue, onSelect }: ChemistryGuideProps) {
  const [hoveredCode, setHoveredCode] = useState<AcceptedChemistry | 'ALL' | null>(null);
  const [pinnedAll, setPinnedAll] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const closeTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const tooltipId = useId();

  const activeTarget = pinnedAll ? 'ALL' : hoveredCode;
  const isOpen = activeTarget !== null;

  const cancelClose = () => {
    if (closeTimerRef.current) {
      clearTimeout(closeTimerRef.current);
      closeTimerRef.current = null;
    }
  };

  const scheduleClose = () => {
    cancelClose();
    closeTimerRef.current = setTimeout(() => {
      setHoveredCode(null);
    }, 120);
  };

  useEffect(() => {
    if (!isOpen) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setHoveredCode(null);
        setPinnedAll(false);
      }
    };

    const handlePointerDown = (e: PointerEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setHoveredCode(null);
        setPinnedAll(false);
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    document.addEventListener('pointerdown', handlePointerDown);
    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.removeEventListener('pointerdown', handlePointerDown);
    };
  }, [isOpen]);

  useEffect(() => {
    return () => cancelClose();
  }, []);

  const itemsToShow: AcceptedChemistry[] =
    activeTarget === 'ALL'
      ? [...ACCEPTED_CHEMISTRIES]
      : activeTarget
        ? [activeTarget]
        : [];

  return (
    <div ref={containerRef} className="lab-chemistry-guide">
      <div className="lab-chemistry-options">
        {ACCEPTED_CHEMISTRIES.map((code) => {
          const info = FEED_CHEMISTRY_INFO[code];
          const isSelected = selectedValue === code;
          return (
            <button
              key={code}
              type="button"
              aria-pressed={isSelected}
              aria-describedby={tooltipId}
              title={info.fullName + ' (' + info.formula + ')'}
              onMouseEnter={() => {
                cancelClose();
                setHoveredCode(code);
              }}
              onMouseLeave={scheduleClose}
              onFocus={() => {
                cancelClose();
                setHoveredCode(code);
              }}
              onBlur={scheduleClose}
              onClick={() => onSelect(isSelected ? '' : code)}
            >
              {code}
            </button>
          );
        })}

        <button
          type="button"
          aria-expanded={pinnedAll}
          aria-controls={tooltipId}
          aria-label="Compare feed chemistries"
          onMouseEnter={() => {
            cancelClose();
            setHoveredCode('ALL');
          }}
          onMouseLeave={scheduleClose}
          onFocus={() => {
            cancelClose();
            setHoveredCode('ALL');
          }}
          onBlur={scheduleClose}
          onClick={() => setPinnedAll((previous) => !previous)}
        >
          Meanings
        </button>
      </div>

      <div
        id={tooltipId}
        role="tooltip"
        hidden={!isOpen}
        onMouseEnter={cancelClose}
        onMouseLeave={scheduleClose}
        className="lab-chemistry-tooltip"
      >
        <header>
          <strong>{activeTarget === 'ALL' ? 'Cathode feed chemistries' : activeTarget}</strong>
          {pinnedAll && (
            <button
              type="button"
              onClick={() => {
                setPinnedAll(false);
                setHoveredCode(null);
              }}
              aria-label="Close feed chemistry meanings"
            >
              <kbd>Esc</kbd>
            </button>
          )}
        </header>

        <ul>
          {itemsToShow.map((code) => {
            const info = FEED_CHEMISTRY_INFO[code];
            return (
              <li key={code}>
                <div>
                  <strong>{info.code}</strong>
                  <span className="lab-mono">{info.formula}</span>
                </div>
                <p>{info.fullName}</p>
                <p>{info.meaning}</p>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}

import React from 'react';

interface BassMascotProps {
  playing: boolean;
  hovered: boolean;
  accent: string;
  isDark: boolean;
  economy?: boolean;
}

export const BassMascot: React.FC<BassMascotProps> = ({
  playing,
  hovered,
  accent,
  isDark,
  economy = false,
}) => {
  const outline = isDark ? '#85D9FF' : accent;
  const fill = isDark ? '#0B0E14' : '#F8FAFC';

  return (
    <span
      className={`inline-flex items-center justify-center shrink-0 transition-transform duration-200 ${
        playing && !economy ? 'animate-bounce' : ''
      }`}
      title="Bass Companion"
      aria-hidden="true"
    >
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
        <path
          d="M5 10.5L6.2 4.5L10 7.5H14L17.8 4.5L19 10.5C19.8 14.5 17 19.5 12 19.5C7 19.5 4.2 14.5 5 10.5Z"
          fill={fill}
          stroke={outline}
          strokeWidth="1.65"
          strokeLinejoin="round"
        />
        {hovered ? (
          <>
            <path d="M8.5 12.2Q9.6 10.8 10.7 12.2" stroke={outline} strokeWidth="1.6" strokeLinecap="round" />
            <path d="M13.3 12.2Q14.4 10.8 15.5 12.2" stroke={outline} strokeWidth="1.6" strokeLinecap="round" />
          </>
        ) : playing ? (
          <>
            <circle cx="9.6" cy="12" r="1.25" fill={accent} />
            <circle cx="14.4" cy="12" r="1.25" fill={accent} />
          </>
        ) : (
          <>
            <circle cx="9.6" cy="12" r="1.1" fill={outline} />
            <circle cx="14.4" cy="12" r="1.1" fill={outline} />
          </>
        )}
        <path
          d="M10.4 15Q12 16.2 13.6 15"
          stroke={outline}
          strokeWidth="1.4"
          strokeLinecap="round"
        />
      </svg>
    </span>
  );
};

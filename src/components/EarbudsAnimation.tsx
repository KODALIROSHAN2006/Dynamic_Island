import './EarbudsAnimation.css';

interface EarbudsAnimationProps {
  animate: boolean;
  size?: number;
}

/** A small, decorative connection cue. The adjacent notice provides the accessible status. */
export function EarbudsAnimation({animate, size = 46}: EarbudsAnimationProps) {
  return (
    <svg
      className={animate ? 'earbud-cue earbud-cue--animate' : 'earbud-cue'}
      viewBox="0 0 48 48"
      width={size}
      height={size}
      aria-hidden="true"
      focusable="false"
    >
      <rect x="1" y="1" width="46" height="46" rx="14" fill="currentColor" fillOpacity=".09" />
      <circle className="earbud-cue__ripple" cx="24" cy="24" r="20" fill="none" stroke="currentColor" strokeWidth="1.5" />
      <g className="earbud-cue__pair">
        <g transform="translate(0 2)">
          <path d="M9 22c0-4.7 3.2-8 7.3-8 3 0 5.3 1.7 6.5 4.9l1.1 3.1-3.2 2.2-1.4 6.3c-.4 1.8-2.2 3-4 2.6s-2.9-2.1-2.7-4l.4-2.7A5.1 5.1 0 0 1 9 22Z" fill="#C6F6EB" />
          <path d="M10.9 21.7c0-3.4 2.2-5.6 5.2-5.6 2.2 0 4 1.4 5.1 4.2l-5.5 1.9-2.4 3.2c-1.5-.7-2.4-2-2.4-3.7Z" fill="#F0FFFC" />
          <path d="m22.8 19 2.2.3c1.1.2 1.7 1.5 1.1 2.4l-2.2 2.5-2.7-1.1Z" fill="#659A95" />
          <circle cx="16.6" cy="19.4" r="1" fill="#4E7876" />
        </g>
        <g transform="translate(49 -3) scale(-1 1)">
          <path d="M9 22c0-4.7 3.2-8 7.3-8 3 0 5.3 1.7 6.5 4.9l1.1 3.1-3.2 2.2-1.4 6.3c-.4 1.8-2.2 3-4 2.6s-2.9-2.1-2.7-4l.4-2.7A5.1 5.1 0 0 1 9 22Z" fill="#9EE7D7" />
          <path d="M10.9 21.7c0-3.4 2.2-5.6 5.2-5.6 2.2 0 4 1.4 5.1 4.2l-5.5 1.9-2.4 3.2c-1.5-.7-2.4-2-2.4-3.7Z" fill="#DCF9F1" />
          <path d="m22.8 19 2.2.3c1.1.2 1.7 1.5 1.1 2.4l-2.2 2.5-2.7-1.1Z" fill="#659A95" />
          <circle cx="16.6" cy="19.4" r="1" fill="#4E7876" />
        </g>
      </g>
    </svg>
  );
}

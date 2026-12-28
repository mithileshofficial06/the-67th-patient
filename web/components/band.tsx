import type { ReactNode } from "react";

/** A hospital wristband. What is inside gets printed on its wide part. Sizes in "cqw" follow the width of that part. */
export function Band({ pink = false, className = "", children }: { pink?: boolean; className?: string; children?: ReactNode }) {
  return (
    <div className={`relative aspect-[2800/520] ${className}`}>
      {/* eslint-disable-next-line @next/next/no-img-element -- the page is exported as plain files, so there is no image server */}
      <img src={`/art/band-${pink ? "pink" : "white"}.webp`} alt="" className="absolute inset-0 size-full" />
      <div className={`absolute inset-x-[13.6%] inset-y-[18.5%] font-print [container-type:size] ${pink ? "text-white" : "text-print"}`}>{children}</div>
    </div>
  );
}

/** Decoration only: bars that depend on the text, so that every wristband has its own. */
export function Bars({ of, className = "" }: { of: string; className?: string }) {
  const bars = [...of.repeat(3).slice(0, 26)].flatMap((letter) => [1 + (letter.charCodeAt(0) % 3), 1 + (letter.charCodeAt(0) % 2)]);
  const places = bars.map((_, n) => bars.slice(0, n).reduce((a, b) => a + b, 0));
  return (
    <svg viewBox={`0 0 ${places[places.length - 1] + 2} 20`} preserveAspectRatio="none" className={className} aria-hidden>
      {bars.map((wide, n) => n % 2 === 0 && <rect key={n} x={places[n]} width={wide} height="20" fill="currentColor" />)}
    </svg>
  );
}

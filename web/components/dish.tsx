import { Counting } from "./moving";

/** The steel dish for everything that is set aside. */
export function Dish({ number, words, className = "" }: { number: string; words: string; className?: string }) {
  return (
    <div className={`relative aspect-[1300/736] w-full [container-type:size] ${className}`}>
      {/* eslint-disable-next-line @next/next/no-img-element -- exported as plain files */}
      <img src="/art/dish.webp" alt="" className="absolute inset-0 size-full" />
      <div className="absolute top-[17%] left-[53.8%] w-[62%] -translate-x-1/2 text-center text-print">
        <p className="font-tall text-[30cqh] leading-none font-extrabold"><Counting text={number} /></p>
        <p className="text-[8.2cqh] leading-tight font-semibold">{words}</p>
      </div>
    </div>
  );
}

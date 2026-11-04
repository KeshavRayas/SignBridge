"use client";

const SIGNS = ["HELLO", "HELP", "NO", "THANKS", "WATER", "YES"];

export function VocabularyRail({ currentSign }: { currentSign: string }) {
  return (
    <section
      className="border-t border-white/10 pt-5"
      aria-labelledby="vocabulary-heading"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2
          id="vocabulary-heading"
          className="font-display text-base font-medium text-paper"
        >
          Six words
        </h2>
        <p className="text-xs text-muted">The demo understands these only.</p>
      </div>

      <ul className="mt-3 flex flex-wrap gap-2">
        {SIGNS.map((word) => {
          const active = currentSign === word;

          return (
            <li key={word}>
              <span
                data-active={active}
                className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium tracking-wide transition-colors ${
                  active
                    ? "border-coral bg-coral text-ink"
                    : "border-white/10 bg-white/[0.02] text-paper/60"
                }`}
              >
                <span
                  className={`h-1 w-1 rounded-full ${
                    active ? "bg-ink" : "bg-coral/70"
                  }`}
                />
                {word}
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

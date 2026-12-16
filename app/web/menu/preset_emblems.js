// The emblems on the government preset boxes of the New simulation screen (doc 35, section 8):
// plain line drawings in the menu's style, coloured by the box (currentColor). Default has none.
"use strict";
(() => {
  const svg = (body) => `<svg class="preset-emblem" viewBox="0 0 24 24" aria-hidden="true" fill="none"
    stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`;
  window.PresetEmblems = {
    // A ballot box with a paper going in.
    democracy: svg('<rect x="4" y="11" width="16" height="9" rx="1.5"/><path d="M8 11V5h8v6"/><path d="M10 8h4"/><path d="M9 15h6"/>'),
    // A five-pointed star.
    communism: svg('<path d="M12 3.5l2.5 5.3 5.8.7-4.3 4 1.1 5.7L12 16.4 6.9 19.2 8 13.5l-4.3-4 5.8-.7z"/>'),
    // A plain shield with a single bar.
    dictatorship: svg('<path d="M12 3l7 3v5c0 4.6-3 8.3-7 10-4-1.7-7-5.4-7-10V6z"/><path d="M8 11h8"/>'),
  };
})();

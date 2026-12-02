/** Image imports resolve to the built asset URL (Vite). */
declare module '*.png' {
  const url: string;
  export default url;
}

/** Markdown files imported as text (Vite "?raw"), e.g. the bundled CHANGELOG. */
declare module '*.md?raw' {
  const text: string;
  export default text;
}

/** App version from package.json, injected at build time by Vite. */
declare const __APP_VERSION__: string;

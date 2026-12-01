/** Image imports resolve to the built asset URL (Vite). */
declare module '*.png' {
  const url: string;
  export default url;
}

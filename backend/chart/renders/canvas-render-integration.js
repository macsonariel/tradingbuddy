// Canvas render integration placeholder
// Exposes a minimal registry for canvas renders used by the chart module.
const canvasRenderRegistry = new Map();

export function registerCanvasRender(name, factory) {
  canvasRenderRegistry.set(name, factory);
}

export function getCanvasRender(name) {
  return canvasRenderRegistry.get(name) || null;
}

export default { registerCanvasRender, getCanvasRender };

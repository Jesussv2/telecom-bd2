// Los decimales exactos viajan como texto; no convertirlos a Number para mostrarlos.
export function decimalText(value: unknown): boolean {
  return /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(String(value));
}
export function exactNumber(value: string | number): string {
  const text = String(value),
    match = /^([+-]?)(\d+)(\.\d+)?$/.exec(text);
  if (!match) return text;
  return match[1] + match[2].replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (match[3] ?? '');
}

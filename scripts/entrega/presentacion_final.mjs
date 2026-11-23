import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = path.dirname(fileURLToPath(import.meta.url));
const script = path.join(dir, 'construir_presentacion.py');
const python = process.env.TELECOM_PYTHON || process.env.RUNTIME_PYTHON || 'python';

execFileSync(python, [script], { stdio: 'inherit' });

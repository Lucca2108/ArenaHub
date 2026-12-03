import { spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { join } from 'node:path'

const root = join(import.meta.dirname, '..', '..')
const script = join(root, 'Backend', 'scripts', 'test_environment.py')
const args = process.argv.slice(2)
const ui = args.includes('--ui')
const mode = args.includes('--mock') ? 'mock' : 'api'
const scriptMode = mode === 'mock' ? 'mock' : 'e2e'

const candidates = []
if (process.env.ARENAHUB_PYTHON) candidates.push({ command: process.env.ARENAHUB_PYTHON, prefix: [] })
if (process.env.LOCALAPPDATA && existsSync(process.env.LOCALAPPDATA)) {
  for (const version of ['Python313', 'Python312', 'Python311', 'Python310']) {
    const executable = join(process.env.LOCALAPPDATA, 'Programs', 'Python', version, 'python.exe')
    if (existsSync(executable)) candidates.push({ command: executable, prefix: [] })
  }
}
candidates.push({ command: 'python', prefix: [] }, { command: 'py', prefix: ['-3'] })

for (const candidate of candidates) {
  const probe = spawnSync(candidate.command, [...candidate.prefix, '--version'], { stdio: 'ignore' })
  if (probe.error || probe.status !== 0) continue
  const run = spawnSync(candidate.command, [...candidate.prefix, script, scriptMode, ...(ui ? ['--ui'] : [])], {
    stdio: 'inherit',
    env: process.env,
  })
  process.exit(run.status ?? 1)
}
console.error('Python não encontrado. Defina ARENAHUB_PYTHON ou instale Python 3.10+ para criar o ambiente E2E isolado.')
process.exit(2)

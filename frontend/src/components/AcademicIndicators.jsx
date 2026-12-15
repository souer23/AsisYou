// Identidad visual estable por código de asignatura; no depende del orden de la lista.
const PALETA = ['blue', 'violet', 'teal', 'slate', 'rose', 'orange', 'amber', 'lime']
const COLORES_CATALOGO = new Map(Object.entries({
  BDD101: 'blue', ING101: 'violet', PRO201: 'rose', RED201: 'orange',
  GES201: 'slate', SEG201: 'amber', SIS201: 'teal', TEL201: 'lime',
}))
export function colorAsignatura(codigo) {
  const key = String(codigo ?? '').trim().toUpperCase()
  if (COLORES_CATALOGO.has(key)) return COLORES_CATALOGO.get(key)
  let hash = 0
  for (const char of key) hash = (hash * 31 + char.charCodeAt(0)) >>> 0
  return PALETA[hash % PALETA.length]
}

function numero(valor) {
  if (valor == null || String(valor).trim() === '') return null
  const n = Number(String(valor).replace(',', '.').replace('%', ''))
  return Number.isFinite(n) ? n : null
}

// Solo presentación: no altera los valores usados por los cálculos.
export function porcentajeVisual(valor, vacio = '—') {
  const n = numero(valor)
  return n === null ? vacio : `${n.toLocaleString('es-CL', { maximumFractionDigits: 2 })}%`
}

export function NotaVisual({ valor, minimo = 4, vacio = '—' }) {
  const n = numero(valor)
  const umbral = numero(minimo) ?? 4
  const clase = n === null ? 'neutral' : n < umbral ? 'baja' : n >= 6 ? 'alta' : 'media'
  return <strong className={`nota-visual nota-visual--${clase}`} title={n === null ? 'Sin calificación' : n < umbral ? `Bajo el mínimo de ${umbral.toLocaleString('es-CL')}` : n >= 6 ? 'Rendimiento alto' : 'Sobre o igual al mínimo'}>{n === null ? vacio : valor}</strong>
}

export function AvanceNotas({ asignatura }) {
  const evaluaciones = (asignatura.evaluaciones ?? []).filter(ev => ev.tipo !== 'RECUPERACION')
  const total = evaluaciones.length
  const calificadas = evaluaciones.filter(ev => ev.calificacion != null).length
  const peso = numero(asignatura.peso_calificado)
  return <div className="avance-notas">
    <span>{calificadas} de {total} evaluaciones calificadas{peso !== null ? ` · ${peso.toLocaleString('es-CL')}% del ramo` : ''}</span>
    {peso !== null && <div className="avance-pista" role="progressbar" aria-label="Ponderación calificada" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.min(100, Math.max(0, peso))}><span style={{ width: `${Math.min(100, Math.max(0, peso))}%` }} /></div>}
  </div>
}

export function AsistenciaVisual({ item }) {
  const actual = numero(item.porcentaje_actual)
  const minimo = numero(item.asistencia_minima)
  if (!item.requiere_asistencia) return <span className="asistencia-sin-minimo">No exige asistencia mínima.</span>
  const bajo = actual !== null && minimo !== null && actual < minimo
  const estado = actual === null ? 'Sin registro' : minimo === null ? 'Sin mínimo informado' : bajo ? 'Por debajo del mínimo' : 'Alcanza el mínimo actual'
  return <div className="asistencia-indicador">
    <div className="asistencia-datos asistencia-datos--simple"><span>{item.clases_presentes} de {item.clases_realizadas} clases asistidas · {item.clases_restantes} restantes</span></div>
    <div className="asistencia-datos"><span>{minimo === null ? 'Mínimo no informado' : `Mínimo: ${minimo.toLocaleString('es-CL')}%`}</span><span className={bajo ? 'asistencia-baja' : ''}>{estado}</span></div>
  </div>
}

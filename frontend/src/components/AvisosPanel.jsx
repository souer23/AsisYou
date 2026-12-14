import { useState } from 'react'
import './AvisosPanel.css'

const filtros = [
  { id: 'todos', label: 'Todos' },
  { id: 'alta', label: 'Importantes' },
  { id: 'general', label: 'Institucionales' },
  { id: 'ramos', label: 'Mis asignaturas' },
]
const prioridades = { ALTA: 'Alta', MEDIA: 'Media', BAJA: 'Baja' }
const formatoFecha = new Intl.DateTimeFormat('es-CL', {
  day: 'numeric', month: 'long', year: 'numeric', timeZone: 'America/Santiago',
})

function AvisosPanel({ avisos = [], cargando = false, error = '' }) {
  const [filtro, setFiltro] = useState('todos')
  const visibles = avisos.filter((aviso) => {
    if (filtro === 'alta') return aviso.prioridad === 'ALTA'
    if (filtro === 'general') return aviso.asignatura == null
    if (filtro === 'ramos') return aviso.asignatura != null
    return true
  })
  const importantes = avisos.filter((a) => a.prioridad === 'ALTA').length
  return (
    <section className="avisos-panel panel" aria-labelledby="avisos-titulo">
      <div className="panel-heading avisos-heading">
        <div>
          <span className="avisos-eyebrow">COMUNICACIONES DEL PORTAL</span>
          <h2 id="avisos-titulo">Avisos</h2>
          <p>Información institucional y de tus asignaturas inscritas.</p>
        </div>
        {!cargando && !error && <span className="avisos-total">{importantes} de prioridad alta · {avisos.length} publicados</span>}
      </div>
      <div className="avisos-filtros" role="group" aria-label="Filtrar avisos">
        {filtros.map(({ id, label }) => (
          <button key={id} type="button" aria-pressed={filtro === id}
            className={`avisos-filtro ${filtro === id ? 'avisos-filtro--activo' : ''}`}
            onClick={() => setFiltro(id)}>{label}</button>
        ))}
      </div>
      {cargando ? <p className="avisos-vacio" role="status">Cargando avisos…</p> : error ? (
        <p className="avisos-vacio" role="alert">No se pudieron cargar los avisos.</p>
      ) : visibles.length === 0 ? (
        <p className="avisos-vacio">No hay avisos publicados para este filtro.</p>
      ) : (
        <div className="avisos-lista">
          {visibles.map((aviso) => (
            <article className={`aviso-item aviso-item--${aviso.prioridad.toLowerCase()}`} key={aviso.id}>
              <div className="aviso-cabecera">
                <span className="aviso-origen">{aviso.asignatura ? `${aviso.asignatura} · Sección ${aviso.seccion}` : 'Institucional'}</span>
                <span className={`aviso-prioridad aviso-prioridad--${aviso.prioridad.toLowerCase()}`}>Prioridad {prioridades[aviso.prioridad]}</span>
              </div>
              <h3>{aviso.titulo}</h3>
              <p className="aviso-meta">{aviso.remitente} · <time dateTime={aviso.fecha_publicacion}>{formatoFecha.format(new Date(aviso.fecha_publicacion))}</time></p>
              <p className="aviso-contenido">{aviso.contenido}</p>
            </article>
          ))}
        </div>
      )}
      <div className="avisos-ayuda"><strong>¿Necesitas un resumen?</strong> Pregúntale a AsisYou: «¿Tengo algún aviso importante?»</div>
    </section>
  )
}

export default AvisosPanel

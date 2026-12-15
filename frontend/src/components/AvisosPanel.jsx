import { useState } from 'react'
import Icon from './Icon'
import './AvisosPanel.css'

const filtros = [
  { id: 'todos', label: 'Todos', coincide: () => true },
  { id: 'alta', label: 'Importantes', coincide: a => a.prioridad === 'ALTA' },
  { id: 'general', label: 'Institucionales', coincide: a => a.asignatura == null },
  { id: 'ramos', label: 'Mis asignaturas', coincide: a => a.asignatura != null },
]
const prioridades = { ALTA: 'Importante', MEDIA: 'Prioridad media', BAJA: 'Prioridad baja' }
const formatoFecha = new Intl.DateTimeFormat('es-CL', {
  day: 'numeric', month: 'long', year: 'numeric', timeZone: 'America/Santiago',
})

export default function AvisosPanel({ avisos = [], cargando = false, error = '' }) {
  const [filtro, setFiltro] = useState('todos')
  const [abiertos, setAbiertos] = useState({})
  const visibles = avisos.filter(filtros.find(f => f.id === filtro).coincide)
    .sort((a, b) => Number(b.prioridad === 'ALTA') - Number(a.prioridad === 'ALTA') || new Date(b.fecha_publicacion) - new Date(a.fecha_publicacion))
  const importantes = avisos.filter(filtros[1].coincide).length

  return (
    <section className="panel avisos-panel" aria-labelledby="avisos-titulo">
      <div className="panel-heading avisos-heading">
        <div><h1 id="avisos-titulo">Avisos</h1><p>Comunicaciones institucionales y de tus asignaturas.</p></div>
        {!cargando && !error && <div className="avisos-total"><strong>{avisos.length}</strong> publicados <span>·</span> <strong>{importantes}</strong> importantes</div>}
      </div>
      <div className="avisos-filtros" role="group" aria-label="Filtrar avisos">
        {filtros.map(({ id, label, coincide }) => (
          <button key={id} type="button" aria-pressed={filtro === id}
            className={`avisos-filtro ${filtro === id ? 'avisos-filtro--activo' : ''}`}
            onClick={() => setFiltro(id)}>{label}<span>{avisos.filter(coincide).length}</span></button>
        ))}
      </div>
      {cargando ? <p className="avisos-vacio" role="status">Cargando avisos…</p> : error ? (
        <p className="avisos-vacio" role="alert">No se pudieron cargar los avisos.</p>
      ) : visibles.length === 0 ? (
        <p className="avisos-vacio">No hay avisos publicados para este filtro.</p>
      ) : (
        <div className="avisos-lista">
          {visibles.map(aviso => {
            const abierto = Boolean(abiertos[aviso.id])
            const tipo = aviso.prioridad.toLowerCase()
            const contenidoId = `aviso-contenido-${aviso.id}`
            return (
              <article className={`aviso-item aviso-item--${tipo}`} key={aviso.id}>
                <h2 className="aviso-titulo">
                  <button className="aviso-abrir" type="button" aria-expanded={abierto} aria-controls={contenidoId}
                    onClick={() => setAbiertos(prev => ({ ...prev, [aviso.id]: !abierto }))}>
                    <span className="aviso-icono"><Icon name={aviso.asignatura ? 'book' : 'building'} /></span>
                    <span className="aviso-informacion">
                      <span className="aviso-origen">{aviso.asignatura ? `${aviso.asignatura} · Sección ${aviso.seccion}` : 'Institucional'}</span>
                      <span className="aviso-nombre">{aviso.titulo}</span>
                      <span className="aviso-meta">{aviso.remitente} · <time dateTime={aviso.fecha_publicacion}>{formatoFecha.format(new Date(aviso.fecha_publicacion))}</time></span>
                    </span>
                    <span className={`aviso-prioridad aviso-prioridad--${tipo}`}>{prioridades[aviso.prioridad]}</span>
                    <Icon name="chevron" className={abierto ? 'aviso-chevron abierto' : 'aviso-chevron'} />
                  </button>
                </h2>
                <div className="aviso-detalle" id={contenidoId} hidden={!abierto}>
                  <p className="aviso-contenido">{aviso.contenido}</p>
                </div>
              </article>
            )
          })}
        </div>
      )}
      <p className="avisos-ayuda"><Icon name="chat" size={18}/><span>AsisYou puede ayudarte a revisar tus avisos importantes.</span></p>
    </section>
  )
}

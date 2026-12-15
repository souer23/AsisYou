import { useEffect, useState } from 'react'
import Icon from './Icon'
import './DocumentosPanel.css'

export function enlaceDocumento(id) {
  return Number.isInteger(id) && id > 0 ? `/api/documentos/${id}/pdf/` : null
}

export default function DocumentosPanel() {
  const [documentos, setDocumentos] = useState(null)
  const [error, setError] = useState('')
  const [intento, setIntento] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/documentos/', { credentials: 'same-origin', signal: controller.signal, cache: 'no-store' })
      .then(r => {
        if (!r.ok) throw new Error('No se pudieron consultar los documentos.')
        return r.json()
      })
      .then(data => {
        if (!Array.isArray(data.documentos)) throw new Error('Respuesta de documentos inválida.')
        if (!controller.signal.aborted) setDocumentos(data.documentos)
      })
      .catch(e => { if (!controller.signal.aborted) setError(e.message) })
    return () => controller.abort()
  }, [intento])
  return (
    <section className="panel documentos-panel" aria-labelledby="documentos-titulo">
      <div className="panel-heading"><div>
        <h2 id="documentos-titulo">Reglamentos y documentos</h2>
        <p>Consulta la normativa y los procedimientos académicos de la UTM.</p>
      </div></div>
      {error ? <div role="alert" className="documentos-estado"><p>{error}</p><button type="button" className="text-button" onClick={() => { setError(''); setDocumentos(null); setIntento(v => v + 1) }}>Reintentar</button></div> :
        documentos === null ? <p className="documentos-estado" role="status">Cargando documentos…</p> :
        documentos.length === 0 ? <p className="documentos-estado">No hay documentos institucionales activos.</p> :
        <div className="documentos-lista">{documentos.map(d => (
          <article className="documento-fila" key={d.id}>
            <span className="documento-icono"><Icon name="document" size={24} /></span>
            <div className="documento-texto"><h3>{d.titulo}</h3><p>{d.tipo} · PDF</p></div>
            {d.disponible && enlaceDocumento(d.id) ? <a className="documento-enlace" href={enlaceDocumento(d.id)} target="_blank" rel="noopener noreferrer" aria-label={`Ver ${d.titulo} (nueva pestaña)`}>Ver documento <Icon name="arrow" size={17} /></a> : <span className="documento-no-disponible">No disponible</span>}
          </article>
        ))}</div>}
      <p className="documentos-nota">Los documentos se abren en una nueva pestaña. También puedes consultarlos con AsisYou.</p>
    </section>
  )
}

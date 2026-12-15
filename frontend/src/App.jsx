import { useEffect, useRef, useState } from 'react'
import ChatWidget from './components/ChatWidget'
import AvisosPanel from './components/AvisosPanel'
import DocumentosPanel from './components/DocumentosPanel'
import Icon from './components/Icon'
import ThemeToggle from './components/ThemeToggle'
import { colorAsignatura, NotaVisual, AvanceNotas, AsistenciaVisual } from './components/AcademicIndicators'
import { obtenerPerfil } from './services/api'
import './App.css'
import imagenUTMs from './assets/logo-utm.png'
const MESES = [
  'ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN',
  'JUL', 'AGO', 'SEP', 'OCT', 'NOV', 'DIC'
]

const navItems = [
  { id: 'inicio', label: 'Inicio', icon: 'home' },
  { id: 'asignaturas', label: 'Asignaturas', icon: 'book' },
  { id: 'notas', label: 'Mis notas', icon: 'grades' },
  { id: 'asistencia', label: 'Asistencia', icon: 'attendance' },
  { id: 'evaluaciones', label: 'Evaluaciones', icon: 'calendar' },
  { id: 'avisos', label: 'Avisos', icon: 'bell' },
  { id: 'reglamentos', label: 'Reglamentos', icon: 'document' },
]

function etiquetaPeriodo(periodo) {
  const coincidencia = /^(\d{4})-([12])$/.exec(String(periodo))
  if (!coincidencia) return String(periodo)
  return `${coincidencia[2] === '1' ? 'Primer' : 'Segundo'} semestre ${coincidencia[1]}`
}

function App({ onLogout }) {
  const [activeNav, setActiveNav] = useState('inicio')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [chatOpen, setChatOpen] = useState(false)
  const [perfilMenuOpen, setPerfilMenuOpen] = useState(false)
  const [perfil, setPerfil] = useState(null)
  const [errorPerfil, setErrorPerfil] = useState('')
  const [filtroEvaluaciones, setFiltroEvaluaciones] = useState('todas')
  const perfilMenuRef = useRef(null)

  useEffect(() => {
    let activo = true

    obtenerPerfil()
      .then((datos) => {
        if (activo) {
          setPerfil(datos)
          setErrorPerfil('')
        }
      })
      .catch((error) => {
        if (activo) setErrorPerfil(error.message)
      })

    return () => {
      activo = false
    }
  }, [])

  useEffect(() => {
    function manejarClicFuera(event) {
      if (perfilMenuRef.current && !perfilMenuRef.current.contains(event.target)) {
        setPerfilMenuOpen(false)
      }
    }

    document.addEventListener('mousedown', manejarClicFuera)
    return () => document.removeEventListener('mousedown', manejarClicFuera)
  }, [])

  function manejarCerrarSesion() {
    setPerfilMenuOpen(false)
    if (typeof onLogout === 'function') {
      onLogout()
    }
  }

  const asignaturas = perfil?.asignaturas ?? []
  const evaluaciones = perfil?.evaluaciones ?? []
  const asistencias = perfil?.asistencias ?? []
  const proximasActividades = perfil?.proximas_actividades ?? []
  const avisos = perfil?.avisos ?? []

  const asignaturasDestacadas = [...asignaturas]
    .sort((a, b) => {
      const notaA = a.promedio === null
        ? Infinity : Number(a.promedio.replace(',', '.'))

      const notaB = b.promedio === null
        ? Infinity : Number(b.promedio.replace(',', '.'))

      return notaA - notaB
    })
    .slice(0, 3)

  const evaluacionesFiltradas = evaluaciones.filter((ev) => {
    if (filtroEvaluaciones === 'cumplidas') return ev.cumplida
    if (filtroEvaluaciones === 'pendientes') return !ev.cumplida
    return true
  })

  const primerNombre = perfil?.nombre?.split(' ')[0] ?? 'estudiante'

  const activeLabel = navItems.find((item) => item.id === activeNav)?.label ?? 'Inicio'

  return (
    <div className={`app-shell ${sidebarCollapsed ? 'app-shell--collapsed' : ''}`}>
      <aside className={`sidebar ${sidebarOpen ? 'sidebar--open' : ''}`}>
        <a className="brand" href="#/portal" onClick={() => { setActiveNav('inicio'); setSidebarOpen(false) }}>
        <span className="utm-simbolo" aria-hidden="true">
          <img 
            src={imagenUTMs} 
            alt="" 
            style={{ width: '100%', height: '100%', objectFit: 'contain' }} 
          />
        </span>
          <span className="brand-copy">
            <strong>UTM</strong>
            <small>Universidad Tecnológica<br />del Maule</small>
          </span>
        </a>

        <div className="sidebar-label">PORTAL ESTUDIANTIL</div>
        <nav className="main-nav" aria-label="Navegación principal">
          {navItems.map((item) => (
            <button
              className={`nav-item ${activeNav === item.id ? 'nav-item--active' : ''}`}
              key={item.id}
              onClick={() => {
                setActiveNav(item.id)
                setSidebarOpen(false)
              }}
              type="button"
              title={item.label}
              aria-label={item.label}
              aria-current={activeNav === item.id ? 'page' : undefined}
            >
              <span className="nav-icon" aria-hidden="true"><Icon name={item.icon} /></span>
              <span>{item.label}</span>

            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <button type="button" className="help-card sidebar-help" title="Abrir asistente" aria-label="Abrir asistente" onClick={() => { setChatOpen(true); setSidebarOpen(false) }}>
            <Icon name="chat" size={22} />
            <span className="sidebar-help-copy"><strong>AsisYou</strong><small>Consulta tus dudas académicas.</small><span className="help-card-hint">Abrir asistente</span></span>
          </button>
          <div className="sidebar-footer">© 2026 UTM · Portal estudiantil</div>
        </div>
      </aside>

      {sidebarOpen && <button className="sidebar-backdrop" aria-label="Cerrar menú" onClick={() => setSidebarOpen(false)} />}

      <main className="main-area">
        <header className="topbar">
          <button className="mobile-menu" type="button" aria-label="Abrir menú" onClick={() => setSidebarOpen((open) => !open)} aria-expanded={sidebarOpen}><Icon name="menu" /></button>
          <button type="button" className="icon-button sidebar-collapse" onClick={() => setSidebarCollapsed(v => !v)} aria-expanded={!sidebarCollapsed} aria-label={sidebarCollapsed ? 'Expandir menú' : 'Contraer menú'} title={sidebarCollapsed ? 'Expandir menú' : 'Contraer menú'}><Icon name="panel" /></button>
          <div className="breadcrumb"><span>Portal estudiantil</span><span className="breadcrumb-separator">/</span><strong>{activeLabel}</strong></div>
          <div className="topbar-actions">
            <ThemeToggle />
            <button className="icon-button notification-button" aria-label="Ver avisos" type="button" onClick={() => setActiveNav('avisos')}>
              <Icon name="bell" />
            </button>

            <div className="profile-menu-wrapper" ref={perfilMenuRef}>
              <button
                type="button"
                className="profile profile-trigger"
                aria-expanded={perfilMenuOpen}
                aria-haspopup="menu"
                onClick={() => setPerfilMenuOpen((prev) => !prev)}
              >
                <span className="avatar">{perfil?.iniciales ?? '—'}</span>
                <span className="profile-copy">
                  <strong>{perfil?.nombre ?? 'Cargando perfil...'}</strong>
                  <span>Estudiante</span>
                </span>
                <span className="profile-chevron" aria-hidden="true"><Icon name="chevron" size={16} /></span>
              </button>

              {perfilMenuOpen && (
                <div className="profile-dropdown" role="menu">
                  <button
                    type="button"
                    className="profile-dropdown-item profile-dropdown-logout"
                    role="menuitem"
                    onClick={manejarCerrarSesion}
                  >
                    Cerrar sesión
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <div className="page-content">
          {errorPerfil && (
            <div className="placeholder-note" style={{ marginBottom: 16 }}>
              No se pudo cargar la información académica: {errorPerfil}
            </div>
          )}

          {activeNav === 'inicio' ? (
            <>
              <section className="welcome-row">
                <div>
                  <div className="eyebrow"><span className="eyebrow-line" /> MI ESPACIO ACADÉMICO</div>
                  <h1>¡Hola, {primerNombre}!</h1>
                  <p className="welcome-subtitle">Aquí tienes un resumen de tu actividad académica.</p>
                </div>
                <div className="semester-pill"><span /> {perfil?.periodos_academicos?.length ? perfil.periodos_academicos.map(etiquetaPeriodo).join(' · ') : perfil ? 'Sin período informado' : 'Cargando período…'}</div>
              </section>

              <section className="summary-grid" aria-label="Resumen académico">
                <article className="summary-card">
                  <div className="summary-card-top">
                    <span className="summary-icon summary-icon--yellow"><Icon name="grades" size={19} /></span>
                    <span className="card-overline">PROMEDIO GENERAL ACTUAL</span>
                  </div>

                  <div className="summary-value">
                    <NotaVisual valor={perfil?.promedio_general} />
                  </div>

                  <div className="summary-foot">
                    Media referencial de {asignaturas.filter(a => a.promedio != null).length} asignaturas con notas. No es la nota final del semestre.
                  </div>
                </article>

                <article className="summary-card">
                  <div className="summary-card-top">
                    <span className="summary-icon summary-icon--green"><Icon name="attendance" size={19} /></span>
                    <span className="card-overline">ASISTENCIA REGISTRADA</span>
                  </div>

                  <div className="summary-value">
                    {perfil?.asistencia_general ?? '—'}
                  </div>

                  <div className="summary-foot">
                    Considera las secciones con asistencia registrada
                  </div>
                </article>

                <article className="summary-card">
                  <div className="summary-card-top">
                    <span className="summary-icon summary-icon--blue"><Icon name="book" size={19} /></span>
                    <span className="card-overline">ASIGNATURAS</span>
                  </div>

                  <div className="summary-value">
                    {perfil?.total_asignaturas ?? '—'}
                    <span className="summary-unit summary-unit--label">
                      {' '}inscritas
                    </span>
                  </div>

                  <div className="summary-foot">
                    {perfil?.carrera ?? 'Carrera no disponible'}
                  </div>
                </article>
              </section>

              <section className="content-grid">
                <div className="panel subjects-panel">
                  <div className="panel-heading">
                    <div><h2>Asignaturas para revisar</h2><p>Ordenadas por promedio actual</p></div>
                    <button className="text-button" onClick={() => setActiveNav('asignaturas')} type="button">Ver todas <span>→</span></button>
                  </div>
                  <div className="subject-list">
                    {asignaturasDestacadas.map((subject) => (
                      <article className="subject-row" key={subject.codigo}>
                        <div className={`subject-symbol subject-symbol--${colorAsignatura(subject.codigo)
                          }`}>
                          {subject.nombre.slice(0, 1)}
                        </div>

                        <div className="subject-info">
                          <strong>{subject.nombre}</strong>
                          <span>
                            {subject.codigo} · Sección {subject.seccion}
                          </span>
                          <AvanceNotas asignatura={subject} />
                        </div>

                        <div className="subject-grade">
                          <NotaVisual valor={subject.promedio} minimo={subject.nota_minima} />
                          <span>Promedio actual</span>
                        </div>
                      </article>
                    ))}
                  </div>
                  
                </div>

                <div className="panel upcoming-panel">
                  <div className="panel-heading">
                    <div><h2>Próximas actividades</h2><p>Organiza tus pendientes</p></div>
                    
                  </div>
                  <div className="activity-list">
                    {proximasActividades.length === 0 ? (
                      <p>No tienes próximas evaluaciones pendientes.</p>
                    ) : (
                      proximasActividades.map((actividad) => (
                        <article
                          className="activity-row"
                          key={`${actividad.asignatura}-${actividad.titulo}-${actividad.fecha}`}
                        >
                          <div className="date-tile">
                            <strong>
                              {Number(actividad.fecha.slice(8, 10))}
                            </strong>
                            <span>
                              {MESES[Number(actividad.fecha.slice(5, 7)) - 1]}
                            </span>
                          </div>

                          <div className="activity-info">
                            <strong>{actividad.titulo}</strong>
                            <span>{actividad.asignatura}</span>
                            <small>{actividad.tipo}</small>
                          </div>
                        </article>
                      ))
                    )}
                  </div>
                  <button className="activity-footer" type="button" onClick={() => setActiveNav('evaluaciones')}>Ver calendario completo <span>→</span></button>
                </div>
              </section>

              <section className="assistant-banner">
                <div className="assistant-banner-mark"><Icon name="chat" size={25} /></div>
                <div className="assistant-banner-copy"><span>CONOCE A TU ASISTENTE</span><h2>Tu vida académica, más simple.</h2><p>Pregúntale a AsisYou sobre notas, asistencia, evaluaciones, avisos y reglamentos.</p></div>
                <div className="assistant-banner-tip">Prueba preguntando<br /><strong>“¿Qué nota necesito para aprobar?”</strong></div>
              </section>
            </>
          ) : activeNav === 'asignaturas' ? (
            <section className="panel" style={{ paddingBottom: 20 }}>
              <div className="panel-heading">
                <div>
                  <h2>Mis asignaturas</h2>
                  <p>Asignaturas inscritas durante el período académico</p>
                </div>
              </div>

              <div className="subject-list">
                {asignaturas.length === 0 ? (
                  <p>No hay asignaturas disponibles.</p>
                ) : (
                  asignaturas.map((subject) => (
                    <article
                      className="subject-row"
                      key={`${subject.codigo}-${subject.seccion}`}
                    >
                      <div
                        className={`subject-symbol subject-symbol--${colorAsignatura(subject.codigo)
                          }`}
                      >
                        {subject.nombre.charAt(0)}
                      </div>

                      <div className="subject-info">
                        <strong>{subject.nombre}</strong>
                        <span>
                          {subject.codigo} · Sección {subject.seccion}
                        </span>
                        <span>
                          Asistencia: {subject.asistencia ?? 'No disponible'}
                        </span>
                        <AvanceNotas asignatura={subject} />
                      </div>

                      <div className="subject-grade">
                        <NotaVisual valor={subject.promedio} minimo={subject.nota_minima} />
                        <span>Promedio actual</span>
                      </div>
                    </article>
                  ))
                )}
              </div>
            </section>
          ) : activeNav === 'notas' ? (
            <section className="panel" style={{ paddingBottom: 20 }}>
              <div className="panel-heading">
                <div>
                  <h2>Mis notas</h2>
                  <p>Calificaciones y ponderaciones registradas por asignatura</p>
                </div>
                <button className="text-button" onClick={() => setActiveNav('inicio')} type="button">
                  Volver al inicio <span>→</span>
                </button>
              </div>

              {asignaturas.length === 0 ? (
                <p>No hay calificaciones registradas.</p>
              ) : (
                <div className="subject-list">
                  {asignaturas.map((subject) => (
                    <article className="subject-row" key={subject.codigo} style={{ alignItems: 'flex-start' }}>
                      <div className={`subject-symbol subject-symbol--${colorAsignatura(subject.codigo)}`}>
                        {subject.nombre.charAt(0)}
                      </div>

                      <div className="subject-info" style={{ flex: 1 }}>
                        <strong>{subject.nombre}</strong>
                        <span>{subject.codigo} · Sección {subject.seccion}</span>
                        <AvanceNotas asignatura={subject} />
                        <div style={{ marginTop: 8, display: 'flex', flexDirection: 'column', gap: 4 }}>
                          {(subject.evaluaciones ?? []).map((ev) => (
                            <div key={ev.id} className="nota-detalle">
                              <span>
                                {ev.nombre} ({ev.ponderacion}%) — <strong>{ev.cumplida ? 'Calificada' : 'Pendiente'}</strong>
                              </span>
                              <NotaVisual valor={ev.calificacion} minimo={subject.nota_minima} vacio="Pendiente" />
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="subject-grade">
                        <NotaVisual valor={subject.promedio} minimo={subject.nota_minima} />
                        <span>Promedio actual</span>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          ) : activeNav === 'asistencia' ? (
            <section className="panel" style={{ paddingBottom: 20 }}>
              <div className="panel-heading">
                <div>
                  <h2>Asistencia</h2>
                  <p>Estado de asistencia y clases por asignatura</p>
                </div>
                <button className="text-button" onClick={() => setActiveNav('inicio')} type="button">
                  Volver al inicio <span>→</span>
                </button>
              </div>

              {asistencias.length === 0 ? (
                <p>No hay registros de asistencia disponibles.</p>
              ) : (
                <div className="subject-list">
                  {asistencias.map((item) => (
                    <article className="subject-row" key={`${item.codigo}-${item.seccion}`}>
                      <div className={`subject-symbol subject-symbol--${colorAsignatura(item.codigo)}`}>
                        {item.asignatura.charAt(0)}
                      </div>

                      <div className="subject-info">
                        <strong>{item.asignatura}</strong>
                        <span>{item.codigo} · Sección {item.seccion}</span>
                        <AsistenciaVisual item={item} />
                      </div>

                      <div className="subject-grade">
                        <strong>{item.porcentaje_actual != null ? `${Number(String(item.porcentaje_actual).replace(',', '.')).toLocaleString('es-CL', { maximumFractionDigits: 2 })}%` : '—'}</strong>
                        <span>Asistencia actual</span>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          ) : activeNav === 'evaluaciones' ? (
            <section className="panel" style={{ paddingBottom: 20 }}>
              <div className="panel-heading" style={{ flexWrap: 'wrap', gap: 12 }}>
                <div>
                  <h2>Evaluaciones</h2>
                  <p>Consulta las calificaciones registradas y las evaluaciones pendientes de calificación</p>
                </div>
                <div className="evaluaciones-filtros">
                  <button
                    type="button"
                    className={filtroEvaluaciones === 'todas' ? 'primary-button' : 'text-button'}
                    onClick={() => setFiltroEvaluaciones('todas')}
                  >
                    Todas ({evaluaciones.length})
                  </button>
                  <button
                    type="button"
                    className={filtroEvaluaciones === 'cumplidas' ? 'primary-button' : 'text-button'}
                    onClick={() => setFiltroEvaluaciones('cumplidas')}
                  >
                    Calificadas ({evaluaciones.filter((e) => e.cumplida).length})
                  </button>
                  <button
                    type="button"
                    className={filtroEvaluaciones === 'pendientes' ? 'primary-button' : 'text-button'}
                    onClick={() => setFiltroEvaluaciones('pendientes')}
                  >
                    Pendientes ({evaluaciones.filter((e) => !e.cumplida).length})
                  </button>
                </div>
              </div>

              {evaluacionesFiltradas.length === 0 ? (
                <p>No hay evaluaciones para este filtro.</p>
              ) : (
                <div className="subject-list">
                  {evaluacionesFiltradas.map((ev) => (
                    <article className="subject-row" key={ev.id}>
                      <div className={`subject-symbol subject-symbol--${colorAsignatura(ev.codigo)}`}>
                        <Icon name={ev.cumplida ? 'check' : 'clock'} />
                      </div>

                      <div className="subject-info">
                        <strong>{ev.nombre} — {ev.asignatura}</strong>
                        <span>
                          {ev.tipo} · Fecha: {ev.fecha} · Ponderación: {ev.ponderacion}%
                        </span>
                        <span>
                          Estado: <strong>{ev.cumplida ? 'Calificada' : 'Pendiente'}</strong>
                        </span>
                      </div>

                      <div className="subject-grade">
                        <NotaVisual valor={ev.calificacion} minimo={ev.nota_minima} />
                        <span>{ev.cumplida ? 'Calificación' : 'Sin nota'}</span>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          ) : activeNav === 'reglamentos' ? (
            <DocumentosPanel />
          ) : (
            <AvisosPanel avisos={avisos} cargando={!perfil && !errorPerfil} error={errorPerfil} />
          )}
        </div>
      </main>
      <ChatWidget nombreEstudiante={perfil ? primerNombre : null} isOpen={chatOpen} setIsOpen={setChatOpen} />
    </div>
  )
}

export default App

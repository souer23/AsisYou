import { useState } from 'react'
import { registrarCuenta } from '../services/auth'
import ThemeToggle from './ThemeToggle'
import './PublicSite.css'

function Encabezado({ Logo }) {
  return <header className="utm-barra"><div className="utm-contenedor utm-barra-interior">
    <a className="utm-logo-enlace" href="#/" aria-label="Inicio UTM"><Logo /></a>
    <ThemeToggle />
  </div></header>
}

export function RegistroPublico({ Logo, onSuccess }) {
  const [aviso, setAviso] = useState('')
  const [procesando, setProcesando] = useState(false)
  const [mostrar, setMostrar] = useState(false)
  async function enviar(evento) {
    evento.preventDefault()
    if (procesando) return
    const campos = Object.fromEntries(new FormData(evento.currentTarget))
    if (campos.password !== campos.confirm_password) {
      setAviso('Las contraseñas no coinciden.'); return
    }
    setProcesando(true); setAviso('')
    try { onSuccess(await registrarCuenta(campos)) }
    catch (error) { setAviso(error.message || 'No se pudo registrar la cuenta.') }
    finally { setProcesando(false) }
  }
  return <div className="utm-login-pagina">
    <Encabezado Logo={Logo} />
    <main className="utm-login-centro">
      <div className="utm-login-tarjeta utm-registro-tarjeta">
        <span className="utm-etiqueta">PORTAL ESTUDIANTIL UTM</span>
        <h1>Crear cuenta</h1>
        <p className="utm-login-subtitulo">Registra una cuenta para el prototipo. La institución debe verificar tu identidad y vincular tu perfil académico antes de habilitar las consultas.</p>
        <form className="utm-login-formulario" onSubmit={enviar}>
          <div className="utm-registro-nombres">
            <div><label htmlFor="registro-nombre">Nombre</label><input id="registro-nombre" name="first_name" autoComplete="given-name" maxLength={80} required disabled={procesando} /></div>
            <div><label htmlFor="registro-apellido">Apellido</label><input id="registro-apellido" name="last_name" autoComplete="family-name" maxLength={80} required disabled={procesando} /></div>
          </div>
          <label htmlFor="registro-usuario">Usuario</label>
          <input id="registro-usuario" name="username" autoComplete="username" autoCapitalize="none" spellCheck={false} minLength={3} maxLength={30} required disabled={procesando} />
          <label htmlFor="registro-clave">Contraseña</label>
          <input id="registro-clave" name="password" type={mostrar ? 'text' : 'password'} autoComplete="new-password" minLength={8} maxLength={128} aria-describedby="registro-requisitos" required disabled={procesando} />
          <small id="registro-requisitos" className="utm-registro-ayuda">Mínimo 8 caracteres, una mayúscula, un número y un símbolo especial.</small>
          <label htmlFor="registro-confirmar">Confirmar contraseña</label>
          <input id="registro-confirmar" name="confirm_password" type={mostrar ? 'text' : 'password'} autoComplete="new-password" minLength={8} maxLength={128} required disabled={procesando} />
          <label className="utm-registro-mostrar"><input type="checkbox" checked={mostrar} onChange={e => setMostrar(e.target.checked)} /> Mostrar contraseñas</label>
          <button type="submit" className="utm-boton utm-boton-amarillo utm-boton-ingresar" disabled={procesando}>{procesando ? 'Creando cuenta...' : 'Crear cuenta'}</button>
          {aviso && <p role="alert" className="utm-login-aviso">{aviso}</p>}
        </form>
        <div className="utm-demo-acceso"><a href="#/login">¿Ya tienes cuenta? Inicia sesión</a></div>
      </div>
      <p className="utm-login-descargo">Prototipo académico · Universidad ficticia. Utiliza datos ficticios, no tus credenciales institucionales reales.</p>
    </main>
  </div>
}

export function CuentaPendiente({ Logo, usuario, onLogout }) {
  return <div className="utm-login-pagina">
    <Encabezado Logo={Logo} />
    <main className="utm-login-centro"><div className="utm-login-tarjeta">
      <span className="utm-etiqueta">CUENTA CREADA</span>
      <h1>¡Hola, {usuario.nombre}!</h1>
      <p className="utm-login-subtitulo">Tu cuenta <strong>{usuario.username}</strong> está activa, pero todavía no tiene un perfil académico vinculado.</p>
      <p className="utm-login-subtitulo">La institución debe verificar tu identidad y registrar tu matrícula, carrera e inscripciones. Hasta entonces, no puedes consultar notas, asistencia, avisos, reglamentos ni utilizar AsisYou.</p>
      <button type="button" className="utm-boton utm-boton-borde utm-boton-ingresar" onClick={() => window.location.reload()}>Comprobar vinculación</button>
      <button type="button" className="utm-boton utm-boton-amarillo utm-boton-ingresar" onClick={onLogout}>Cerrar sesión</button>
    </div><p className="utm-login-descargo">Prototipo académico · Universidad ficticia y datos simulados.</p></main>
  </div>
}

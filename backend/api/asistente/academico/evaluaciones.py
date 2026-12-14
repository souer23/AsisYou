"""Representación determinista de los estados de calificaciones y evaluaciones."""
from api.asistente.respuestas import formato_nota, formato_porcentaje

def describir_evaluaciones(nombre, evaluaciones, notas, hoy, formatear_porcentaje, incluir_fechas_pasadas=False):
    if not evaluaciones:
        return f'En {nombre} no hay evaluaciones configuradas.'
    futuras = []
    pasadas = []
    for ev in evaluaciones:
        if ev.id in notas:
            continue
        futura = ev.fecha >= hoy
        fecha = ev.fecha.strftime("%d/%m/%Y") + ', ' if futura or incluir_fechas_pasadas else ''
        item = f'{ev.nombre} ({fecha}{formatear_porcentaje(ev.ponderacion)}%)'
        (futuras if futura else pasadas).append(item)
    if not futuras and not pasadas:
        return f'En {nombre} todas las evaluaciones configuradas tienen calificación registrada. No hay evaluaciones sin nota.'
    partes = [f'En {nombre}, tienes estas evaluaciones pendientes de calificación:']
    if futuras:
        partes.append('Próximas según su fecha programada: ' + '; '.join(futuras) + '.')
    if pasadas:
        partes.append('Sin nota registrada: ' + '; '.join(pasadas) + '.')
    return ' '.join(partes)


def resumen_notas(evaluaciones, notas):
    return '; '.join(f'{ev.nombre}: {formato_nota(notas[ev.id].calificacion)} ({formato_porcentaje(ev.ponderacion)}%)'
                     for ev in evaluaciones if ev.id in notas)


def resumen_pendientes(evaluaciones, notas):
    return '; '.join(ev.nombre for ev in evaluaciones if ev.id not in notas)


def describir_promedio(nombre, r, solo_necesaria=False, detalle_notas='', pendientes=''):
    if 'error' in r:
        return f'En {nombre}: {r["error"]}'
    if not solo_necesaria:
        if r['nota_final'] is not None:
            texto = f'En {nombre}, tu nota final es {formato_nota(r["nota_final"])}.'
        elif r['promedio_actual'] is None:
            texto = f'En {nombre} aún no tienes calificaciones registradas.'
        else:
            texto = f'En {nombre}, tu promedio actual es {formato_nota(r["promedio_actual"])}.'
        if detalle_notas:
            texto += ' Notas registradas: ' + detalle_notas + '.'
        if pendientes and r['nota_final'] is None:
            texto += ' Pendientes de calificación: ' + pendientes + '.'
        return texto
    partes = [f'En {nombre}, la nota mínima final exigida es {formato_nota(r["nota_minima"])}.']
    if r['promedio_actual'] is None:
        partes.append('Aún no tienes calificaciones registradas.')
    if r['nota_final'] is not None:
        partes.append(f'Tu nota final es {formato_nota(r["nota_final"])}; ya tienes todas las notas registradas.')
        partes.append('Cumples el requisito de calificaciones.' if r['aprueba_por_notas'] else 'No cumples el requisito de calificaciones.')
    elif r['alcanzable'] is False:
        partes.append('No alcanzarías la nota mínima final, incluso obteniendo un 7,0 en las evaluaciones pendientes.')
    elif r['nota_necesaria'] is not None:
        partes.append(f'Necesitas promediar al menos {formato_nota(r["nota_necesaria"])} en las evaluaciones sin nota, que juntas valen el {formato_porcentaje(r["peso_pendiente"])}% de tu nota final.')
        partes.append('Esto no garantiza la aprobación del ramo; también pueden existir requisitos de asistencia u otras condiciones.')
    return ' '.join(partes)


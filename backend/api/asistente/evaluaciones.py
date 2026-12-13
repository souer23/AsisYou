"""Representación determinista de los estados de calificaciones y evaluaciones."""
from .respuestas import formato_nota, formato_porcentaje

def describir_evaluaciones(nombre, evaluaciones, notas, hoy, formatear_porcentaje):
    if not evaluaciones:
        return f'En {nombre} no hay evaluaciones configuradas.'
    futuras = []
    pasadas = []
    for ev in evaluaciones:
        if ev.id in notas:
            continue
        item = f'{ev.nombre} ({ev.fecha.strftime("%d/%m/%Y")}, {formatear_porcentaje(ev.ponderacion)}%)'
        (futuras if ev.fecha >= hoy else pasadas).append(item)
    if not futuras and not pasadas:
        return f'En {nombre} todas las evaluaciones configuradas tienen calificación registrada. No hay evaluaciones sin nota.'
    partes = [f'En {nombre}, tienes estas evaluaciones pendientes de calificación:']
    if futuras:
        partes.append('Programadas desde hoy: ' + '; '.join(futuras) + '.')
    if pasadas:
        partes.append('Con fecha pasada: ' + '; '.join(pasadas) + '.')
    return ' '.join(partes)


def describir_promedio(nombre, r, solo_necesaria=False):
    if 'error' in r:
        return f'En {nombre}: {r["error"]}'
    if not solo_necesaria:
        if r['nota_final'] is not None:
            return f'En {nombre}, tu nota final es {formato_nota(r["nota_final"])}.'
        if r['promedio_actual'] is None:
            return f'En {nombre} aún no tienes calificaciones registradas.'
        return f'En {nombre}, tu promedio actual es {formato_nota(r["promedio_actual"])}.'
    partes = [f'En {nombre}, la nota mínima final exigida es {formato_nota(r["nota_minima"])}.']
    if r['promedio_actual'] is None:
        partes.append('Aún no tienes calificaciones registradas.')
    if r['nota_final'] is not None:
        partes.append(f'Tu nota final es {formato_nota(r["nota_final"])}; ya tienes todas las notas registradas.')
        partes.append('Cumples el requisito de calificaciones.' if r['aprueba_por_notas'] else 'No cumples el requisito de calificaciones.')
    elif r['alcanzable'] is False:
        partes.append('No alcanzarías la nota mínima final, incluso obteniendo un 7,0 en las evaluaciones pendientes.')
    elif r['nota_necesaria'] is not None:
        partes.append(f'Necesitas promediar al menos {formato_nota(r["nota_necesaria"])} en las evaluaciones sin nota, que representan el {formato_porcentaje(r["peso_pendiente"])}% de la nota final.')
        partes.append('Esto no garantiza la aprobación del ramo; también pueden existir requisitos de asistencia u otras condiciones.')
    return ' '.join(partes)


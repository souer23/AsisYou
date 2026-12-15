from decimal import Decimal
from django.utils import timezone
from django.views.decorators.cache import never_cache
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .asistencia_calculos import calcular_asistencia
from .calculos import calcular_notas
from .models import Estudiante, Evaluacion, Inscripcion, Nota
from .asistente.respuestas import formato_nota, formato_porcentaje
from .asistente.servicio import responder_chat
from .asistente.academico.proveedor_datos import avisos_visibles
from .asistente.academico.avisos import serializar_aviso


@never_cache
@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def chat(request):
    mensaje = request.data.get("message") if hasattr(request.data, "get") else None

    if not isinstance(mensaje, str) or not mensaje.strip():
        return Response(
            {"error": "Debes enviar un mensaje válido."},
            status=400,
        )

    if len(mensaje) > 2000:
        return Response({"error": "La consulta no puede superar 2000 caracteres."}, status=400)

    try:
        estudiante = Estudiante.objects.select_related(
            "usuario", "carrera"
        ).get(usuario=request.user)
    except Estudiante.DoesNotExist:
        return Response(
            {"error": "Tu cuenta aún no tiene un perfil académico vinculado."},
            status=403,
        )

    return Response(responder_chat(estudiante, mensaje, request.session, incluir_fuentes=True))


@never_cache
@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def perfil_demo(request):
    try:
        estudiante = Estudiante.objects.select_related(
            "usuario", "carrera"
        ).get(usuario=request.user)
    except Estudiante.DoesNotExist:
        return Response(
            {"error": "Tu cuenta aún no tiene un perfil académico vinculado."},
            status=403,
        )

    inscripciones = Inscripcion.objects.filter(
        estudiante=estudiante,
        estado="Activa",
    ).select_related("seccion__asignatura")

    asignaturas = []
    promedios = []
    clases_presentes = 0
    clases_realizadas = 0
    evaluaciones_detalle = []
    asistencia_detalle = []

    hoy = timezone.localdate()

    for inscripcion in inscripciones:
        seccion = inscripcion.seccion
        notas_calc = calcular_notas(inscripcion)
        asist_calc = calcular_asistencia(inscripcion)

        promedio = notas_calc.get("promedio_actual")
        porcentaje = None

        if promedio is not None:
            promedios.append(Decimal(str(promedio)))

        if asist_calc.get("requiere_asistencia") and "error" not in asist_calc:
            actual = asist_calc.get("porcentaje_actual")
            if actual is not None:
                porcentaje = formato_porcentaje(actual) + "%"

            clases_presentes += asist_calc["clases_presentes"]
            clases_realizadas += asist_calc["clases_realizadas"]

            asistencia_detalle.append({
                "asignatura": seccion.asignatura.nombre,
                "codigo": seccion.asignatura.codigo,
                "seccion": seccion.nombre_seccion,
                "requiere_asistencia": True,
                "clases_presentes": asist_calc["clases_presentes"],
                "clases_realizadas": asist_calc["clases_realizadas"],
                "clases_restantes": asist_calc["clases_restantes"],
                "porcentaje_actual": asist_calc["porcentaje_actual"],
                "asistencia_minima": asist_calc["asistencia_minima"],
            })
        else:
            asistencia_detalle.append({
                "asignatura": seccion.asignatura.nombre,
                "codigo": seccion.asignatura.codigo,
                "seccion": seccion.nombre_seccion,
                "requiere_asistencia": False,
                "clases_presentes": 0,
                "clases_realizadas": 0,
                "clases_restantes": 0,
                "porcentaje_actual": None,
                "asistencia_minima": (
                    str(seccion.asistencia_minima)
                    if seccion.asistencia_minima is not None
                    else None
                ),
            })

        # Evaluaciones y notas por asignatura
        evaluaciones = list(
            Evaluacion.objects.filter(seccion=seccion).order_by("fecha", "id")
        )
        notas_map = {
            n.evaluacion_id: n
            for n in Nota.objects.filter(
                inscripcion=inscripcion,
                evaluacion__in=evaluaciones,
            )
        }

        evals_asignatura = []
        for ev in evaluaciones:
            nota_obj = notas_map.get(ev.id)
            cumplida = nota_obj is not None
            # La existencia de una nota no indica si se rindió una evaluación.
            estado_eval = "Calificada" if cumplida else "Pendiente"

            item_eval = {
                "id": ev.id,
                "asignatura": seccion.asignatura.nombre,
                "codigo": seccion.asignatura.codigo,
                "nombre": ev.nombre,
                "tipo": ev.tipo,
                "fecha": ev.fecha.isoformat(),
                "ponderacion": formato_porcentaje(ev.ponderacion),
                "cumplida": cumplida,
                "estado": estado_eval,
                "nota_minima": formato_nota(seccion.nota_minima),
                "calificacion": (
                    formato_nota(nota_obj.calificacion) if cumplida else None
                ),
            }
            evals_asignatura.append(item_eval)
            evaluaciones_detalle.append(item_eval)

        asignaturas.append({
            "codigo": seccion.asignatura.codigo,
            "nombre": seccion.asignatura.nombre,
            "seccion": seccion.nombre_seccion,
            "promedio": (
                formato_nota(promedio) if promedio is not None else None
            ),
            "asistencia": porcentaje,
            "nota_minima": formato_nota(seccion.nota_minima),
            "peso_calificado": (
                formato_porcentaje(notas_calc["peso_considerado"])
                if "peso_considerado" in notas_calc else None
            ),
            "evaluaciones": evals_asignatura,
        })

    promedio_general = None
    if promedios:
        promedio_general = formato_nota(sum(promedios) / len(promedios))

    asistencia_general = None
    if clases_realizadas > 0:
        asistencia_general = (
            formato_porcentaje(
                Decimal(clases_presentes) * Decimal("100") / Decimal(clases_realizadas)
            )
            + "%"
        )

    proximas = [
        {
            "fecha": ev["fecha"],
            "titulo": ev["nombre"],
            "asignatura": ev["asignatura"],
            "tipo": ev["tipo"],
        }
        for ev in evaluaciones_detalle
        if not ev["cumplida"] and ev["fecha"] >= hoy.isoformat()
    ]
    proximas.sort(key=lambda actividad: actividad["fecha"])

    usuario = estudiante.usuario
    nombre = usuario.get_full_name().strip() or usuario.username
    iniciales = "".join(parte[0].upper() for parte in nombre.split()[:2])

    return Response({
        "nombre": nombre,
        "iniciales": iniciales,
        "carrera": estudiante.carrera.nombre,
        "semestre": estudiante.semestre_actual,
        "periodos_academicos": sorted({i.seccion.periodo for i in inscripciones if i.seccion.periodo}),
        "total_asignaturas": len(asignaturas),
        "promedio_general": promedio_general,
        "asistencia_general": asistencia_general,
        "asignaturas": asignaturas,
        "evaluaciones": evaluaciones_detalle,
        "asistencias": asistencia_detalle,
        "proximas_actividades": proximas[:3],
        "avisos": [serializar_aviso(a) for a in avisos_visibles(inscripciones)],
    })

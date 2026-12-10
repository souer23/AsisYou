import unicodedata
from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .asistencia_calculos import calcular_asistencia
from .calculos import calcular_notas
from .llm import detectar_intencion, responder_reglamento
from .models import Asistencia, Clase, Estudiante, Evaluacion, Inscripcion, Nota
from .simulaciones import responder_simulacion


def normalizar_texto(texto):
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.casefold().split())


def formato_nota(valor):
    nota = Decimal(str(valor)).quantize(
        Decimal("0.1"),
        rounding=ROUND_HALF_UP,
    )
    return str(nota).replace(".", ",")


def formato_porcentaje(valor):
    porcentaje = Decimal(str(valor)).normalize()
    return format(porcentaje, "f").replace(".", ",")


def filtrar_inscripciones_por_consulta(inscripciones, consulta):
    consulta_norm = normalizar_texto(consulta)
    coincidentes = []

    for ins in inscripciones:
        nombre_norm = normalizar_texto(ins.seccion.asignatura.nombre)
        codigo_norm = normalizar_texto(ins.seccion.asignatura.codigo)
        if (nombre_norm and nombre_norm in consulta_norm) or (
            codigo_norm and codigo_norm in consulta_norm
        ):
            coincidentes.append(ins)

    if coincidentes:
        return coincidentes

    # Soporte para referencias parciales comunes (ej. "bases de datos" o "ingles")
    if "bases de datos" in consulta_norm:
        parciales = [
            ins
            for ins in inscripciones
            if "bases de datos" in normalizar_texto(ins.seccion.asignatura.nombre)
        ]
        if parciales:
            return parciales

    if "ingl" in consulta_norm:
        parciales = [
            ins
            for ins in inscripciones
            if "ingl" in normalizar_texto(ins.seccion.asignatura.nombre)
        ]
        if parciales:
            return parciales

    return list(inscripciones)


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def chat(request):
    mensaje = request.data.get("message")

    if not isinstance(mensaje, str) or not mensaje.strip():
        return Response(
            {"error": "Debes enviar un mensaje válido."},
            status=400,
        )

    try:
        estudiante = Estudiante.objects.select_related(
            "usuario", "carrera"
        ).get(usuario=request.user)
    except Estudiante.DoesNotExist:
        return Response(
            {"reply": "No encontré el perfil de estudiante asociado a tu usuario."},
            status=404,
        )

    consulta = mensaje.lower()
    consulta_norm = normalizar_texto(mensaje)
    intencion = detectar_intencion(mensaje)

    # 1. Simulaciones de notas hipotéticas
    es_simulacion = intencion == "SIMULACION" or consulta.lstrip("¿¡ ").startswith((
        "si me saco",
        "si saco",
        "si obtengo",
        "si tengo un",
        "si tuviera",
    ))

    if es_simulacion:
        respuesta = responder_simulacion(estudiante, mensaje)
        return Response({"reply": respuesta})

    inscripciones_base = Inscripcion.objects.filter(
        estudiante=estudiante,
        estado="Activa",
    ).select_related("seccion__asignatura")

    # 2. Consultas sobre asistencia
    if intencion == "ASISTENCIA" or any(
        palabra in consulta
        for palabra in ["asist", "clase", "faltas", "70%"]
    ):
        inscripciones = filtrar_inscripciones_por_consulta(
            inscripciones_base, consulta
        )
        respuestas = []

        for inscripcion in inscripciones:
            resultado = calcular_asistencia(inscripcion)

            if "error" in resultado:
                respuestas.append(
                    f"{inscripcion.seccion.asignatura.nombre}: {resultado['error']}"
                )
                continue

            nombre = resultado["asignatura"]

            if not resultado["requiere_asistencia"]:
                respuestas.append(
                    f"{nombre}: Esta sección no exige un porcentaje mínimo de asistencia."
                )
                continue

            presentes = resultado["clases_presentes"]
            realizadas = resultado["clases_realizadas"]
            restantes = resultado["clases_restantes"]
            actual = resultado["porcentaje_actual"]
            maximo = resultado["porcentaje_maximo"]
            minimo = resultado["asistencia_minima"]
            necesarias = resultado["clases_necesarias"]
            alcanzable = resultado["alcanzable"]

            texto = f"{nombre}\n"

            if actual is not None:
                texto += (
                    f"Asistencia actual: {formato_porcentaje(actual)}% "
                    f"({presentes} de {realizadas} clases).\n"
                )
            else:
                texto += "Aún no hay clases realizadas.\n"

            texto += (
                f"Clases restantes: {restantes}\n"
                f"Asistencia mínima: {formato_porcentaje(minimo)}%\n"
            )

            if maximo is not None:
                texto += (
                    f"Si asistes a todas las clases restantes, alcanzarías un "
                    f"{formato_porcentaje(maximo)}%.\n"
                )

            if alcanzable:
                if necesarias == 0:
                    texto += (
                        "Ya tienes suficientes asistencias para cumplir el mínimo "
                        "al finalizar las clases programadas."
                    )
                else:
                    texto += (
                        f"Necesitas asistir al menos a {necesarias} de las "
                        f"{restantes} clases restantes para cumplir el requisito."
                    )
            else:
                texto += (
                    "Aunque asistas a todas las clases restantes, no alcanzarías "
                    "el mínimo exigido."
                )

            respuestas.append(texto)

        return Response({
            "reply": "\n\n".join(respuestas)
            if respuestas
            else "No encontré asignaturas inscritas."
        })

    # 3. Consultas sobre promedios y notas necesarias
    if intencion == "PROMEDIO" or any(
        palabra in consulta
        for palabra in ["promedio", "necesit", "aprobar", "me falta"]
    ):
        inscripciones = filtrar_inscripciones_por_consulta(
            inscripciones_base, consulta
        )
        respuestas = []

        for inscripcion in inscripciones:
            resultado = calcular_notas(inscripcion)

            if "error" in resultado:
                respuestas.append(
                    f"{inscripcion.seccion.asignatura.nombre}: {resultado['error']}"
                )
                continue

            nombre = resultado["asignatura"]
            promedio = resultado["promedio_actual"]
            pendiente = resultado["peso_pendiente"]
            necesaria = resultado["nota_necesaria"]

            if promedio is None:
                texto = f"{nombre}: Aún no tienes notas."
            else:
                texto = (
                    f"{nombre}\n"
                    f"Promedio actual: {formato_nota(promedio)}\n"
                )

                if necesaria is not None:
                    texto += (
                        f"Tienes pendiente el {formato_porcentaje(pendiente)}% "
                        f"de las evaluaciones.\n"
                        f"Necesitas promediar al menos {formato_nota(necesaria)} "
                        f"en las evaluaciones restantes para alcanzar la nota mínima."
                    )
                elif resultado["alcanzable"] is False:
                    texto += (
                        "Con las notas pendientes ya no alcanzas la nota mínima, "
                        "incluso obteniendo un 7,0."
                    )
                elif resultado["nota_final"] is not None:
                    texto += (
                        f"Nota final: {formato_nota(resultado['nota_final'])}."
                    )

            respuestas.append(texto)

        return Response({
            "reply": "\n\n".join(respuestas)
            if respuestas
            else "No encontré asignaturas inscritas."
        })

    # 4. Consultas sobre calificaciones individuales
    if intencion == "NOTAS" or "nota" in consulta:
        inscripciones = filtrar_inscripciones_por_consulta(
            inscripciones_base, consulta
        )
        respuesta = ["Estas son tus calificaciones:"]

        for inscripcion in inscripciones:
            asignatura = inscripcion.seccion.asignatura.nombre
            respuesta.append(f"\n{asignatura}:")

            evaluaciones = Evaluacion.objects.filter(
                seccion=inscripcion.seccion
            ).order_by("fecha", "id")

            notas_por_eval = {
                n.evaluacion_id: n
                for n in Nota.objects.filter(
                    inscripcion=inscripcion,
                    evaluacion__in=evaluaciones,
                )
            }

            for evaluacion in evaluaciones:
                nota = notas_por_eval.get(evaluacion.id)
                if nota is not None:
                    calificacion = formato_nota(nota.calificacion)
                    estado_eval = "Cumplida"
                else:
                    calificacion = "Pendiente"
                    estado_eval = "Pendiente"

                respuesta.append(
                    f"{evaluacion.nombre}: {calificacion} [{estado_eval}] "
                    f"({formato_porcentaje(evaluacion.ponderacion)}% de ponderación)"
                )

        if len(respuesta) == 1:
            respuesta.append("No hay asignaturas inscritas.")

        return Response({"reply": "\n".join(respuesta)})

    # 5. Consultas sobre reglamentos, normativas, trámites y solicitudes
    es_reglamento = intencion == "REGLAMENTO" or any(
        palabra in consulta_norm
        for palabra in [
            "reglamento",
            "normativa",
            "justificar",
            "justificacion",
            "solicitud",
            "solicitudes",
            "beneficio",
            "beneficios",
            "plazo",
            "plazos",
            "certificado",
            "protocolo",
            "guia",
            "tramite",
            "tramites",
        ]
    )

    if es_reglamento:
        resultado_rag = responder_reglamento(mensaje)
        return Response({
            "reply": resultado_rag["respuesta"],
            "fuentes": resultado_rag["fuentes"],
        })

    return Response({
        "reply": (
            "¡Hola! Soy AsisYou. Puedes preguntarme por tus notas, "
            "promedios, asistencia, simular una evaluación o consultar reglamentos."
        )
    })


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
            {"error": "No encontré el perfil de estudiante asociado a tu usuario."},
            status=404,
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
            estado_eval = (
                "Cumplida"
                if cumplida
                else ("Atrasada" if ev.fecha < hoy else "Pendiente")
            )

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
        "total_asignaturas": len(asignaturas),
        "promedio_general": promedio_general,
        "asistencia_general": asistencia_general,
        "asignaturas": asignaturas,
        "evaluaciones": evaluaciones_detalle,
        "asistencias": asistencia_detalle,
        "proximas_actividades": proximas[:3],
    })

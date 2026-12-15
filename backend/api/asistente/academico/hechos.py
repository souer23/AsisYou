"""Resultado con hechos tipados y respaldo de texto, sin acceso al ORM."""
class ResultadoPromedio(str):
    def __new__(cls, texto, nombre, calculo, solo_necesaria, detalle='', pendientes=''):
        obj = super().__new__(cls, texto)
        obj.nombre = nombre
        obj.calculo = dict(calculo)
        obj.solo_necesaria = solo_necesaria
        obj.detalle_notas = detalle
        obj.pendientes = pendientes
        return obj

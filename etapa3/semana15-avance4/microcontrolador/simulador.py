"""Simulador del microcontrolador BookVerse (solo biblioteca estandar).

Genera lecturas plausibles (temperatura, humedad, conteo de personas) y las
envia a POST /api/lecturas, para la demo sin hardware.

Las funciones puras (generar_valor, construir_payload, generar_secuencia_fechas,
generar_lote) no realizan E/S y son las que cubren los tests. Las funciones de
E/S (obtener_sensores, enviar_lectura, ejecutar) usan urllib.
"""

import argparse
import json
import random
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta

FORMATO_FECHA = "%Y-%m-%dT%H:%M:%S"
URL_POR_DEFECTO = "http://127.0.0.1:5000"
TIMEOUT_SEGUNDOS = 5

# Rangos normales (inclusive) y de anomalia (fuera del rango normal) por tipo.
RANGOS_NORMALES = {
    "TEMPERATURA": (18.0, 24.0),
    "HUMEDAD": (40.0, 60.0),
    "CONTEO_PERSONAS": (0, 150),
}
ANOMALIAS = {
    "TEMPERATURA": [(-5.0, 17.9), (24.1, 35.0)],
    "HUMEDAD": [(10.0, 39.9), (60.1, 95.0)],
    "CONTEO_PERSONAS": [(151, 200)],
}


# ---------- funciones puras ----------

def generar_valor(tipo, rng, anomalia=False):
    """Devuelve un valor plausible para el tipo de sensor, o uno fuera de rango si anomalia."""
    if tipo not in RANGOS_NORMALES:
        raise ValueError(f"Tipo de sensor desconocido: {tipo}")

    if anomalia:
        minimo, maximo = rng.choice(ANOMALIAS[tipo])
    else:
        minimo, maximo = RANGOS_NORMALES[tipo]

    if tipo == "CONTEO_PERSONAS":
        return rng.randint(int(minimo), int(maximo))
    return round(rng.uniform(minimo, maximo), 1)


def construir_payload(sensor_id, valor, fecha):
    """Arma el cuerpo JSON que espera POST /api/lecturas."""
    return {
        "sensor_id": sensor_id,
        "valor": valor,
        "fecha_hora": fecha.strftime(FORMATO_FECHA),
    }


def generar_secuencia_fechas(inicio, ciclos):
    """Una lectura por hora, ordenadas, desde `inicio`."""
    return [inicio + timedelta(hours=i) for i in range(ciclos)]


def generar_lote(sensores, fecha, probabilidad, rng):
    """Payloads de un ciclo: un valor por sensor, con anomalia segun la probabilidad."""
    lote = []
    for sensor in sensores:
        anomalia = rng.random() < probabilidad
        valor = generar_valor(sensor["tipo"], rng, anomalia=anomalia)
        lote.append(construir_payload(sensor["id"], valor, fecha))
    return lote


def parsear_argumentos(argv):
    parser = argparse.ArgumentParser(
        description="Simula el microcontrolador enviando lecturas a la API de BookVerse."
    )
    parser.add_argument("--url", default=URL_POR_DEFECTO,
                        help="URL base del servidor (default: %(default)s)")
    parser.add_argument("--ciclos", type=_entero_positivo, default=24,
                        help="numero de ciclos; un ciclo = una lectura por sensor (default: %(default)s)")
    parser.add_argument("--intervalo", type=float, default=0,
                        help="segundos entre ciclos (default: %(default)s)")
    parser.add_argument("--inicio", type=_fecha, default=None,
                        help="fecha/hora de la primera lectura, formato YYYY-MM-DDTHH:MM:SS "
                             "(default: hace <ciclos> horas, redondeado a la hora)")
    parser.add_argument("--anomalias", type=_probabilidad, default=0.1,
                        help="probabilidad de un valor fuera de rango (default: %(default)s)")
    parser.add_argument("--seed", type=int, default=None,
                        help="semilla para repetir la misma secuencia de valores")
    return parser.parse_args(argv)


def _entero_positivo(texto):
    valor = int(texto)
    if valor < 1:
        raise argparse.ArgumentTypeError("debe ser mayor o igual a 1")
    return valor


def _probabilidad(texto):
    valor = float(texto)
    if not 0.0 <= valor <= 1.0:
        raise argparse.ArgumentTypeError("debe estar entre 0 y 1")
    return valor


def _fecha(texto):
    try:
        return datetime.strptime(texto, FORMATO_FECHA)
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"formato invalido, use YYYY-MM-DDTHH:MM:SS ({error})")


# ---------- E/S ----------

def obtener_sensores(url):
    with urllib.request.urlopen(url.rstrip("/") + "/api/sensores", timeout=TIMEOUT_SEGUNDOS) as respuesta:
        return json.loads(respuesta.read().decode("utf-8"))


def enviar_lectura(url, payload):
    """Devuelve uno de: creadas, duplicadas, rechazadas, errores_red."""
    cuerpo = json.dumps(payload).encode("utf-8")
    peticion = urllib.request.Request(
        url.rstrip("/") + "/api/lecturas",
        data=cuerpo,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(peticion, timeout=TIMEOUT_SEGUNDOS) as respuesta:
            return "creadas" if respuesta.status == 201 else "rechazadas"
    except urllib.error.HTTPError as error:
        # HTTPError es subclase de URLError: se captura primero.
        return "duplicadas" if error.code == 409 else "rechazadas"
    except (urllib.error.URLError, OSError):
        return "errores_red"


def imprimir_resumen(resumen, salida=print):
    salida("Resumen de la simulacion:")
    salida(f"  creadas: {resumen['creadas']}")
    salida(f"  duplicadas: {resumen['duplicadas']}")
    salida(f"  rechazadas: {resumen['rechazadas']}")
    salida(f"  errores de red: {resumen['errores_red']}")


def ejecutar(url, ciclos, intervalo, inicio, anomalias, seed, dormir=time.sleep, salida=print):
    rng = random.Random(seed)
    sensores = obtener_sensores(url)
    fechas = generar_secuencia_fechas(inicio, ciclos)
    resumen = {"creadas": 0, "duplicadas": 0, "rechazadas": 0, "errores_red": 0}

    for indice, fecha in enumerate(fechas):
        for payload in generar_lote(sensores, fecha, anomalias, rng):
            resumen[enviar_lectura(url, payload)] += 1
        if intervalo > 0 and indice < len(fechas) - 1:
            dormir(intervalo)

    imprimir_resumen(resumen, salida)
    return resumen


def main(argv=None):
    args = parsear_argumentos(sys.argv[1:] if argv is None else argv)
    inicio = args.inicio or (
        datetime.now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=args.ciclos)
    )
    try:
        ejecutar(args.url, args.ciclos, args.intervalo, inicio, args.anomalias, args.seed)
    except OSError as error:
        print(f"No se pudo obtener los sensores de {args.url}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

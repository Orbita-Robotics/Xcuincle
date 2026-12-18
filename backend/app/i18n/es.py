"""User-facing Spanish strings. Single place so they can be translated later."""

ERRORS = {
    "forbidden_action": "La acción «{action}» no está permitida.",
    "unknown_action": "No conozco la acción «{action}».",
    "unknown_gesture": "No conozco el truco «{name}».",
    "bad_robot": "Este robot no está soportado: «{robot}».",
    "step_too_long": "Este paso dura {seconds:g} s; el máximo es {max:g} s.",
    "program_too_long": "El programa dura {seconds:g} s; el máximo es {max:g} s.",
    "repeat_too_many": "Repetir {times} veces es demasiado; el máximo es {max}.",
    "repeat_too_few": "Repetir debe ser al menos 1 vez.",
    "too_deep": "Hay demasiados bloques anidados; el máximo es {max} niveles.",
    "bad_seconds": "Los segundos deben ser mayores que 0.",
    "bad_light": "La luz debe estar entre 0 y 10.",
    "duplicate_id": "Hay dos bloques con el mismo id «{id}».",
    "empty_phrase": "La frase de voz no puede estar vacía.",
    "bad_param": "Falta o es inválido el parámetro «{param}».",
}

# Robot / driver errors shown to the operator. Keys are SDK RPC and sport error codes.
ROBOT_ERRORS = {
    3102: "No se pudo enviar el comando al robot. Revisa el cable de red.",
    3103: "El robot no reconoce ese comando (versión del SDK).",
    3104: "El robot no respondió a tiempo. Revisa la conexión.",
    3105: "La respuesta del robot no corresponde al comando.",
    3202: "El robot tuvo un error interno.",
    3203: "Este robot no tiene implementado ese comando.",
    3204: "El robot rechazó los parámetros del comando.",
    3205: "Otro control tiene el mando del robot.",
    4201: "El robot tardó demasiado en responder.",
    4202: "El modo de movimiento del robot no está iniciado.",
}
ROBOT_UNKNOWN_CODE = "El robot devolvió el error {code}."
ROBOT_NOT_CONNECTED = "El robot no está conectado."
ROBOT_SDK_MISSING = "Falta instalar el SDK de Unitree en esta computadora."
ROBOT_CONNECT_FAILED = "No se pudo iniciar la conexión con el robot ({detail})."
ROBOT_FORBIDDEN_GESTURE = "El truco «{name}» no está permitido."

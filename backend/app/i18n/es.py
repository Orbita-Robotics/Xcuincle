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

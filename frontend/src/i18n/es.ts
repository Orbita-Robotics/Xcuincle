// User-facing Spanish strings. Single place so they can be translated later.
export const es = {
  appTitle: "RoboBloques",
} as const;

export const blocks = {
  categories: {
    events: "Eventos",
    body: "Cuerpo",
    tricks: "Trucos",
    voice: "Voz",
    light: "Luz",
    control: "Control",
  },
  onStart: "al empezar",
  onVoice: "cuando oiga %1",
  standUp: "ponerse de pie",
  sitDown: "sentarse",
  walk: "caminar %1 durante %2 s",
  turn: "girar a la %1 durante %2 s",
  gesture: "hacer truco %1",
  setLight: "luz al nivel %1",
  playSound: "sonido %1",
  repeat: "repetir %1 veces",
  wait: "esperar %1 s",
  directions: {
    forward: "adelante",
    backward: "atrás",
    left: "izquierda",
    right: "derecha",
  },
  gestures: {
    hello: "saludar",
    stretch: "estirarse",
    content: "contento",
    heart: "corazón",
    dance1: "baile 1",
    dance2: "baile 2",
  },
  sounds: {
    ladrido_sofi: "ladrido",
    saludo: "saludo",
  },
} as const;

export const ui = {
  editorTitle: "Arma tu programa",
  teamName: "Nombre del equipo",
  programName: "Nombre del programa",
  defaultProgramName: "Mi programa",
  validate: "Revisar",
  sendToOperator: "Enviar al operador",
  valid: "Todo bien, el programa es válido.",
  sent: "¡Enviado! El operador lo va a revisar.",
  backendDown: "No se pudo conectar con el robot. Avísale al operador.",
  errorsFound: "Hay cosas por corregir en los bloques marcados.",
  preview: "Vista previa",
  play: "Ver en la vista previa",
  stopPreview: "Detener",
} as const;

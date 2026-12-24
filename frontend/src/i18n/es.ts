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

export const views = {
  tabs: { preview: "Vista previa", tree: "Árbol", flowchart: "Diagrama" },
  start: "Inicio",
  end: "Fin",
  onStart: "Al empezar",
  onVoice: (phrase: string) => `Cuando oiga «${phrase}»`,
  repeatQuestion: (n: number) => `¿Ya repetí ${n} veces?`,
  yes: "Sí",
  no: "No",
  repeatTree: (n: number) => `Repetir ${n} veces`,
  standUp: "Ponerse de pie",
  sitDown: "Sentarse",
  walk: (dir: string, s: number) => `Caminar ${dir} ${s} s`,
  turn: (dir: string, s: number) => `Girar a la ${dir} ${s} s`,
  gesture: (name: string) => `Truco: ${name}`,
  setLight: (n: number) => `Luz nivel ${n}`,
  playSound: (name: string) => `Sonido: ${name}`,
  wait: (s: number) => `Esperar ${s} s`,
  emptyProgram: "Todavía no hay bloques.",
} as const;

export const operator = {
  title: "Operador",
  queue: "Cola de programas",
  emptyQueue: "Aún no hay programas.",
  approve: "Aprobar",
  reject: "Rechazar",
  run: "Ejecutar",
  stop: "DETENER",
  voiceMode: "Modo voz",
  checklistTitle: "Lista de seguridad (4/4 para ejecutar)",
  checklist: [
    "El piso está seco",
    "Hay una zona de 2 m libre",
    "La batería está arriba de 30 %",
    "Nadie está frente al robot",
  ],
  checklistProgress: (n: number) => `${n}/4`,
  connected: "Conectado",
  disconnected: "Sin conexión",
  estopBanner: "PARO ACTIVADO",
  select: "Selecciona un programa de la cola.",
  status: {
    pending: "Pendiente",
    approved: "Aprobado",
    rejected: "Rechazado",
    running: "En ejecución",
    done: "Terminado",
    failed: "Falló",
    cancelled: "Cancelado",
  },
} as const;

export const voiceUi = {
  title: "Control por voz",
  start: "Activar micrófono",
  stop: "Apagar micrófono",
  unsupported: "Este navegador no soporta reconocimiento de voz. Usa Chrome en el celular.",
  listening: "Escuchando…",
  heard: (t: string) => `Escuché: «${t}»`,
  matched: "¡Entendido!",
  notMatched: "No reconocí ningún comando.",
  voiceOff: "El operador no ha activado el modo voz.",
  busy: "El robot está ocupado.",
} as const;

export const shell = {
  brand: "RoboBloques",
  tagline: "Taller de robótica",
  editor: "Editor",
  operator: "Operador",
  voice: "Voz",
  yourProgram: "Tu programa",
  battery: "Batería",
  position: "Posición",
  mode: "Modo",
} as const;

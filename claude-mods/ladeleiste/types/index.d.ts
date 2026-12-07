export type AufgabenStatus = 'pending' | 'in_progress' | 'completed'

export type Aufgabe = {
  id: string
  titel: string
  aktiv: string
  status: AufgabenStatus
}

export type Zustand = 'bereit' | 'arbeitet' | 'fertig' | 'abgebrochen' | 'fehler'

export type Stand = {
  zustand: Zustand
  aufgaben: Aufgabe[]
  /** Beginn und Ende des Zugs in $.clock.now()-Millisekunden */
  start: number
  ende: number
  taetigkeit: string
  dateien: string[]
  werkzeuge: number
}

declare module 'claude-code' {
  interface PluginState {
    ladeleiste: { stand: Stand; jetzt: number }
  }
}

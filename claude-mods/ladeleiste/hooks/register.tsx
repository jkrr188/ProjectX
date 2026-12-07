// Ladeleiste: eine Zeile über der Eingabe, die zeigt, wie weit Claude mit der Arbeit ist.
// Fortschritt = erledigte Aufgaben der Aufgabenliste (TaskCreate/TaskUpdate oder TodoWrite).
// Dazu: was gerade passiert, wie viele Dateien geändert wurden und wie lange der Zug schon läuft.
import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { Aufgabe, AufgabenStatus, Stand } from '../types'

const LEER: Stand = {
  zustand: 'bereit',
  aufgaben: [],
  start: 0,
  ende: 0,
  taetigkeit: '',
  dateien: [],
  werkzeuge: 0,
}

const stand = atom({ plugin: 'ladeleiste', key: 'stand' } as const, LEER)
const jetzt = atom({ plugin: 'ladeleiste', key: 'jetzt' } as const, 0)

const SCHREIBEND = new Set(['Edit', 'Write', 'NotebookEdit', 'MultiEdit'])

const dateiname = (pfad: unknown) =>
  typeof pfad === 'string' ? pfad.split('/').filter(Boolean).pop() ?? pfad : ''

const kuerzen = (text: string, max = 48) =>
  text.length > max ? `${text.slice(0, max - 1)}…` : text

/** Was ein Werkzeugaufruf gerade tut, in wenigen Worten. */
export const taetigkeitVon = (e: Record<string, unknown>): string => {
  const tool = String(e.tool)
  switch (tool) {
    case 'Edit':
    case 'MultiEdit':
    case 'Write':
    case 'NotebookEdit':
      return `schreibt ${dateiname(e.file_path ?? e.notebook_path)}`
    case 'Read':
      return `liest ${dateiname(e.file_path)}`
    case 'Bash':
      return `führt aus: ${kuerzen(String(e.description || e.command || ''))}`
    case 'Grep':
    case 'Glob':
      return 'sucht im Code'
    case 'Agent':
    case 'Task':
      return `Unteragent: ${kuerzen(String(e.description || ''))}`
    case 'WebSearch':
    case 'WebFetch':
      return 'recherchiert im Netz'
    case 'TaskCreate':
    case 'TaskUpdate':
    case 'TodoWrite':
    case 'TaskList':
    case 'TaskGet':
      return 'plant Aufgaben'
    default:
      return tool.startsWith('mcp__') ? `nutzt ${tool.split('__').pop()}` : tool
  }
}

/** Fortschritt aus der Aufgabenliste: erledigt / gesamt. */
export const fortschritt = (aufgaben: readonly Aufgabe[]) => ({
  erledigt: aufgaben.filter(a => a.status === 'completed').length,
  gesamt: aufgaben.length,
})

/** Dauer als m:ss bzw. h:mm:ss. */
export const dauer = (ms: number) => {
  const s = Math.max(0, Math.floor(ms / 1000))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const ss = String(s % 60).padStart(2, '0')
  return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${m}:${ss}`
}

export const register: Register = on => {
  // Sekundentakt für die Laufzeit – schreibt nur, solange ein Zug läuft.
  on('session.start', async ($, e, next) => {
    $.clock.every(1000, async () => {
      const s = await read($, stand)
      if (s.zustand === 'arbeitet') {
        const t = await $.clock.now()
        await update($, jetzt, () => t)
      }
    })
    return next(e)
  })

  on('turn.start', async ($, e, next) => {
    if (e.agentId === undefined) {
      const t = await $.clock.now()
      await update($, stand, (s): Stand => {
        const alleFertig = s.aufgaben.length > 0 && s.aufgaben.every(a => a.status === 'completed')
        return {
          ...s,
          zustand: 'arbeitet',
          aufgaben: alleFertig ? [] : s.aufgaben,
          start: t,
          ende: 0,
          taetigkeit: 'denkt nach',
          dateien: [],
          werkzeuge: 0,
        }
      })
      await update($, jetzt, () => t)
    }
    return next(e)
  })

  on('tool.call', async ($, e, next) => {
    const hauptagent = e.agentId === undefined
    if (hauptagent) {
      const taetigkeit = taetigkeitVon(e as unknown as Record<string, unknown>)
      const pfad = SCHREIBEND.has(e.tool)
        ? String((e as { file_path?: string; notebook_path?: string }).file_path ??
            (e as { notebook_path?: string }).notebook_path ?? '')
        : ''
      await update($, stand, (s): Stand => ({
        ...s,
        taetigkeit,
        werkzeuge: s.werkzeuge + 1,
        dateien: pfad && !s.dateien.includes(pfad) ? [...s.dateien, pfad] : s.dateien,
      }))
    }

    const r = await next(e)
    if (r.deny !== undefined || r.isError) return r

    // Aufgabenliste mitschreiben – auch die von Unteragenten, denn die Liste ist eine.
    if (e.tool === 'TaskCreate') {
      const id = (r.result as { task?: { id?: string } } | undefined)?.task?.id
      if (id) {
        await update($, stand, (s): Stand => ({
          ...s,
          aufgaben: [
            ...s.aufgaben.filter(a => a.id !== id),
            { id, titel: e.subject, aktiv: e.activeForm ?? '', status: 'pending' },
          ],
        }))
      }
    } else if (e.tool === 'TaskUpdate') {
      await update($, stand, (s): Stand => ({
        ...s,
        aufgaben:
          e.status === 'deleted'
            ? s.aufgaben.filter(a => a.id !== e.taskId)
            : s.aufgaben.map(a =>
                a.id !== e.taskId
                  ? a
                  : {
                      ...a,
                      titel: e.subject ?? a.titel,
                      aktiv: e.activeForm ?? a.aktiv,
                      status: (e.status as AufgabenStatus | undefined) ?? a.status,
                    },
              ),
      }))
    } else if (e.tool === 'TodoWrite') {
      await update($, stand, (s): Stand => ({
        ...s,
        aufgaben: e.todos.map((t, i): Aufgabe => ({
          id: `todo-${i}`,
          titel: t.content,
          aktiv: t.activeForm,
          status: t.status as AufgabenStatus,
        })),
      }))
    }
    return r
  })
    // Fehler in der Leiste dürfen nie einen Werkzeugaufruf aufhalten.
    .catch(($, e, next) => next(e))

  on('turn.complete', async ($, e, next) => {
    if (e.agentId === undefined) {
      const t = await $.clock.now()
      await update($, stand, (s): Stand => ({
        ...s,
        zustand: e.reason === 'answer' ? 'fertig' : e.reason === 'aborted' ? 'abgebrochen' : 'fehler',
        ende: t,
        taetigkeit: '',
      }))
    }
    return next(e)
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)

    const s = await read($, stand)
    const t = await read($, jetzt)
    const { Box, Text, Progress } = $.ui.resolve(e)
    const { erledigt, gesamt } = fortschritt(s.aufgaben)
    const aktuell = s.aufgaben.find(a => a.status === 'in_progress')
    const laeuft = s.zustand === 'arbeitet'

    const zeit = s.start === 0 ? '' : dauer((laeuft ? Math.max(t, s.start) : s.ende) - s.start)
    const kopf =
      s.zustand === 'bereit' ? 'Bereit'
      : laeuft ? 'Arbeitet'
      : s.zustand === 'fertig' ? 'Fertig'
      : s.zustand === 'abgebrochen' ? 'Abgebrochen'
      : 'Fehler'
    const farbe =
      laeuft ? 'claude' : s.zustand === 'fertig' ? 'success' : s.zustand === 'bereit' ? 'subtle' : 'error'

    const was = laeuft
      ? aktuell ? (aktuell.aktiv || aktuell.titel) : s.taetigkeit
      : ''
    const details = [
      was && kuerzen(was, 60),
      s.dateien.length > 0 && `${s.dateien.length} ${s.dateien.length === 1 ? 'Datei' : 'Dateien'}`,
      zeit,
    ].filter(Boolean).join('  ·  ')

    // Ohne Aufgabenliste läuft die Leiste ohne bekanntes Ende (Drehsymbol);
    // ist der Zug vorbei, steht sie voll bzw. leer.
    const wert = gesamt > 0 ? erledigt : laeuft ? undefined : s.zustand === 'fertig' ? 1 : 0
    const max = gesamt > 0 ? gesamt : 1
    const zahl = gesamt > 0 ? `${erledigt}/${gesamt}` : undefined

    return (
      <Box flexDirection="row" gap={2} alignItems="center">
        <Text color={farbe} weight="semibold">{kopf}</Text>
        <Box width={36}>
          <Progress
            label={gesamt > 0 ? 'Aufgaben' : laeuft ? 'läuft' : 'Fortschritt'}
            value={wert}
            max={max}
            valueText={zahl}
            color={farbe}
          />
        </Box>
        {details ? <Text dimColor wrap="truncate-end">{details}</Text> : null}
      </Box>
    )
  })
}

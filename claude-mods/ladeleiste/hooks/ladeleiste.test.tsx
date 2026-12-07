import { expect, test } from 'claude-code/testing'

import { dauer, fortschritt, taetigkeitVon } from './register'

const BAND = {
  plugin: 'ladeleiste',
  component: 'AbovePrompt',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: true,
    maxRows: 10,
    bodyColumns: 120,
    scroll: { offset: 0, bodyRows: 10 },
    view: {},
  },
} as const

test('Hilfsfunktionen', async () => {
  expect(dauer(0)).toBe('0:00')
  expect(dauer(84_000)).toBe('1:24')
  expect(dauer(3_725_000)).toBe('1:02:05')
  expect(fortschritt([])).toEqual({ erledigt: 0, gesamt: 0 })
  expect(taetigkeitVon({ tool: 'Write', file_path: '/a/b/spieler.gd' })).toBe('schreibt spieler.gd')
  expect(taetigkeitVon({ tool: 'Bash', command: 'ls', description: 'Dateien auflisten' })).toBe(
    'führt aus: Dateien auflisten',
  )
})

test('die Leiste zählt erledigte Aufgaben, auf jeder Oberfläche', async ($, on) => {
  // Stellvertreter für die Engine: TaskCreate antwortet mit einer neuen ID.
  let n = 0
  on('tool.call', (_, e) =>
    e.tool === 'TaskCreate'
      ? { result: { task: { id: String(++n), subject: e.subject } } }
      : { result: {} },
  )

  await $.tool.call({ tool: 'TaskCreate', subject: 'Spieler', description: 'x', activeForm: 'Baut Spieler' })
  await $.tool.call({ tool: 'TaskCreate', subject: 'Waffe', description: 'y' })
  await $.tool.call({ tool: 'TaskUpdate', taskId: '1', status: 'completed' })
  await $.tool.call({ tool: 'Write', file_path: '/p/spieler.gd', content: '' })

  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
    const ui = await $.ui.mount({ ...BAND, surface })
    // Mobil bleibt der Fortschritt ein eigenes Element, sonst wird er als Text gezeichnet.
    const leiste = (await ui.find({ type: 'Progress' })) ?? (await ui.find({ type: 'Text', text: /Aufgaben/ }))
    expect(leiste?.text).toBe('Aufgaben 1/2')
    expect((await ui.find({ type: 'Text', text: /Datei/ }))?.text).toContain('1 Datei')
    await ui.unmount()
  }
})

test('TodoWrite ersetzt die Liste, gelöschte Aufgaben zählen nicht', async ($, on) => {
  on('tool.call', () => ({ result: {} }))
  await $.tool.call({
    tool: 'TodoWrite',
    todos: [
      { content: 'a', status: 'completed', activeForm: 'A' },
      { content: 'b', status: 'completed', activeForm: 'B' },
      { content: 'c', status: 'in_progress', activeForm: 'C' },
    ],
  })
  await $.tool.call({ tool: 'TaskUpdate', taskId: 'todo-0', status: 'deleted' })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /Aufgaben/ }))?.text).toContain('1/2')
  await ui.unmount()
})

test('eine Umfrage hat Vorrang', async ($, on) => {
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)
    return <Text>engine</Text>
  })
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop', props: { ...BAND.props, hasSurvey: true } })
  expect((await ui.find({ type: 'Text' }))?.text).toBe('engine')
  await ui.unmount()
})

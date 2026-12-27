/**
 * The Vouchers page for the Hermes Webapp and Hermes Desktop.
 *
 * Hermes loads this file as it is, without a build step: plain ESM, no JSX, and only the three imports
 * below exist. All data comes from dashboard/plugin_api.py through ctx.rest.
 */

import {
  Badge,
  Button,
  Checkbox,
  ConfirmDialog,
  CopyButton,
  EmptyState,
  ErrorState,
  host,
  Input,
  Loader,
  PALETTE_AREA,
  queryClient,
  ROUTES_AREA,
  SearchField,
  SegmentedControl,
  SIDEBAR_NAV_AREA,
  Textarea,
  usePluginI18n,
  useQuery,
  useValue
} from '@hermes/plugin-sdk'
import { createElement as h, Fragment, useEffect, useRef, useState } from 'react'

const ID = 'vouchers'
const KINDS = ['voucher', 'coupon', 'gift_card', 'loyalty_card']
const STATUSES = ['active', 'used', 'archived']
const BARCODES = {
  qr: 'QR', ean13: 'EAN-13', ean8: 'EAN-8', code128: 'Code 128', code39: 'Code 39', itf: 'ITF', aztec: 'Aztec',
  datamatrix: 'Data Matrix', pdf417: 'PDF417'
}
const IMAGE_TYPES = 'image/jpeg,image/png,image/webp'
const FRAME_WIDTH = 1280
const FRAME_PAUSE_MS = 250

/** The plugin context, set once in register(). */
let hermes

// --- Texts ---------------------------------------------------------------------------------------

const en = {
  locale: 'en-GB',
  title: 'Vouchers',
  search: 'Search',
  add: 'Add',
  scan: 'Scan',
  all: 'All',
  back: 'Back',
  cancel: 'Cancel',
  save: 'Save',
  edit: 'Edit',
  close: 'Close',
  optional: 'optional',
  loadFailed: 'The vouchers could not be loaded',
  empty: 'Nothing here yet',
  emptyHint: 'Scan a voucher with the camera, or type it in.',
  noMatch: 'No matches',
  kind_voucher: 'Voucher',
  kind_coupon: 'Coupon',
  kind_gift_card: 'Gift card',
  kind_loyalty_card: 'Loyalty card',
  status_active: 'Active',
  status_used: 'Used',
  status_archived: 'Archived',
  expired: 'Expired',
  expiresToday: 'Today',
  expiresIn: days => (days === 1 ? '1 day left' : `${days} days left`),
  validUntil: 'Valid until',
  field_kind: 'Kind',
  field_name: 'Name',
  field_merchant: 'Shop',
  field_code: 'Code',
  field_code_type: 'Barcode',
  field_pin: 'PIN',
  field_value: 'Value',
  field_opening: 'Balance',
  field_currency: 'Currency',
  field_discount: 'Discount, e.g. 20 %',
  field_expires_on: 'Valid until',
  field_notes: 'Notes',
  code_none: 'No barcode, text only',
  code_other: 'Other (shows the photo)',
  newItem: 'New item',
  editItem: 'Edit item',
  scanCamera: 'Scan with camera',
  scanPhoto: 'From photo',
  scanHint: 'Hold the barcode in front of the camera.',
  scanInsecure: 'Live scanning needs HTTPS. Photos work without it.',
  scanDenied: 'The camera is not available. Allow access in the browser, or use a photo.',
  scanNone: 'No barcode found. Try a sharper, closer photo, or type the code.',
  scanChoose: 'Several barcodes found. Which one is it?',
  scanFound: 'Code read. Check it before you save.',
  scanOther: 'This barcode cannot be redrawn, so its photo is kept and shown instead.',
  otherNeedsPhoto: 'This barcode type needs a photo. Scan it or add one.',
  photoAttached: 'The photo is saved with the item.',
  saved: 'Saved',
  photoFailed: reason => `The item is saved, but its photo is not: ${reason}`,
  balance: 'Balance',
  payment: 'Payment',
  top_up: 'Top-up',
  correction: 'Correction',
  opening: 'Opening balance',
  amount: 'Amount',
  note: 'Note',
  record: 'Record',
  history: 'Transactions',
  showPin: 'Show PIN',
  hidePin: 'Hide PIN',
  files: 'Photos and files',
  addFile: 'Add file',
  open: 'Open',
  remove: 'Remove',
  removeFile: 'Remove this file?',
  markUsed: 'Mark as used',
  archive: 'Archive',
  reactivate: 'Make active again',
  deleteItem: 'Delete',
  deleteTitle: name => `Delete “${name}”?`,
  deleteText: 'The item, its transactions and its files are deleted for good. Archiving keeps them.',
  offline: 'Offline copy on this device',
  offlineText:
    'Keeps the codes of all active items on this device for 7 days, so they also work without a connection. ' +
    'It is renewed whenever you open this page. Anyone who can use this device can see it.',
  offlineUnsupported: 'Offline copies need the Hermes Webapp over HTTPS.',
  offlineOn: 'Turn on',
  offlineOff: 'Turn off and delete',
  offlinePins: 'Include PINs',
  offlineUntil: when => `Works offline until ${when}`,
  offlineOpen: 'Open offline page',
  offlineTip: 'Open it once and add it to your home screen or bookmarks.',
  offlineFailed: reason => `The offline copy could not be updated: ${reason}`
}

const de = {
  locale: 'de-DE',
  title: 'Gutscheine',
  search: 'Suchen',
  add: 'Hinzufügen',
  scan: 'Scannen',
  all: 'Alle',
  back: 'Zurück',
  cancel: 'Abbrechen',
  save: 'Speichern',
  edit: 'Bearbeiten',
  close: 'Schließen',
  optional: 'optional',
  loadFailed: 'Die Gutscheine konnten nicht geladen werden',
  empty: 'Noch nichts da',
  emptyHint: 'Scanne einen Gutschein mit der Kamera oder tippe ihn ein.',
  noMatch: 'Keine Treffer',
  kind_voucher: 'Gutschein',
  kind_coupon: 'Coupon',
  kind_gift_card: 'Geschenkkarte',
  kind_loyalty_card: 'Kundenkarte',
  status_active: 'Aktiv',
  status_used: 'Eingelöst',
  status_archived: 'Archiviert',
  expired: 'Abgelaufen',
  expiresToday: 'Heute',
  expiresIn: days => (days === 1 ? 'Noch 1 Tag' : `Noch ${days} Tage`),
  validUntil: 'Gültig bis',
  field_kind: 'Art',
  field_name: 'Name',
  field_merchant: 'Geschäft',
  field_code: 'Code',
  field_code_type: 'Barcode',
  field_pin: 'PIN',
  field_value: 'Wert',
  field_opening: 'Guthaben',
  field_currency: 'Währung',
  field_discount: 'Rabatt, z. B. 20 %',
  field_expires_on: 'Gültig bis',
  field_notes: 'Notizen',
  code_none: 'Kein Barcode, nur Text',
  code_other: 'Anderer (zeigt das Foto)',
  newItem: 'Neuer Eintrag',
  editItem: 'Eintrag bearbeiten',
  scanCamera: 'Mit Kamera scannen',
  scanPhoto: 'Aus Foto',
  scanHint: 'Halte den Barcode vor die Kamera.',
  scanInsecure: 'Live-Scannen braucht HTTPS. Fotos gehen auch so.',
  scanDenied: 'Die Kamera ist nicht verfügbar. Erlaube den Zugriff im Browser oder nimm ein Foto.',
  scanNone: 'Kein Barcode gefunden. Versuche ein schärferes Foto aus der Nähe oder tippe den Code ein.',
  scanChoose: 'Mehrere Barcodes gefunden. Welcher ist es?',
  scanFound: 'Code gelesen. Prüfe ihn vor dem Speichern.',
  scanOther: 'Dieser Barcode kann nicht neu gezeichnet werden. Stattdessen wird sein Foto gespeichert und gezeigt.',
  otherNeedsPhoto: 'Dieser Barcode-Typ braucht ein Foto. Scanne ihn oder füge eines hinzu.',
  photoAttached: 'Das Foto wird mit gespeichert.',
  saved: 'Gespeichert',
  photoFailed: reason => `Der Eintrag ist gespeichert, das Foto aber nicht: ${reason}`,
  balance: 'Guthaben',
  payment: 'Zahlung',
  top_up: 'Aufladung',
  correction: 'Korrektur',
  opening: 'Anfangsguthaben',
  amount: 'Betrag',
  note: 'Notiz',
  record: 'Buchen',
  history: 'Buchungen',
  showPin: 'PIN anzeigen',
  hidePin: 'PIN verbergen',
  files: 'Fotos und Dateien',
  addFile: 'Datei hinzufügen',
  open: 'Öffnen',
  remove: 'Entfernen',
  removeFile: 'Diese Datei entfernen?',
  markUsed: 'Als eingelöst markieren',
  archive: 'Archivieren',
  reactivate: 'Wieder aktivieren',
  deleteItem: 'Löschen',
  deleteTitle: name => `„${name}“ löschen?`,
  deleteText: 'Der Eintrag, seine Buchungen und Dateien werden endgültig gelöscht. Beim Archivieren bleiben sie erhalten.',
  offline: 'Offline-Kopie auf diesem Gerät',
  offlineText:
    'Speichert die Codes aller aktiven Einträge 7 Tage auf diesem Gerät, damit sie auch ohne Verbindung funktionieren. ' +
    'Sie wird bei jedem Öffnen dieser Seite erneuert. Wer dieses Gerät benutzen kann, kann sie sehen.',
  offlineUnsupported: 'Offline-Kopien brauchen die Hermes-Webapp über HTTPS.',
  offlineOn: 'Einschalten',
  offlineOff: 'Ausschalten und löschen',
  offlinePins: 'PINs mitspeichern',
  offlineUntil: when => `Funktioniert offline bis ${when}`,
  offlineOpen: 'Offline-Seite öffnen',
  offlineTip: 'Öffne sie einmal und lege sie auf den Startbildschirm oder in die Lesezeichen.',
  offlineFailed: reason => `Die Offline-Kopie konnte nicht aktualisiert werden: ${reason}`
}

// --- Helpers -------------------------------------------------------------------------------------

const svgUrl = svg => `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`

/** The API's own message. Hermes wraps it as `400: {"detail": "…"}` inside a longer text. */
function reason(error) {
  const text = error instanceof Error ? error.message : String(error)
  try {
    const { detail } = JSON.parse(text.slice(text.indexOf('{'), text.lastIndexOf('}') + 1))
    return typeof detail === 'string' ? detail : text
  } catch {
    return text
  }
}

function formatMoney(cents, currency, locale) {
  return new Intl.NumberFormat(locale, { style: 'currency', currency }).format(cents / 100)
}

const formatDate = (iso, locale) => new Date(`${iso}T00:00`).toLocaleDateString(locale, { dateStyle: 'medium' })

/** What an item is worth, in the form that fits it. */
function worth(item, locale) {
  const cents = item.kind === 'gift_card' ? item.balance_cents : item.value_cents
  return cents === null ? item.discount : formatMoney(cents, item.currency, locale)
}

async function upload(path, blob, filename) {
  return hermes.rest(path, {
    method: 'POST',
    timeoutMs: 60_000,
    upload: { filename, contentType: blob.type || 'application/octet-stream', bytes: await blob.arrayBuffer() }
  })
}

/** Runs one action at a time and keeps its error for display. */
function useAction() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const run = async action => {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (cause) {
      setError(reason(cause))
    } finally {
      setBusy(false)
    }
  }
  return { busy, error, run, setError }
}

// --- Offline copy --------------------------------------------------------------------------------
// The page at dashboard/offline/ shows what is stored here. See docs/decisions/0006-offline-copy.md.

const OFFLINE_CACHE = 'vouchers-offline'
const offlineRoot = () => `${window.__HERMES_BASE_PATH__ ?? ''}/dashboard-plugins/${ID}/offline/`
const offlineSupported = () =>
  location.protocol.startsWith('http') && window.isSecureContext && 'serviceWorker' in navigator && 'caches' in window
const offlineSettings = () => hermes.storage.get('offline', null)

async function writeOfflineCopy(pins, language) {
  const copy = await hermes.rest(`/offline?include_pins=${pins}`, { timeoutMs: 60_000 })
  const cache = await caches.open(OFFLINE_CACHE)
  await cache.put(`${offlineRoot()}data.json`, Response.json({ ...copy, language }))
  hermes.storage.set('offline', { pins, until: copy.expires_at })
}

async function turnOffline(pins, language) {
  await navigator.serviceWorker.register(`${offlineRoot()}sw.js`, { scope: offlineRoot() })
  await writeOfflineCopy(pins, language)
  await navigator.storage?.persist?.()
}

async function removeOfflineCopy() {
  hermes.storage.remove('offline')
  await caches.delete(OFFLINE_CACHE)
  const worker = await navigator.serviceWorker.getRegistration(offlineRoot())
  await worker?.unregister()
  await caches.delete(`${OFFLINE_CACHE}-page`)
}

/** After every change: fetch the lists again and renew the offline copy if this device has one. */
async function refresh(t) {
  await queryClient.invalidateQueries({ queryKey: [ID] })
  await renewOfflineCopy(t)
}

async function renewOfflineCopy(t) {
  const settings = offlineSettings()
  if (!settings || !offlineSupported()) {
    return
  }
  try {
    await writeOfflineCopy(settings.pins, t('locale'))
    await queryClient.invalidateQueries({ queryKey: [ID, 'offline'] })
  } catch (error) {
    host.notify({ kind: 'warning', message: t('offlineFailed', reason(error)) })
  }
}

// --- Small components ----------------------------------------------------------------------------

function Field({ label, hint, wide, children }) {
  return h('label', { className: wide ? 'vv-field vv-wide' : 'vv-field' },
    h('span', null, label, hint && h('em', null, ` ${hint}`)), children)
}

const Choice = ({ value, onChange, options, ...props }) =>
  h('select', { ...props, className: 'vv-select', value, onChange: event => onChange(event.target.value) },
    options.map(([id, label]) => h('option', { key: id, value: id }, label)))

const Problem = ({ text }) => (text ? h('p', { className: 'vv-error', role: 'alert' }, text) : null)

const FileButton = ({ accept, capture, disabled, onFile, children }) => {
  const input = useRef(null)
  return h(Fragment, null,
    h('input', {
      ref: input, type: 'file', hidden: true, accept, capture,
      onChange: event => {
        const [file] = event.target.files
        event.target.value = '' // so the same file can be picked again
        if (file) {
          onFile(file)
        }
      }
    }),
    h(Button, { type: 'button', variant: 'secondary', size: 'touch', disabled, onClick: () => input.current.click() },
      children))
}

function Expiry({ item, t }) {
  if (item.days_left === null) {
    return null
  }
  const left = item.days_left
  const variant = left < 0 ? 'muted' : left <= 7 ? 'destructive' : left <= 30 ? 'warn' : 'outline'
  const label = left < 0 ? t('expired') : left === 0 ? t('expiresToday') : t('expiresIn', left)
  return h(Badge, { variant }, label)
}

// --- Camera --------------------------------------------------------------------------------------

/**
 * Sends camera frames to the server until it reads a code. The server decodes because the app allows
 * no bundled decoder, and so that camera, photo and chat scans always agree.
 */
function Camera({ t, onScan, onClose }) {
  const video = useRef(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let stream
    let stopped = false
    const canvas = document.createElement('canvas')

    const grab = () => {
      const { videoWidth, videoHeight } = video.current
      const scale = Math.min(1, FRAME_WIDTH / videoWidth)
      canvas.width = videoWidth * scale
      canvas.height = videoHeight * scale
      canvas.getContext('2d').drawImage(video.current, 0, 0, canvas.width, canvas.height)
      return new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.85))
    }

    const watch = async () => {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' }, width: { ideal: 1920 }, height: { ideal: 1080 } }
      })
      if (stopped) {
        stream.getTracks().forEach(track => track.stop())
        return
      }
      video.current.srcObject = stream
      await video.current.play()
      let previous = '[]'
      while (!stopped) {
        await new Promise(resolve => setTimeout(resolve, FRAME_PAUSE_MS))
        if (stopped) {
          return
        }
        const frame = await grab()
        const { codes } = await upload('/scan?live=true', frame, 'frame.jpg')
        const seen = JSON.stringify(codes)
        // Two equal frames in a row: a single blurred frame can yield a wrong, shorter code.
        if (!stopped && codes.length && seen === previous) {
          onScan(codes, codes.some(code => code.code_type === 'other') ? frame : null)
          return
        }
        previous = seen
      }
    }

    watch().catch(cause => {
      if (!stopped) {
        setError(cause instanceof DOMException ? t('scanDenied') : reason(cause))
      }
    })
    return () => {
      stopped = true
      stream?.getTracks().forEach(track => track.stop())
    }
    // The camera must start once, not again on every render of the form.
  }, [])

  return h('div', { className: 'vv-camera' },
    error ? h(Problem, { text: error }) : h(Fragment, null,
      h('video', { ref: video, muted: true, playsInline: true }),
      h('p', { className: 'vv-quiet' }, t('scanHint'))),
    h(Button, { type: 'button', variant: 'outline', size: 'touch', onClick: onClose }, t('close')))
}

// --- Add and edit --------------------------------------------------------------------------------

const EMPTY = {
  kind: 'voucher', name: '', merchant: '', code: '', code_type: 'none', pin: '', value: '', currency: 'EUR',
  discount: '', expires_on: '', notes: ''
}

function initialFields(item) {
  if (!item) {
    return EMPTY
  }
  const fields = Object.fromEntries(Object.keys(EMPTY).map(key => [key, item[key] ?? '']))
  return { ...fields, value: item.value_cents === null ? '' : (item.value_cents / 100).toFixed(2) }
}

/** Only what the user changed. An untouched PIN is unknown here and must not be overwritten. */
function changedFields(fields, item) {
  const before = initialFields(item)
  return Object.fromEntries(Object.entries(fields).filter(([key, value]) => value !== before[key]))
}

function ItemForm({ t, item, startCamera, onDone, onCancel }) {
  const [fields, setFields] = useState(() => initialFields(item))
  const [camera, setCamera] = useState(startCamera)
  const [photo, setPhoto] = useState(null)
  const [choices, setChoices] = useState([])
  const [message, setMessage] = useState('')
  const { busy, error, run, setError } = useAction()
  const typedCode = useRef(false)
  const canUseCamera = Boolean(navigator.mediaDevices?.getUserMedia)
  const set = key => value => setFields(current => ({ ...current, [key]: value }))
  const text = key => ({ value: fields[key], onChange: event => set(key)(event.target.value) })

  const typeCode = event => {
    typedCode.current = true
    set('code')(event.target.value)
  }

  const choose = code => {
    typedCode.current = false
    setChoices([])
    setFields(current => ({ ...current, ...code }))
    setMessage(t(code.code_type === 'other' ? 'scanOther' : 'scanFound'))
  }

  const scanned = (codes, picture) => {
    setCamera(false)
    setError('')
    setPhoto(picture ? { blob: picture, name: picture.name ?? 'scan.jpg' } : null)
    if (codes.length === 1) {
      choose(codes[0])
    } else {
      setChoices(codes)
      setMessage(t(codes.length ? 'scanChoose' : 'scanNone'))
    }
  }

  const save = event => {
    event.preventDefault()
    const hasPhoto = photo || item?.files.some(file => file.mime.startsWith('image/'))
    if (fields.code_type === 'other' && !hasPhoto) {
      setError(t('otherNeedsPhoto'))
      return
    }
    run(async () => {
      // Phone keyboards like to add a space. In a scanned code, a space at the end is part of the code.
      const entered = typedCode.current ? { ...fields, code: fields.code.trim() } : fields
      const changes = item ? changedFields(entered, item) : entered
      let saved = item
      if (!item) {
        saved = await hermes.rest('/items', { method: 'POST', body: changes })
      } else if (Object.keys(changes).length) {
        saved = await hermes.rest(`/items/${item.id}`, { method: 'PATCH', body: changes })
      }
      if (photo) {
        try {
          await upload(`/items/${saved.id}/files`, photo.blob, photo.name)
        } catch (cause) {
          // Staying on the form would invite a second save, and with it a duplicate item.
          host.notify({ kind: 'error', message: t('photoFailed', reason(cause)) })
        }
      }
      await refresh(t)
      onDone(saved.id)
    })
  }

  const giftCard = fields.kind === 'gift_card'
  const kinds = item ? KINDS.filter(kind => (kind === 'gift_card') === (item.kind === 'gift_card')) : KINDS

  return h('form', { className: 'vv-form', onSubmit: save },
    h('h1', null, t(item ? 'editItem' : 'newItem')),
    camera
      ? h(Camera, { t, onScan: scanned, onClose: () => setCamera(false) })
      : h('div', { className: 'vv-row' },
        canUseCamera && h(Button, {
          type: 'button', variant: 'secondary', size: 'touch', onClick: () => {
            setMessage('')
            setCamera(true)
          }
        }, t('scanCamera')),
        h(FileButton, {
          accept: IMAGE_TYPES, disabled: busy,
          onFile: file => run(async () => scanned((await upload('/scan', file, file.name)).codes, file))
        }, t('scanPhoto'))),
    !canUseCamera && h('p', { className: 'vv-quiet' }, t('scanInsecure')),
    message && h('p', { className: 'vv-note', role: 'status' }, message, photo && ` ${t('photoAttached')}`),
    choices.length > 1 && h('div', { className: 'vv-choices' }, choices.map(code =>
      h(Button, { key: code.code_type + code.code, type: 'button', variant: 'outline', size: 'touch', onClick: () => choose(code) },
        `${code.code} (${BARCODES[code.code_type] ?? '?'})`))),
    h('div', { className: 'vv-grid' },
      h(Field, { label: t('field_kind') },
        h(Choice, { value: fields.kind, onChange: set('kind'), options: kinds.map(kind => [kind, t(`kind_${kind}`)]) })),
      h(Field, { label: t('field_name') }, h(Input, { ...text('name'), required: true, maxLength: 200 })),
      h(Field, { label: t('field_merchant'), hint: t('optional') }, h(Input, { ...text('merchant'), maxLength: 200 })),
      h(Field, { label: t('field_expires_on'), hint: t('optional') }, h(Input, { ...text('expires_on'), type: 'date' })),
      h(Field, { label: t('field_code'), hint: t('optional') },
        h(Input, { value: fields.code, onChange: typeCode, className: 'vv-mono', maxLength: 2000, spellCheck: false })),
      h(Field, { label: t('field_code_type') },
        h(Choice, {
          value: fields.code_type, onChange: set('code_type'),
          options: [['none', t('code_none')], ...Object.entries(BARCODES), ['other', t('code_other')]]
        })),
      h(Field, { label: t('field_pin'), hint: item?.has_pin ? '····' : t('optional') },
        h(Input, { ...text('pin'), className: 'vv-mono', maxLength: 100, spellCheck: false })),
      !(item && giftCard) && h(Field, { label: t(giftCard ? 'field_opening' : 'field_value'), hint: t('optional') },
        h(Input, { ...text('value'), inputMode: 'decimal', placeholder: '25,00' })),
      h(Field, { label: t('field_currency') }, h(Input, { ...text('currency'), maxLength: 3 })),
      !giftCard && h(Field, { label: t('field_discount'), hint: t('optional') },
        h(Input, { ...text('discount'), maxLength: 200 })),
      h(Field, { label: t('field_notes'), hint: t('optional'), wide: true },
        h(Textarea, { ...text('notes'), rows: 3, maxLength: 4000 }))),
    h(Problem, { text: error }),
    h('div', { className: 'vv-row' },
      h(Button, { type: 'submit', size: 'touch', disabled: busy }, t('save')),
      h(Button, { type: 'button', variant: 'outline', size: 'touch', disabled: busy, onClick: onCancel }, t('cancel'))))
}

// --- One item ------------------------------------------------------------------------------------

function Pin({ t, item }) {
  const [pin, setPin] = useState(null)
  const { busy, error, run } = useAction()
  const toggle = () =>
    pin === null ? run(async () => setPin((await hermes.rest(`/items/${item.id}/pin`)).pin)) : setPin(null)
  return h('div', { className: 'vv-line' },
    h('span', null, 'PIN ', h('b', { className: 'vv-mono' }, pin ?? '····')),
    h(Button, { variant: 'secondary', size: 'touch', disabled: busy, onClick: toggle }, t(pin === null ? 'showPin' : 'hidePin')),
    h(Problem, { text: error }))
}

function Transactions({ t, item }) {
  const locale = t('locale')
  const [type, setType] = useState('payment')
  const [amount, setAmount] = useState('')
  const [note, setNote] = useState('')
  const { busy, error, run } = useAction()

  const record = event => {
    event.preventDefault()
    run(async () => {
      await hermes.rest(`/items/${item.id}/transactions`, { method: 'POST', body: { type, amount, note } })
      setAmount('')
      setNote('')
      await refresh(t)
    })
  }

  return h('section', null,
    h('h2', null, t('balance'), ' ', h('b', null, formatMoney(item.balance_cents, item.currency, locale))),
    h('form', { onSubmit: record },
      h(SegmentedControl, {
        value: type, onChange: setType,
        options: ['payment', 'top_up', 'correction'].map(id => ({ id, label: t(id) }))
      }),
      h('div', { className: 'vv-row' },
        h(Input, {
          value: amount, onChange: event => setAmount(event.target.value), required: true, placeholder: t('amount'),
          'aria-label': t('amount'), className: 'vv-amount',
          inputMode: type === 'correction' ? 'text' : 'decimal' // phone number pads have no minus
        }),
        h(Input, {
          value: note, onChange: event => setNote(event.target.value), maxLength: 500, placeholder: t('note'),
          'aria-label': t('note'), className: 'vv-grow'
        }),
        h(Button, { type: 'submit', size: 'touch', disabled: busy }, t('record'))),
      h(Problem, { text: error })),
    item.transactions.length > 0 && h('ul', { className: 'vv-plain', 'aria-label': t('history') },
      item.transactions.map(entry => h('li', { key: entry.id, className: 'vv-line' },
        h('span', null, t(entry.kind), entry.note && `: ${entry.note}`,
          h('small', null, new Date(entry.created_at).toLocaleDateString(locale))),
        h('span', null, formatMoney(entry.amount_cents, item.currency, locale))))))
}

function Photo({ t, file }) {
  const query = useQuery({
    queryKey: [ID, 'file', file.id], queryFn: () => hermes.rest(`/files/${file.id}`), staleTime: Infinity, gcTime: 0
  })
  if (query.error) {
    return h(Problem, { text: reason(query.error) })
  }
  return query.data ? h('img', { src: query.data.data_url, alt: file.name, className: 'vv-photo' }) : h(Loader)
}

/** PDFs go through a download: browsers refuse to open data: links as a page. */
async function downloadFile(file) {
  const { data_url: url, mime, name } = await hermes.rest(`/files/${file.id}`, { timeoutMs: 60_000 })
  const bytes = Uint8Array.from(atob(url.slice(url.indexOf(',') + 1)), character => character.charCodeAt(0))
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([bytes], { type: mime }))
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000)
}

function Files({ t, item, shown }) {
  const [open, setOpen] = useState(null)
  const [doomed, setDoomed] = useState(null)
  const { busy, error, run } = useAction()
  const show = file => (file.mime.startsWith('image/')
    ? setOpen(open === file.id ? null : file.id)
    : run(() => downloadFile(file)))

  return h('section', null,
    h('h2', null, t('files')),
    h('ul', { className: 'vv-plain' }, item.files.map(file => h('li', { key: file.id },
      h('div', { className: 'vv-line' },
        h('span', { className: 'vv-clip' }, file.name),
        h('span', { className: 'vv-row' },
          file.id !== shown?.id && h(Button, { variant: 'ghost', size: 'touch', disabled: busy, onClick: () => show(file) },
            t(open === file.id ? 'close' : 'open')),
          h(Button, { variant: 'ghost', size: 'touch', disabled: busy, onClick: () => setDoomed(file) }, t('remove')))),
      open === file.id && h(Photo, { t, file })))),
    h(FileButton, {
      accept: `${IMAGE_TYPES},application/pdf`, disabled: busy,
      onFile: file => run(async () => {
        await upload(`/items/${item.id}/files`, file, file.name)
        await refresh(t)
      })
    }, t('addFile')),
    h(Problem, { text: error }),
    h(ConfirmDialog, {
      open: doomed !== null, onClose: () => setDoomed(null), destructive: true, dismissOnConfirm: true,
      title: t('removeFile'), description: doomed?.name, confirmLabel: t('remove'),
      onConfirm: async () => {
        await hermes.rest(`/files/${doomed.id}`, { method: 'DELETE' })
        await refresh(t)
      }
    }))
}

function Item({ t, scope, id, onBack, onEdit }) {
  const locale = t('locale')
  const [deleting, setDeleting] = useState(false)
  const { busy, error, run } = useAction()
  const query = useQuery({ queryKey: [ID, scope, 'item', id], queryFn: () => hermes.rest(`/items/${id}`) })
  const back = h(Button, { variant: 'ghost', size: 'touch', onClick: onBack }, `‹ ${t('back')}`)

  if (query.error) {
    return h(Fragment, null, back, h(ErrorState, { title: t('loadFailed'), description: reason(query.error) }))
  }
  if (!query.data) {
    return h(Fragment, null, back, h(Loader))
  }

  const item = query.data
  const photo = item.code_type === 'other' ? item.files.find(file => file.mime.startsWith('image/')) : null
  const setStatus = status => run(async () => {
    await hermes.rest(`/items/${id}`, { method: 'PATCH', body: { status } })
    await refresh(t)
  })

  return h(Fragment, null,
    h('div', { className: 'vv-line' }, back,
      h(Button, { variant: 'secondary', size: 'touch', onClick: () => onEdit(item) }, t('edit'))),
    h('header', null,
      h('h1', null, item.name),
      h('p', { className: 'vv-quiet' }, [t(`kind_${item.kind}`), item.merchant].filter(Boolean).join(' · ')),
      h('p', { className: 'vv-row' },
        item.status !== 'active' && h(Badge, { variant: 'muted' }, t(`status_${item.status}`)),
        item.kind !== 'gift_card' && worth(item, locale) && h('b', null, worth(item, locale)),
        item.kind !== 'gift_card' && item.value_cents !== null && item.discount && h('span', null, item.discount),
        item.expires_on && h('span', null, `${t('validUntil')} ${formatDate(item.expires_on, locale)}`),
        h(Expiry, { item, t }))),
    item.barcode_svg && h('div', { className: `vv-code vv-${item.code_type}` },
      h('img', { src: svgUrl(item.barcode_svg), alt: `${BARCODES[item.code_type]} ${item.code}` })),
    photo && h(Photo, { t, file: photo }),
    item.code && h('div', { className: 'vv-line' },
      h('b', { className: 'vv-mono vv-break' }, item.code), h(CopyButton, { text: item.code })),
    item.has_pin && h(Pin, { t, item }),
    item.notes && h('p', { className: 'vv-notes' }, item.notes),
    item.kind === 'gift_card' && h(Transactions, { t, item }),
    h(Files, { t, item, shown: photo }),
    h('div', { className: 'vv-row vv-actions' },
      item.status === 'active'
        ? h(Fragment, null,
          h(Button, { variant: 'secondary', size: 'touch', disabled: busy, onClick: () => setStatus('used') }, t('markUsed')),
          h(Button, { variant: 'secondary', size: 'touch', disabled: busy, onClick: () => setStatus('archived') }, t('archive')))
        : h(Button, { variant: 'secondary', size: 'touch', disabled: busy, onClick: () => setStatus('active') }, t('reactivate')),
      h(Button, { variant: 'destructiveOutline', size: 'touch', disabled: busy, onClick: () => setDeleting(true) }, t('deleteItem'))),
    h(Problem, { text: error }),
    h(ConfirmDialog, {
      open: deleting, onClose: () => setDeleting(false), destructive: true, dismissOnConfirm: true,
      title: t('deleteTitle', item.name), description: t('deleteText'), confirmLabel: t('deleteItem'),
      onConfirm: async () => {
        await hermes.rest(`/items/${id}`, { method: 'DELETE' })
        onBack()
        await refresh(t)
      }
    }))
}

// --- The list ------------------------------------------------------------------------------------

function Row({ t, item, onOpen }) {
  const locale = t('locale')
  return h('button', { type: 'button', className: 'vv-card', onClick: () => onOpen(item.id) },
    h('span', { className: 'vv-grow' },
      h('b', null, item.name),
      h('span', { className: 'vv-quiet' },
        [item.merchant || t(`kind_${item.kind}`), item.code_masked].filter(Boolean).join(' · '))),
    h('span', { className: 'vv-side' }, h('span', null, worth(item, locale)), h(Expiry, { item, t })))
}

function Offline({ t }) {
  const settings = useQuery({ queryKey: [ID, 'offline'], queryFn: () => offlineSettings() }).data
  const [pins, setPins] = useState(false)
  const { busy, error, run } = useAction()
  const reload = () => queryClient.invalidateQueries({ queryKey: [ID, 'offline'] })

  let content
  if (!offlineSupported()) {
    content = h('p', { className: 'vv-quiet' }, t('offlineUnsupported'))
  } else if (settings) {
    const until = new Date(settings.until).toLocaleString(t('locale'), { dateStyle: 'medium', timeStyle: 'short' })
    content = h(Fragment, null,
      h('p', null, t('offlineUntil', until), '. ', h('span', { className: 'vv-quiet' }, t('offlineTip'))),
      h('div', { className: 'vv-row' },
        h('a', { className: 'vv-link', href: `${offlineRoot()}index.html`, target: '_blank', rel: 'noopener' }, t('offlineOpen')),
        h(Button, {
          variant: 'outline', size: 'touch', disabled: busy,
          onClick: () => run(async () => {
            await removeOfflineCopy()
            await reload()
          })
        }, t('offlineOff'))))
  } else {
    content = h(Fragment, null,
      h('p', { className: 'vv-quiet' }, t('offlineText')),
      h('div', { className: 'vv-row' },
        h(Button, {
          variant: 'secondary', size: 'touch', disabled: busy,
          onClick: () => run(async () => {
            await turnOffline(pins, t('locale'))
            await reload()
          })
        }, t('offlineOn')),
        h('label', { className: 'vv-check' },
          h(Checkbox, { checked: pins, onCheckedChange: value => setPins(value === true) }), t('offlinePins'))))
  }
  return h('details', { className: 'vv-offline' }, h('summary', null, t('offline')), content, h(Problem, { text: error }))
}

function List({ t, scope, onOpen, onAdd }) {
  const [search, setSearch] = useState('')
  const [kind, setKind] = useState('')
  const [status, setStatus] = useState('active')
  const path = `/items?${new URLSearchParams({ q: search, kind, status })}`
  const query = useQuery({
    queryKey: [ID, scope, 'items', path],
    queryFn: () => hermes.rest(path),
    // Keeps the list in place while searching, but never shows the items of another profile.
    placeholderData: (previous, query) => (query?.queryKey[1] === scope ? previous : undefined)
  })
  const filtered = Boolean(search || kind || status !== 'active')

  let content
  if (query.error) {
    content = h(ErrorState, { title: t('loadFailed'), description: reason(query.error) })
  } else if (!query.data) {
    content = h(Loader)
  } else if (!query.data.items.length) {
    content = h(EmptyState, { title: t(filtered ? 'noMatch' : 'empty'), description: filtered ? undefined : t('emptyHint') })
  } else {
    content = h('div', { className: 'vv-list' },
      query.data.items.map(item => h(Row, { key: item.id, t, item, onOpen })))
  }

  return h(Fragment, null,
    h('div', { className: 'vv-line' },
      h('h1', null, t('title')),
      h('span', { className: 'vv-row' },
        h(Button, { size: 'touch', onClick: () => onAdd(true) }, t('scan')),
        h(Button, { variant: 'secondary', size: 'touch', onClick: () => onAdd(false) }, t('add')))),
    h(SearchField, { value: search, onChange: setSearch, placeholder: t('search'), 'aria-label': t('search'), variant: 'box' }),
    h('div', { className: 'vv-filters' },
      h(Choice, {
        value: kind, onChange: setKind, 'aria-label': t('field_kind'),
        options: [['', t('all')], ...KINDS.map(id => [id, t(`kind_${id}`)])]
      }),
      h(Choice, {
        value: status, onChange: setStatus, 'aria-label': 'Status',
        options: [...STATUSES.map(id => [id, t(`status_${id}`)]), ['all', t('all')]]
      })),
    content,
    h(Offline, { t }))
}

// --- Page ----------------------------------------------------------------------------------------

function VouchersPage() {
  const t = usePluginI18n(ID)
  const scope = `${useValue(host.state.connectionId) ?? ''}/${useValue(host.state.profile) ?? ''}`
  const [view, setView] = useState({ name: 'list' })
  const page = useRef(null)
  const go = (name, props = {}) => {
    setView({ name, ...props })
    page.current?.scrollTo(0, 0)
  }
  const list = () => go('list')
  const open = id => go('item', { id })

  useEffect(list, [scope]) // ids belong to one profile
  useEffect(() => {
    renewOfflineCopy(t)
  }, [])

  const views = {
    list: () => h(List, { t, scope, onOpen: open, onAdd: camera => go('form', { camera }) }),
    item: () => h(Item, { key: view.id, t, scope, id: view.id, onBack: list, onEdit: item => go('form', { item }) }),
    form: () => h(ItemForm, {
      t, item: view.item, startCamera: Boolean(view.camera && navigator.mediaDevices?.getUserMedia),
      onDone: open, onCancel: () => (view.item ? open(view.item.id) : list())
    })
  }
  return h('div', { ref: page, className: 'h-full vv' }, h('style', null, STYLE), h('main', null, views[view.name]()))
}

// Own class names: Hermes' stylesheet only contains the utility classes that Hermes itself uses.
const STYLE = `
.vv { overflow-y: auto; color: var(--ui-text-primary); font-size: 0.875rem; line-height: 1.45; }
.vv main { max-width: 44rem; margin: 0 auto; padding: 1rem 1rem calc(2rem + env(safe-area-inset-bottom)); display: grid; gap: 1rem; }
.vv main > *, .vv section, .vv form { min-width: 0; }
.vv h1 { font-size: 1.25rem; font-weight: 600; overflow-wrap: anywhere; }
.vv h2 { font-size: 0.9375rem; font-weight: 600; }
.vv section, .vv section form, .vv-form, .vv header { display: grid; gap: 0.75rem; justify-items: start; }
.vv header { gap: 0.25rem; }
.vv section > ul, .vv section > form, .vv-form > * { width: 100%; }
.vv-row { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; }
.vv-line { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.5rem; min-width: 0; }
.vv-grow { flex: 1 1 10rem; min-width: 0; }
.vv-amount { flex: 0 1 8rem; }
.vv-quiet, .vv small, .vv em { color: var(--ui-text-secondary); font-style: normal; }
.vv small { display: block; }
.vv-mono { font-family: ui-monospace, monospace; }
.vv-break { overflow-wrap: anywhere; min-width: 0; font-size: 1.0625rem; user-select: all; }
.vv-clip { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; flex: 1 1 8rem; }
.vv-notes { white-space: pre-wrap; overflow-wrap: anywhere; }
.vv-error { color: var(--ui-red); overflow-wrap: anywhere; }
.vv-note { padding: 0.625rem 0.75rem; border-radius: 0.5rem; background: var(--ui-bg-tertiary); }
.vv-plain > li { padding: 0.375rem 0; border-top: 1px solid var(--ui-stroke-tertiary); }
.vv-filters { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
.vv-list { display: grid; gap: 0.5rem; }
.vv-card { display: flex; gap: 0.75rem; width: 100%; padding: 0.75rem; text-align: start; cursor: pointer;
  border: 1px solid var(--ui-stroke-secondary); border-radius: 0.5rem; background: var(--ui-bg-card); }
.vv-card:hover { background: var(--ui-bg-tertiary); }
.vv-card:focus-visible, .vv-select:focus-visible, .vv summary:focus-visible, .vv-link:focus-visible { outline: 2px solid var(--ui-accent); outline-offset: 2px; }
.vv-card b, .vv-card .vv-quiet { display: block; overflow-wrap: anywhere; }
.vv-side { display: grid; gap: 0.25rem; justify-items: end; align-content: start; text-align: end; max-width: 45%; overflow-wrap: anywhere; }
.vv-code { padding: 1rem; border-radius: 0.5rem; background: #fff; } /* scanners need dark bars on white, in every theme */
.vv-code img { display: block; width: 100%; max-height: 60vh; object-fit: contain; }
.vv-qr img, .vv-aztec img, .vv-datamatrix img { max-width: 20rem; margin: 0 auto; }
.vv-photo { display: block; max-width: 100%; border-radius: 0.5rem; }
.vv-camera { display: grid; gap: 0.5rem; justify-items: center; }
.vv-camera video { width: 100%; max-height: 60vh; object-fit: contain; border-radius: 0.5rem; background: #000; }
.vv-choices { display: grid; gap: 0.5rem; }
.vv-choices button { white-space: normal; overflow-wrap: anywhere; }
.vv-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr)); gap: 0.75rem; }
.vv-field { display: grid; gap: 0.25rem; align-content: start; min-width: 0; }
.vv-wide { grid-column: 1 / -1; }
.vv-check { display: flex; align-items: center; gap: 0.5rem; min-height: 2.75rem; }
.vv-link { color: var(--ui-accent); text-decoration: underline; padding: 0.75rem 0; }
.vv-offline { border-top: 1px solid var(--ui-stroke-secondary); padding-top: 0.75rem; }
.vv-offline > * + * { margin-top: 0.75rem; }
.vv summary { cursor: pointer; padding: 0.5rem 0; }
.vv input:not([type=checkbox]):not([type=file]), .vv-select { width: 100%; min-height: 2.25rem; }
.vv .vv-amount { width: 8rem; }
.vv-select { padding: 0 0.5rem; border: 1px solid var(--ui-stroke-secondary); border-radius: 0.25rem;
  background: var(--ui-bg-tertiary); color: var(--ui-text-primary); }
.vv-select option { background: var(--ui-bg-elevated); color: var(--ui-text-primary); }
@media (pointer: coarse) {
  /* iOS zooms into any field with text smaller than 16px. */
  .vv input:not([type=checkbox]):not([type=file]), .vv-select, .vv textarea { min-height: 2.75rem; font-size: 1rem; }
}
`

export default {
  id: ID,
  name: 'Vouchers',
  register(ctx) {
    hermes = ctx
    ctx.i18n.register({ en, de })
    ctx.register({ id: 'page', area: ROUTES_AREA, data: { path: '/vouchers' }, render: () => h(VouchersPage) })

    const registerLabels = () => ctx.registerMany([
      { id: 'nav', area: SIDEBAR_NAV_AREA, data: { path: '/vouchers', label: ctx.i18n.t('title'), codicon: 'tag' } },
      {
        id: 'open',
        area: PALETTE_AREA,
        data: {
          id: 'vouchers.open', label: ctx.i18n.t('title'), keywords: ['voucher', 'coupon', 'gutschein', 'gift card'],
          run: () => host.navigate('/vouchers')
        }
      }
    ])
    let disposeLabels = registerLabels()
    ctx.i18n.onLocaleChange(() => {
      disposeLabels()
      disposeLabels = registerLabels()
    })
  }
}

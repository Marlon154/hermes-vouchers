// Shows the copy that the Vouchers page in Hermes stored on this device. It never asks the server for data.

const TEXT = {
  en: {
    title: 'Vouchers', search: 'Search', back: '‹ Back', showPin: 'Show PIN', validUntil: 'Valid until',
    balance: 'Balance', pinMissing: 'The PIN is not part of the offline copy.',
    status: (from, until) => `As of ${from}. Works until ${until}.`, noMatch: 'No matches',
    none: 'There is no offline copy on this device.', expired: 'The offline copy has expired and was deleted.',
    renew: 'Open the Vouchers page in Hermes to create a new one.'
  },
  de: {
    title: 'Gutscheine', search: 'Suchen', back: '‹ Zurück', showPin: 'PIN anzeigen', validUntil: 'Gültig bis',
    balance: 'Guthaben', pinMissing: 'Die PIN ist nicht in der Offline-Kopie enthalten.',
    status: (from, until) => `Stand: ${from}. Funktioniert bis ${until}.`, noMatch: 'Keine Treffer',
    none: 'Auf diesem Gerät gibt es keine Offline-Kopie.', expired: 'Die Offline-Kopie ist abgelaufen und wurde gelöscht.',
    renew: 'Öffne die Gutschein-Seite in Hermes, um eine neue anzulegen.'
  }
}

const CACHE = 'vouchers-offline'
const page = document.getElementById('page')
let copy
let locale
let t

/** An element with properties and children. Text is always set as text, never as HTML. */
function el(tag, properties = {}, ...children) {
  const node = Object.assign(document.createElement(tag), properties)
  node.append(...children.filter(child => child !== null && child !== undefined && child !== ''))
  return node
}

const when = iso => new Date(iso).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' })
const day = iso => new Date(`${iso}T00:00`).toLocaleDateString(locale, { dateStyle: 'medium' })
const today = () => {
  const now = new Date()
  return new Date(now - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 10)
}

function worth(item) {
  const cents = item.kind === 'gift_card' ? item.balance_cents : item.value_cents
  return cents === null
    ? item.discount
    : new Intl.NumberFormat(locale, { style: 'currency', currency: item.currency }).format(cents / 100)
}

function showList() {
  const items = copy.items.filter(item => !item.expires_on || item.expires_on >= today())
  const list = el('div', { className: 'list' })
  const search = el('input', { type: 'search', placeholder: t.search, ariaLabel: t.search })
  const fill = () => {
    const words = search.value.toLowerCase().split(/\s+/)
    const matches = items.filter(item => {
      const text = `${item.name} ${item.merchant} ${item.discount} ${item.notes}`.toLowerCase()
      return words.every(word => text.includes(word))
    })
    list.replaceChildren(...matches.map(item => el('button', { type: 'button', onclick: () => showItem(item) },
      el('span', {}, el('b', {}, item.name), el('small', {}, item.merchant)), el('span', {}, worth(item)))))
    if (!matches.length) {
      list.append(el('p', {}, t.noMatch))
    }
  }
  search.oninput = fill
  fill()
  page.replaceChildren(
    el('h1', {}, t.title), el('p', { className: 'quiet' }, t.status(when(copy.created_at), when(copy.expires_at))),
    search, list)
}

function showItem(item) {
  const code = item.barcode_svg ? `data:image/svg+xml;utf8,${encodeURIComponent(item.barcode_svg)}` : item.photo
  const pin = el('p', {})
  if (item.pin) {
    pin.append(el('button', { type: 'button', onclick: () => pin.replaceChildren('PIN ', el('b', {}, item.pin)) }, t.showPin))
  } else if (item.has_pin) {
    pin.append(t.pinMissing)
  }
  page.replaceChildren(
    el('button', { type: 'button', className: 'back', onclick: showList }, t.back),
    el('h1', {}, item.name),
    el('p', { className: 'quiet' }, item.merchant),
    code ? el('div', { className: item.barcode_svg ? 'code' : 'photo' }, el('img', { src: code, alt: item.code })) : '',
    el('p', { className: 'number' }, item.code),
    pin,
    el('p', {}, item.kind === 'gift_card' ? `${t.balance}: ` : '', worth(item)),
    item.expires_on ? el('p', {}, `${t.validUntil} ${day(item.expires_on)}`) : '',
    el('p', { className: 'notes' }, item.notes))
  scrollTo(0, 0)
}

function useLanguage(language) {
  locale = language
  t = TEXT[language.startsWith('de') ? 'de' : 'en']
  document.documentElement.lang = language
  document.title = t.title
}

async function start() {
  const url = new URL('data.json', location.href).pathname
  const stored = await (await caches.open(CACHE)).match(url)
  useLanguage(navigator.language)
  let problem = t.none
  if (stored) {
    copy = await stored.json()
    useLanguage(copy.language)
    if (new Date(copy.expires_at) > new Date()) {
      showList()
      return
    }
    await caches.delete(CACHE)
    problem = t.expired
  }
  page.replaceChildren(el('h1', {}, t.title), el('p', {}, problem), el('p', {}, t.renew))
}

// The page may stay open for days, so the end of the copy is checked again whenever it is looked at.
document.addEventListener('visibilitychange', () => {
  if (!document.hidden && copy && new Date(copy.expires_at) <= new Date()) {
    start()
  }
})

start()

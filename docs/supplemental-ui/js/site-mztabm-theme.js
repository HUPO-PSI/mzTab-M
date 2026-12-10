/* Tag inline code that is exactly an mzTab-M section prefix (MTD, SML/SMH,
   SMF/SFH, SME/SEH) so the "sections" theme variant can color it. */
(function () {
  var map = { MTD: 'mtd', SML: 'sml', SMH: 'sml', SMF: 'smf', SFH: 'smf', SME: 'sme', SEH: 'sme' }
  document.querySelectorAll('.doc :not(pre) > code').forEach(function (el) {
    var key = map[el.textContent.trim()]
    if (key) el.classList.add('mz-sec', 'mz-sec-' + key)
  })
})()

/* Interactive logo in the Quick access box (modules/ROOT/partials/quick-access.adoc).
   Each sheet of the logo (<g data-key="MTD">) selects the explanation whose term
   starts with the same key in the description list .mz-logo-sections. Hover,
   focus, click/tap and Enter/Space select a sheet; arrow keys move between them. */
;(function () {
  var logo = document.querySelector('.doc .quick-access .mz-logo')
  if (!logo) return
  var box = logo.parentNode
  var list = box.querySelector('.mz-logo-sections dl')
  if (!list) return
  var HINT = 'Hover over, tap or tab to a sheet of the logo to see what each section of an mzTab-M file contains.'

  // Group each <dt>/<dd> pair in a <div> (allowed in <dl>) keyed by section.
  var entries = {}
  Array.prototype.slice.call(list.children).forEach(function (dt) {
    if (dt.tagName !== 'DT') return
    var key = dt.textContent.trim().slice(0, 3)
    var dd = dt.nextElementSibling
    var entry = document.createElement('div')
    entry.className = 'mz-logo-entry mz-logo-' + key.toLowerCase()
    entry.id = 'mz-logo-entry-' + key.toLowerCase()
    list.insertBefore(entry, dt)
    entry.appendChild(dt)
    if (dd && dd.tagName === 'DD') entry.appendChild(dd)
    // "MTD – Metadata" -> chip "MTD" + "Metadata"
    var name = dt.textContent.trim().slice(3).replace(/^\s*[–-]\s*/, '')
    dt.textContent = ''
    var chip = document.createElement('span')
    chip.className = 'mz-logo-key'
    chip.textContent = key
    dt.appendChild(chip)
    dt.appendChild(document.createTextNode(name))
    entries[key] = entry
  })

  var hint = document.createElement('div')
  hint.className = 'mz-logo-entry mz-logo-hint is-active'
  hint.innerHTML = '<p></p>'
  hint.firstChild.textContent = HINT
  list.insertBefore(hint, list.firstChild)
  list.setAttribute('aria-live', 'polite')

  var layers = Array.prototype.slice.call(logo.querySelectorAll('.mz-logo-layer[data-key]'))
    .filter(function (g) { return entries[g.getAttribute('data-key')] })

  function activate (layer) {
    var key = layer.getAttribute('data-key')
    layers.forEach(function (g) {
      var on = g === layer
      g.classList.toggle('is-active', on)
      g.setAttribute('aria-pressed', on ? 'true' : 'false')
    })
    hint.classList.remove('is-active')
    Object.keys(entries).forEach(function (k) {
      entries[k].classList.toggle('is-active', k === key)
    })
  }

  layers.forEach(function (g, i) {
    g.setAttribute('tabindex', '0')
    g.setAttribute('role', 'button')
    g.setAttribute('aria-pressed', 'false')
    g.setAttribute('aria-controls', entries[g.getAttribute('data-key')].id)
    g.addEventListener('mouseenter', function () { activate(g) })
    g.addEventListener('focus', function () { activate(g) })
    g.addEventListener('click', function () { activate(g) })
    g.addEventListener('keydown', function (e) {
      var step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault()
        activate(g)
      } else if (step) {
        e.preventDefault()
        layers[(i + step + layers.length) % layers.length].focus()
      }
    })
  })

  box.classList.add('mz-logo-ready')
})()

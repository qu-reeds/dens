// Keep Zensical's toggle inputs and instant navigation. Give their visible
// mobile controls keyboard activation and keep the closed drawer out of Tab order.
const compact = matchMedia("(max-width: 76.234375em)")
const drawer = document.getElementById("__drawer")
const search = document.getElementById("__search")

function mobileButton(toggle) {
  const label = document.querySelector(`.md-header label[for="${toggle.id}"]`)
  const button = document.createElement("button")
  button.className = label.className
  button.dataset.toggle = toggle.id
  button.setAttribute("aria-label", label.getAttribute("aria-label"))
  button.append(...label.childNodes)
  button.addEventListener("click", () => toggle.click())
  label.replaceWith(button)
  return button
}

const trigger = mobileButton(drawer)
mobileButton(search)

function syncDrawer() {
  document.querySelector(".md-sidebar--primary").inert = compact.matches && !drawer.checked
  trigger.setAttribute("aria-expanded", String(drawer.checked))
}

drawer.addEventListener("change", () => {
  syncDrawer()
  if (drawer.checked) document.querySelector(".drawer-close").focus()
})
compact.addEventListener("change", syncDrawer)

function closeDrawer() {
  if (drawer.checked) drawer.click()
  trigger.focus()
}

document.addEventListener("keydown", event => {
  if (!compact.matches || !drawer.checked) return
  if (event.key === "Escape") closeDrawer()
  if (event.key !== "Tab") return
  const items = [...document.querySelectorAll(".md-sidebar--primary :is(a, button)")]
    .filter(item => item.getClientRects().length)
  const first = items[0], last = items.at(-1)
  if (document.activeElement === (event.shiftKey ? first : last)) {
    event.preventDefault()
    const target = event.shiftKey ? last : first
    target.focus()
  }
})

document$.subscribe(() => {
  const panel = document.querySelector(".md-sidebar--primary")
  if (!panel.querySelector(".drawer-close")) {
    const close = document.createElement("button")
    close.className = "drawer-close"
    close.setAttribute("aria-label", "Close navigation")
    close.textContent = "×"
    close.addEventListener("click", closeDrawer)
    panel.prepend(close)
  }
  syncDrawer()
  for (const region of document.querySelectorAll(".md-typeset__scrollwrap")) {
    region.tabIndex = 0
  }
  // The theme adds one identical navigation landmark per code block.
  for (const tools of document.querySelectorAll(".md-code__nav")) {
    tools.setAttribute("role", "presentation")
  }
})

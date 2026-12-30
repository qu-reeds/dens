// The trees are nested <details>, so they work without this file. It adds one pair of
// buttons per page, and opens whatever a link points into.
const TREES = ".erst-tree details:not(.erst-why)"

function reveal() {
  const target = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)))
  if (!target || !target.closest(".erst, .grounded")) return
  for (let el = target; el; el = el.parentElement) {
    if (el.tagName === "DETAILS") el.open = true
  }
  target.scrollIntoView({ block: "center" })
  const stop = target.querySelector(":scope > summary") ?? target
  if (stop === target) target.tabIndex = -1
  stop.focus({ preventScroll: true })
}

document$.subscribe(() => {
  const bar = document.querySelector("[data-erst-controls]")
  if (bar && !bar.childElementCount) {
    for (const [label, open] of [["Collapse all trees", false], ["Expand all trees", true]]) {
      const button = document.createElement("button")
      button.type = "button"
      button.textContent = label
      button.addEventListener("click", () => {
        for (const branch of document.querySelectorAll(TREES)) branch.open = open
      })
      bar.append(button)
    }
    bar.hidden = false
  }
  reveal()
})
addEventListener("hashchange", reveal)

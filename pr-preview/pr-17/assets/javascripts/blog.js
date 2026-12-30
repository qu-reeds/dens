// Essay figures and maths. Runs on load and on each instant navigation, and does nothing on a page
// that has neither.
//
// - .bf-stepper: a process shown one step at a time, from lmmx/mibz2's blog.js. The frames are in
//   the page, one <template class="bf-frame" data-text="…"><svg>…</svg></template> each. A frame may
//   animate itself (SMIL): its timeline restarts when it is shown, or holds its end state for a
//   reader who asks for less motion. Without JavaScript the static summary shows.
// - .arithmatex: maths marked by pymdownx.arithmatex, set by KaTeX, which is fetched (one pinned
//   version, integrity checked) only by a page that has some.
(() => {
  const still = matchMedia("(prefers-reduced-motion: reduce)")

  function stepper(figure) {
    if (figure.dataset.ready) return
    figure.dataset.ready = "1"
    const find = selector => figure.querySelector(selector)
    const svg = find(".bf-step-svg"), text = find(".bf-step-text"), controls = find(".bf-step-controls")
    const [prev, play, next, slider] = ["prev", "play", "next", "slider"].map(act => find(`[data-act="${act}"]`))
    const frames = [...figure.querySelectorAll("template.bf-frame")].map(template => ({
      svg: template.content.querySelector("svg").innerHTML, text: template.dataset.text,
    }))
    let at = 0, timer = null

    function show(step) {
      at = step
      svg.innerHTML = frames[at].svg
      if (still.matches) {
        svg.pauseAnimations()
        svg.setCurrentTime(30)
      } else {
        svg.setCurrentTime(0)
        svg.unpauseAnimations()
      }
      text.textContent = `Step ${at + 1} of ${frames.length}. ${frames[at].text}`
      slider.value = at
      // A disabled button drops the keyboard's focus, so hand it to Play first.
      const ended = at === 0 ? prev : at === frames.length - 1 ? next : null
      if (ended && document.activeElement === ended) play.focus()
      prev.disabled = at === 0
      next.disabled = at === frames.length - 1
    }
    function stop() {
      clearInterval(timer)
      timer = null
      play.textContent = "Play"
    }

    prev.addEventListener("click", () => { stop(); show(at - 1) })
    next.addEventListener("click", () => { stop(); show(at + 1) })
    slider.addEventListener("input", () => { stop(); show(Number(slider.value)) })
    play.addEventListener("click", () => {
      if (timer) return stop()
      show(at === frames.length - 1 ? 0 : at)
      play.textContent = "Pause"
      timer = setInterval(() => {
        if (!figure.isConnected || at === frames.length - 1) return stop()
        show(at + 1)
      }, 2600)
    })
    slider.max = frames.length - 1
    find(".bf-step-static").hidden = true
    svg.removeAttribute("hidden")
    text.hidden = controls.hidden = false
    show(0)
  }

  const KATEX = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min"
  let katex
  const add = (tag, attributes) => new Promise((resolve, reject) => {
    const element = Object.assign(document.createElement(tag), attributes, { crossOrigin: "anonymous", onload: resolve, onerror: reject })
    document.head.append(element)
  })
  // Instant navigation drops the stylesheet from <head>, but the script stays loaded.
  function fetchKatex() {
    return Promise.all([
      document.querySelector(`link[href="${KATEX}.css"]`) || add("link", { rel: "stylesheet", href: `${KATEX}.css`, integrity: "sha384-nB0miv6/jRmo5UMMR1wu3Gz6NLsoTkbqJghGIsx//Rlm+ZU03BU6SQNC66uf4l5+" }),
      katex ??= add("script", { src: `${KATEX}.js`, integrity: "sha384-7zkQWkzuo3B5mTepMUcHkMB5jZaolc2xDwL6VFqjFALcbeS9Ggm/Yr2r3Dy4lfFg" }),
    ])
  }
  async function maths(elements) {
    await fetchKatex()
    for (const element of elements) {
      if (element.dataset.katex) continue
      const source = element.textContent.trim()
      window.katex.render(source.slice(2, -2), element, { displayMode: source.startsWith("\\["), throwOnError: false })
      element.dataset.katex = "1"
    }
  }

  document$.subscribe(() => {
    document.querySelectorAll(".bf-stepper").forEach(stepper)
    const elements = document.querySelectorAll(".arithmatex")
    if (elements.length) maths(elements)
  })
})()

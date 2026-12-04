import {SDK, SAMPLES, WARMUP, runProfile} from "./bench.mjs"

const form = document.querySelector("#settings")
const status = document.querySelector("#status")
const marker = document.querySelector("#marker")
const reportField = document.querySelector("#report")

function within(promise, timeoutMs) {
  let timer
  const timeout = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error("Timed out waiting for EvenHub")), timeoutMs)
  })
  return Promise.race([promise, timeout]).finally(() => clearTimeout(timer))
}

form.addEventListener("submit", async event => {
  event.preventDefault()
  const data = new FormData(form)
  const build = data.get("build")
  const script = data.get("script")
  const rows = Number(data.get("rows"))
  if (build === "stock" && script.startsWith("thai")) {
    status.textContent = "Use English or Japanese on the stock firmware."
    return
  }
  for (const control of form.elements) control.disabled = true
  status.textContent = "Connecting to the EvenHub display…"
  try {
    const sdk = await import("./sdk.mjs")
    const bridge = await within(sdk.waitForEvenAppBridge(), 6000)
    const container = {containerID: 1, containerName: "display-timing"}
    // Once a startup request has been sent, another run must start in a fresh page.
    const report = await runProfile({build, script, rows}, {
      getTime: () => performance.now(),
      wait: milliseconds => new Promise(resolve => setTimeout(resolve, milliseconds)),
      isVisible: () => document.visibilityState === "visible",
      showMarker: sequence => {
        marker.textContent = sequence
        status.textContent = `Frame ${Number(sequence.slice(1))} of ${1 + WARMUP + SAMPLES}`
        return within(new Promise(resolve => {
          requestAnimationFrame(() => requestAnimationFrame(resolve))
        }), 1200)
      },
      request: async (content, startup) => {
        if (startup) {
          const text = new sdk.TextContainerProperty({...container,
            xPosition: 8, yPosition: 4, width: 560, height: 280,
            content, isEventCapture: 1, textColor: 4})
          const page = new sdk.CreateStartUpPageContainer({containerTotalNum: 1, textObject: [text]})
          const result = await within(bridge.createStartUpPageContainer(page), 3600)
          return result === sdk.StartUpPageCreateResult.success
        }
        const update = new sdk.TextContainerUpgrade({...container, content})
        return await within(bridge.textContainerUpgrade(update), 2400) === true
      },
    })
    reportField.value = JSON.stringify(report, null, 2) + "\n"
    document.querySelector("#export").hidden = false
    const download = document.querySelector("#download")
    download.addEventListener("click", () => {
      const href = URL.createObjectURL(new Blob([reportField.value], {type: "application/json"}))
      const link = document.createElement("a")
      link.href = href
      link.download = `g2-${build}-${script}-${rows}.json`
      link.click()
      setTimeout(() => URL.revokeObjectURL(href), 1000)
    })
    status.textContent = report.complete
      ? "Run finished. Save the report and reopen the preview for the next run."
      : `Run stopped. ${report.error}. Save the report and reopen the preview.`
  } catch (error) {
    status.textContent = `EvenHub SDK ${SDK} could not connect. Reopen this URL from the phone app. ${error}`
    for (const control of form.elements) control.disabled = false
  }
})

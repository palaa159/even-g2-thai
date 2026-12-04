export const SUITE = "g2-display-v1"
export const SDK = "0.0.16"
export const WARMUP = 2
export const SAMPLES = 30
export const CADENCE_MS = 600
export const COLUMNS = 16

const english =
  "MorningParkWalksAfternoonBreezesReadingNewStoriesCrossingTheRiver" +
  "WatchingCloudsMoveAlongTheHorizonTakingTheQuietPathTowardTheForest"
const japanese =
  "今日は公園を歩いて空を見上げる新しい本を読む川を渡る向こう岸に小さな花が咲いている" +
  "午後の風が静かに吹いている山の方まで森の道をゆっくり歩く帰りに温かいお茶を飲む"
const thai = [
  "น้ำนี้ดี", "ภาษาไทยฯ", "เก่งมากฯ", "กุ้งชอบฯ",
  "กรุงเทพฯ", "วันนี้ดี", "เดินเล่น", "อากาศดีฯ",
]

function lineFor(script, index) {
  if (script === "thai-repeat") return "ก".repeat(COLUMNS)
  if (script === "thai") {
    return thai[index % thai.length] + thai[(index + 3) % thai.length]
  }
  const bank = script === "japanese" ? japanese : english
  const offset = (index * 7) % bank.length
  return (bank + bank).slice(offset, offset + COLUMNS)
}

export function makeFrame(script, rows, sequence) {
  if (!["english", "japanese", "thai", "thai-repeat"].includes(script) ||
      ![1, 6].includes(rows) || !Number.isInteger(sequence) || sequence < 1 ||
      sequence > SAMPLES + WARMUP + 1) {
    throw new RangeError("Unexpected benchmark workload")
  }
  const start = sequence - 1
  const lines = Array.from({length: rows}, (_, row) => lineFor(script, start + row))
  if (lines.some(line => Array.from(line).length !== COLUMNS)) {
    throw new Error("Invalid workload width")
  }
  const marker = `F${String(sequence).padStart(3, "0")}`
  const content = [...lines, marker].join("\n")
  return {sequence, marker, content, bytes: new TextEncoder().encode(content).length}
}

export async function runProfile(config, driver) {
  const {getTime, wait, showMarker, request, isVisible} = driver
  const report = {suite: SUITE, sdk: SDK, columns: COLUMNS, warmup: WARMUP,
    samples: SAMPLES, cadenceMs: CADENCE_MS, ...config, complete: false, attempts: []}
  let next = getTime()
  for (let sequence = 1; sequence <= 1 + WARMUP + SAMPLES; sequence++) {
    await wait(Math.max(next - getTime(), 0))
    if (!isVisible()) {
      report.error = "Phone page went to the background"
      return report
    }
    const frame = makeFrame(config.script, config.rows, sequence)
    const kind = sequence === 1 ? "startup" : sequence <= 1 + WARMUP ? "warmup" : "sample"
    const armed = getTime()
    try {
      await showMarker(frame.marker)
      if (!isVisible()) throw new Error("Phone page went to the background")
    } catch (error) {
      report.error = String(error)
      return report
    }
    const sent = getTime()
    const attempt = {sequence, kind, marker: frame.marker, bytes: frame.bytes,
      phoneLeadMs: sent - armed, ackMs: null, result: "error"}
    report.attempts.push(attempt)
    try {
      const accepted = await request(frame.content, kind === "startup")
      attempt.ackMs = getTime() - sent
      attempt.result = accepted ? "ok" : "rejected"
    } catch (error) {
      report.error = String(error)
    }
    if (attempt.result !== "ok") {
      report.error ??= kind === "startup" ? "The EvenHub host rejected page creation" : "The display update was rejected"
      return report
    }
    if (!isVisible()) {
      report.error = "Phone page went to the background"
      return report
    }
    next = sent + CADENCE_MS
  }
  report.complete = true
  return report
}

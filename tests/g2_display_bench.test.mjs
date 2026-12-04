import assert from "node:assert/strict"
import test from "node:test"
import {makeFrame, runProfile, SAMPLES, WARMUP, CADENCE_MS} from "../tools/g2_display_bench/bench.mjs"

test("matches visible scalar counts and Japanese/Thai UTF-8 payload sizes", () => {
  for (const rows of [1, 6]) {
    for (let sequence = 1; sequence <= SAMPLES + WARMUP + 1; sequence++) {
      const frames = ["english", "japanese", "thai", "thai-repeat"].map(script =>
        makeFrame(script, rows, sequence))
      for (const frame of frames) {
        const lines = frame.content.split("\n")
        assert.equal(lines.pop(), frame.marker)
        assert.equal(lines.length, rows)
        assert.ok(lines.every(line => Array.from(line).length === 16))
      }
      assert.equal(frames[0].bytes, rows * 17 + 4)
      assert.deepEqual(frames.slice(1).map(frame => frame.bytes), Array(3).fill(rows * 49 + 4))
    }
  }
  assert.match(makeFrame("thai", 6, 1).content, /น้ำ/)
  assert.throws(() => makeFrame("spanish", 6, 1), RangeError)
})

function clockedDriver(reject = -1) {
  let time = 0
  const requests = []
  const driver = {
    getTime: () => time,
    wait: async milliseconds => { time += milliseconds },
    isVisible: () => true,
    showMarker: async () => { time += 25 },
    request: async (content, startup) => {
      requests.push({content, startup, sent: time})
      time += 48
      return requests.length !== reject
    },
  }
  return {driver, requests}
}

test("separates cold startup, warm-up, and paced updates", async () => {
  const {driver, requests} = clockedDriver()
  const report = await runProfile({build: "tuned", rows: 6, script: "thai"}, driver)
  assert.equal(report.complete, true)
  assert.equal(requests.length, 1 + WARMUP + SAMPLES)
  assert.equal(requests.filter(request => request.startup).length, 1)
  assert.ok(requests.slice(1).every((request, i) => request.sent - requests[i].sent >= CADENCE_MS))
  assert.ok(report.attempts.every(attempt => attempt.ackMs === 48 && attempt.phoneLeadMs === 25))
  assert.equal(report.attempts.filter(attempt => attempt.kind === "sample").length, SAMPLES)
})

test("records rejection and stops sending native updates", async () => {
  const {driver, requests} = clockedDriver(4)
  const report = await runProfile({build: "tuned", rows: 6, script: "thai"}, driver)
  assert.equal(report.complete, false)
  assert.equal(requests.length, 4)
  assert.equal(report.attempts.at(-1).result, "rejected")
})

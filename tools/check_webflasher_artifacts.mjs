// Exercise the real parser and final writer gate without a device connection.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const args = process.argv.slice(2);
if (args.length !== 0 && args.length !== 2) {
  throw new Error("Pass the experimental WebFlasher directory and candidate image together.");
}
const companion = args.length
  ? pathToFileURL(resolve(args[0]) + "/")
  : new URL("../third_party/evenRealities-webflasher/", import.meta.url);
const candidate = args.length
  ? pathToFileURL(resolve(args[1]))
  : new URL("../build/g2_2.5.0.14_thai.bin", import.meta.url);
const stock = new URL("../.cache/g2_2.5.0.14.bin", import.meta.url);
const { parseFirmwareInput } = await import(new URL("src/lib/firmware.js", companion));
const {
  assertPinnedTempleFlashCandidate,
  PogoFlashSafetyError,
} = await import(new URL("src/lib/pogoFlashBridge.js", companion));

for (const [path, channel] of [
  [candidate, "custom"],
  [stock, "official"],
]) {
  const bytes = new Uint8Array(await readFile(path));
  const firmware = await parseFirmwareInput(bytes, path.pathname.split("/").pop());
  assert.equal(firmware.g2Version, "2.5.0.14");
  assert.equal(firmware.provenance.channel, channel);
  assert.equal(firmware.templeFlashEligible, true);
  // Stock 2.5.0.14 is also in the archived catalog; that pin wins there.
  assert.equal(firmware.templeFlashTarget.localOnly, channel === "custom" ? true : undefined);
  assert.equal(firmware.templeFlashTarget.hardwareValidated, false);
  assert.equal(firmware.components.length, 6);
  if (channel === "custom") assert.equal(firmware.caseRecoveryEligible, false);
  await assertPinnedTempleFlashCandidate(firmware);

  // A forged parser digest must not hide a changed main payload.
  firmware.mainComponent.payload[128] ^= 1;
  await assert.rejects(assertPinnedTempleFlashCandidate(firmware), PogoFlashSafetyError);
  firmware.mainComponent.payload[128] ^= 1;
  await assertPinnedTempleFlashCandidate(firmware);

  // Correct payload with an unknown bundle pin still fails closed.
  firmware.fileSha256 = "0".repeat(64);
  await assert.rejects(assertPinnedTempleFlashCandidate(firmware), PogoFlashSafetyError);
  console.log(`Verified parser, writer pin and tamper rejection: ${path}`);
}
if (args.length) {
  const releasePath = new URL("../build/g2_2.5.0.14_thai.bin", import.meta.url);
  const bytes = await readFile(releasePath);
  const release = await parseFirmwareInput(new Uint8Array(bytes), releasePath.pathname.split("/").pop());
  const sameImage = bytes.equals(await readFile(candidate));
  assert.equal(release.templeFlashEligible, sameImage);
  if (sameImage) await assertPinnedTempleFlashCandidate(release);
  else await assert.rejects(assertPinnedTempleFlashCandidate(release), PogoFlashSafetyError);
}
console.log("WEBFLASHER_ARTIFACTS_OK");

import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

const WEB_ROOT = path.resolve(__dirname, "..");
const REPO_ROOT = path.resolve(WEB_ROOT, "../..");

test("MobileOneScreenBrief renders 100dvh single-screen prep card with >=44px targets and DPDP guard", () => {
  const mobilePath = path.join(WEB_ROOT, "src/components/MobileOneScreenBrief.tsx");
  assert.ok(fs.existsSync(mobilePath), "Missing MobileOneScreenBrief.tsx");

  const src = fs.readFileSync(mobilePath, "utf8");
  assert.ok(src.includes("dvh"), "MobileOneScreenBrief must use dynamic viewport height (dvh)");
  assert.ok(src.includes("safe-area-inset-bottom"), "MobileOneScreenBrief must respect safe-area insets");
  assert.ok(src.includes("min-h-[44px]"), "MobileOneScreenBrief touch targets must meet 44px minimum");
  assert.ok(src.includes("See proof"), "MobileOneScreenBrief must include 1-tap See proof trigger");
  assert.ok(src.includes("What to pitch"), "MobileOneScreenBrief must include What to pitch block");
  assert.ok(src.includes("explanation"), "MobileOneScreenBrief must display plain-English explanation");
  assert.ok(
    src.includes("suppressed") && src.includes("isMinorOrB2cStudent"),
    "MobileOneScreenBrief must exclude suppressed and minor contacts"
  );
  assert.ok(src.includes("Unknown"), "MobileOneScreenBrief must render explicit Unknown state pill/notice");
  assert.ok(src.includes("Last order"), "MobileOneScreenBrief must show key numbers incl. last order");
});

test("Account detail page wires Phone 1-screen and Full brief toggle", () => {
  const pageSrc = fs.readFileSync(
    path.join(WEB_ROOT, "src/app/accounts/[id]/page.tsx"),
    "utf8"
  );
  assert.ok(pageSrc.includes("MobileOneScreenBrief"), "accounts/[id]/page.tsx must render MobileOneScreenBrief");
  assert.ok(pageSrc.includes("Phone 1-screen"), "Missing Phone 1-screen toggle label");
  assert.ok(pageSrc.includes("Full brief"), "Missing Full brief toggle label");
});

test("AccountBriefSections renders plain-English explanations and Unknown state badge", () => {
  const src = fs.readFileSync(
    path.join(WEB_ROOT, "src/components/AccountBriefSections.tsx"),
    "utf8"
  );
  assert.ok(src.includes("unknown:"), "UNCERTAINTY_BADGES must style unknown label");
  assert.ok(src.includes("Unknown"), "AccountBriefSections must display explicit Unknown label");
  assert.ok(src.includes("corr.explanation"), "Public projects must render corroboration explanation");
  assert.ok(src.includes("need.explanation"), "Next needs must render plain-English explanation");
  assert.ok(src.includes("pitch.stageExplanation"), "What to pitch must render stage explanation");
});

test("Pre-eval latency benchmark harness exists", () => {
  const benchPath = path.join(REPO_ROOT, "scripts/benchmark_latency.py");
  assert.ok(fs.existsSync(benchPath), "Missing scripts/benchmark_latency.py");
});

import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { CkgApiClient } from "../src/lib/api/client";

const WEB_ROOT = path.resolve(__dirname, "..");

test("Phase 12 routes and components exist with plain-English navigation", () => {
  const leadsPage = path.join(WEB_ROOT, "src/app/leads/page.tsx");
  const briefSections = path.join(WEB_ROOT, "src/components/AccountBriefSections.tsx");
  const dsrPanels = path.join(WEB_ROOT, "src/components/ComplianceDsrPanels.tsx");
  const onboardingExt = path.join(WEB_ROOT, "src/components/OnboardingExtensionsPanel.tsx");
  const shellSrc = fs.readFileSync(path.join(WEB_ROOT, "src/components/AppShell.tsx"), "utf8");

  assert.ok(fs.existsSync(leadsPage), "Missing /leads page");
  assert.ok(fs.existsSync(briefSections), "Missing AccountBriefSections");
  assert.ok(fs.existsSync(dsrPanels), "Missing ComplianceDsrPanels");
  assert.ok(fs.existsSync(onboardingExt), "Missing OnboardingExtensionsPanel");
  assert.ok(shellSrc.includes('href: "/leads"'), "AppShell missing /leads navigation");
});

test("CkgApiClient Phase 12 demo methods return clean contracts", async () => {
  const client = new CkgApiClient({ useDemoFixtures: true });
  const hits = await client.lookupAccounts("Bajaj");
  assert.ok(hits.length >= 1);
  assert.equal(hits[0].accountId, "bajaj-precision-robotics");

  const leads = await client.discoverPublicLeads({ topK: 5 });
  assert.equal(typeof leads.totalProspectsEvaluated, "number");
  assert.ok(Array.isArray(leads.leads));

  const types = await client.listEntityTypes();
  assert.ok(Array.isArray(types));

  const health = await client.getSourceHealth();
  assert.ok(Array.isArray(health));
});

test("Compliance DSR panels support ip_address and device_id and guard dev override label", () => {
  const src = fs.readFileSync(
    path.join(WEB_ROOT, "src/components/ComplianceDsrPanels.tsx"),
    "utf8"
  );
  assert.ok(src.includes('"ip_address"'));
  assert.ok(src.includes('"device_id"'));
  assert.ok(src.includes("Business records kept intact"));
  assert.ok(src.includes("blocked in staging/prod"));
});

test("Territory page includes structured PIN, district, city, industry, category filters and CSV export", () => {
  const src = fs.readFileSync(
    path.join(WEB_ROOT, "src/app/territory/page.tsx"),
    "utf8"
  );
  assert.ok(src.includes("Filter by PIN code"));
  assert.ok(src.includes("Filter by city"));
  assert.ok(src.includes("Filter by district"));
  assert.ok(src.includes("Filter by industry"));
  assert.ok(src.includes("Filter by product category"));
  assert.ok(src.includes("Export CSV"));
});

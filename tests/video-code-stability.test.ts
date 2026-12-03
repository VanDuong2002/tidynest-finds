import { describe, it, expect } from "vitest";
import { readProducts } from "../src/lib/storage";
import { getNextVideoCode, getProductVideoCode } from "../src/lib/types";

describe("videoCode stability and affiliate URL integrity", () => {
  it("preserves explicit videoCode even when new products are prepended", () => {
    const existing = { videoCode: "#05" };
    expect(getProductVideoCode(existing, 14)).toBe("#05");
  });

  it("assigns the next sequential code above the highest existing videoCode", () => {
    expect(getNextVideoCode([{ videoCode: "#01" }, { videoCode: "#19" }, { videoCode: "#05" }])).toBe("#20");
    expect(getNextVideoCode([])).toBe("#01");
  });

  it("locks original published video codes and has no broken link.amazon URLs in catalog", () => {
    const products = readProducts();
    const bySlug = new Map(products.map((p) => [p.slug, p]));

    expect(bySlug.get("ninja-10-cup-specialty-coffee-maker-with-fold-away-milk-frother")?.videoCode).toBe("#05");
    expect(bySlug.get("vtopmart-airtight-pantry-food-storage-containers-set-with-labels-24-piec")?.videoCode).toBe("#11");
    expect(bySlug.get("moforoco-no-drill-adhesive-shower-caddy-shelves-with-soap-holder-3-pack")?.videoCode).toBe("#14");
    expect(bySlug.get("yecaye-rolling-under-bed-storage-containers-with-wheels-2-pack")?.videoCode).toBe("#17");

    const seenCodes = new Set<string>();
    for (const p of products) {
      expect(p.videoCode).toMatch(/^#\d{2,}$/);
      expect(seenCodes.has(p.videoCode!)).toBe(false);
      seenCodes.add(p.videoCode!);

      const host = new URL(p.affiliateUrl).hostname.toLowerCase();
      expect(host === "www.amazon.com" || host === "amazon.com" || host === "amzn.to").toBe(true);
    }
  });
});

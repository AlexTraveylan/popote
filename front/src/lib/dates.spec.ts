import { describe, expect, it } from "vitest"

import { addDays, daysBetween, expiryLabel, relativeDay, seasonOf } from "./dates"
import {
  categoryAfterKindChange,
  categoryOptions,
  formatQuantity,
  seasonsSummary,
  unitOptions,
} from "./labels"
import { resolveMember } from "./member"
import { blockingError, CACHE_MAX_AGE_MS, isFresh } from "./queries"
import { searchKey } from "./search"
import { Option } from "effect"

describe("query errors", () => {
  it("only blocks the screen when nothing is loaded yet", () => {
    expect(blockingError({ data: undefined, error: "réseau" })).toBe("réseau")
    expect(blockingError({ data: [], error: "réseau" })).toBeNull()
    expect(blockingError({ data: undefined, error: null })).toBeNull()
  })

  it("keeps the saved cache for a week", () => {
    expect(isFresh(0, CACHE_MAX_AGE_MS - 1)).toBe(true)
    expect(isFresh(0, CACHE_MAX_AGE_MS)).toBe(false)
  })
})

describe("stock category", () => {
  it("follows the family until the user picks a shelf", () => {
    expect(categoryAfterKindChange("fruits_legumes", "ingredient", "basique")).toBe("epicerie_salee")
    expect(categoryAfterKindChange("surgeles", "ingredient", "basique")).toBe("surgeles")
    expect(categoryAfterKindChange("autre", "maison", "ingredient")).toBe("autre")
    expect(categoryAfterKindChange("surgeles", "ingredient", "maison")).toBe("entretien")
  })

  it("only offers the shelves of the family, plus the current one", () => {
    expect(categoryOptions("fruit", "fruits_legumes")).toEqual(["fruits_legumes"])
    expect(categoryOptions("basique", "pain")).toContain("pain")
    expect(categoryOptions("maison", "entretien")).not.toContain("surgeles")
  })
})

describe("dates", () => {
  it("finds the meteorological season", () => {
    expect(seasonOf("2026-11-21")).toBe("automne")
    expect(seasonOf("2026-12-01")).toBe("hiver")
    expect(seasonOf("2027-02-28")).toBe("hiver")
    expect(seasonOf("2027-03-01")).toBe("printemps")
    expect(seasonOf("2027-07-14")).toBe("ete")
    expect(seasonsSummary([])).toBe("Toute l'année")
  })

  it("adds days across months", () => {
    expect(addDays("2026-11-30", 1)).toBe("2026-12-01")
    expect(addDays("2026-03-01", -1)).toBe("2026-02-28")
  })

  it("labels relative days and expiry", () => {
    expect(relativeDay("2026-11-21", "2026-11-21")).toBe("Aujourd'hui")
    expect(relativeDay("2026-11-22", "2026-11-21")).toBe("Demain")
    expect(daysBetween("2026-11-21", "2026-11-24")).toBe(3)
    expect(expiryLabel("2026-11-20", "2026-11-21")).toBe("périmé depuis 1 j")
    expect(expiryLabel("2026-11-22", "2026-11-21")).toBe("à finir demain")
  })
})

describe("labels", () => {
  it("formats quantities without trailing zeros", () => {
    expect(formatQuantity(1.5, "kg")).toBe("1.5 kg")
    expect(formatQuantity(3, "piece")).toBe("3 pc")
    expect(formatQuantity(0.25, null)).toBe("0.25")
    expect(formatQuantity(null, "g")).toBe("")
  })
})

describe("member", () => {
  it("resolves the stored member case-insensitively", () => {
    expect(resolveMember(Option.some("sam"), ["Alex", "Sam"])).toBe("Sam")
    expect(resolveMember(Option.some("Paul"), ["Alex", "Sam"])).toBeNull()
    expect(resolveMember(Option.none(), ["Alex"])).toBeNull()
  })
})

describe("search", () => {
  it("ignores accents and ligatures", () => {
    expect(searchKey("Bœuf à la CRÈME")).toBe("boeuf a la creme")
  })
})

describe("unitOptions", () => {
  it("keeps an unknown current unit selectable", () => {
    expect(unitOptions("botte")).toContain("botte")
    expect(unitOptions("g")).not.toContain("botte")
  })
})

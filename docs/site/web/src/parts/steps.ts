/// One message and what the agent did for it. The check fails once, so the work goes back. `tall` is how many beads its column has: a step that
/// took longer has more of them.
export type Step = { word: string; what: string; end?: string; tall: number; more?: [string, "live" | "bad" | "soft" | "text"][] }
export const STEPS: Step[] = [
  { word: "found", what: "discount   in src", end: "1s", tall: 4, more: [["src/invoice.py", "soft"], ["src/basket.py", "soft"]] },
  { word: "read", what: "invoice.py", tall: 3, more: [["48 lines", "soft"]] },
  { word: "changed", what: "invoice.py", end: "+1 -1", tall: 6, more: [["-  return total - discount - discount", "bad"], ["+  return total - discount", "live"]] },
  { word: "ran", what: "npm test invoice", end: "3s", tall: 8, more: [["12 passed", "soft"]] },
  { word: "failed", what: "npm test", end: "9s", tall: 13, more: [["basket.test: expected 90, got 80", "bad"], ["The work goes back to the agent.", "text"]] },
  { word: "read", what: "basket.py", tall: 3, more: [["31 lines", "soft"]] },
  { word: "changed", what: "basket.py", end: "+1 -2", tall: 7, more: [["-  total = total - discount", "bad"], ["+  total = invoice.total(items)", "live"]] },
  { word: "ran", what: "npm test basket", end: "2s", tall: 7, more: [["9 passed", "soft"]] },
  { word: "proved", what: "npm test passed", end: "8s", tall: 12, more: [["2 files changed", "soft"], ["The discount now counts once.", "text"]] },
]

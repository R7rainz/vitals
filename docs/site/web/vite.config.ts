/// Builds the page into ../public, where ../build.py puts the guide beside it. The page needs nothing from anywhere else.
import { readFileSync, readdirSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { defineConfig, runnerImport, type Plugin } from "vite"
import react from "@vitejs/plugin-react"
import tailwind from "@tailwindcss/vite"

const at = (path: string) => fileURLToPath(new URL(path, import.meta.url))
const resolve = { alias: { "@": at("src") } }
const define = { __VERSION__: JSON.stringify(readFileSync(at("../../../cli/main.blood"), "utf8").match(/VERSION: str = "([^"]+)"/)![1]) }

/// Writes the words of the page into its HTML, so that it can be read before JavaScript runs, or without it.
const written: Plugin = {
  name: "written",
  apply: "build",
  async transformIndexHtml(html) {
    const { module } = await runnerImport<{ html: string }>(at("src/written.tsx"), { configFile: false, resolve, define })
    return html.replace("<!--page-->", () => module.html)
  },
}

/// The film of the app from the README, the one for phones, a still picture of each, and the licences of others.
const along: Plugin = {
  name: "along",
  apply: "build",
  generateBundle() {
    const licences = ["THIRD-PARTY-NOTICES.md", "src/react-bits/LICENSE.md", ...readdirSync(at("src/fonts")).filter((f) => f.endsWith(".txt")).map((f) => "src/fonts/" + f)]
    this.emitFile({ type: "asset", fileName: "demo.gif", source: readFileSync(at("../../media/demo.gif")) })
    for (const fileName of ["demo-still.png", "demo-phone.gif", "demo-phone-still.png"]) this.emitFile({ type: "asset", fileName, source: readFileSync(at(fileName)) })
    this.emitFile({ type: "asset", fileName: "third-party-notices.txt", source: licences.map((f) => readFileSync(at(f), "utf8")).join("\n\n") })
  },
}

export default defineConfig({
  base: "./",
  plugins: [react(), tailwind(), written, along],
  resolve,
  define,
  build: {
    outDir: "../public", emptyOutDir: true, license: { fileName: "packages.txt" },
    // The guide uses the fonts too, by these names.
    rolldownOptions: { output: { assetFileNames: (a) => (a.names[0]?.endsWith(".woff2") ? "fonts/[name][extname]" : "assets/[name]-[hash][extname]") } },
  },
})

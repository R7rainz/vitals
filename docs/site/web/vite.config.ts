/// Builds the page into ../public, where ../build.py puts the guide beside it. The page needs nothing from anywhere else.
import { readFileSync, readdirSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { defineConfig, runnerImport, type Plugin } from "vite"
import react from "@vitejs/plugin-react"
import tailwind from "@tailwindcss/vite"

const at = (path: string) => fileURLToPath(new URL(path, import.meta.url))
const resolve = { alias: { "@": at("src") } }
const define = { __VERSION__: JSON.stringify(readFileSync(at("../../../cli/main.blood"), "utf8").match(/VERSION: str = "([^"]+)"/)![1]) }

/// Writes the words of the page and its styles into its HTML, so that it can be read as soon as that is there, before JavaScript or without it.
const written: Plugin = {
  name: "written",
  apply: "build",
  transformIndexHtml: {
    order: "post",
    async handler(html, { bundle }) {
      const { module } = await runnerImport<{ html: string }>(at("src/written.tsx"), { configFile: false, resolve, define })
      return html.replace("<!--page-->", () => module.html).replace(/<link rel="stylesheet"[^>]*href="\.\/([^"]+)">/g, (_, name) => {
        const file = bundle![name]
        delete bundle![name]
        return `<style>${String((file as { source: string }).source).replaceAll("url(../", "url(./")}</style>`
      })
    },
  },
}

/// The still pictures of the scene, the recording of the app for a wide and a narrow window, the picture for posted links, and the licences of others.
const along: Plugin = {
  name: "along",
  apply: "build",
  generateBundle() {
    const licences = ["THIRD-PARTY-NOTICES.md", ...readdirSync(at("src/fonts")).filter((f) => f.endsWith(".txt")).map((f) => "src/fonts/" + f)]
    for (const fileName of readdirSync(at("media"))) this.emitFile({ type: "asset", fileName, source: readFileSync(at("media/" + fileName)) })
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
    rolldownOptions: { output: { comments: { legal: true }, assetFileNames: (a) => (a.names[0]?.endsWith(".woff2") ? "fonts/[name][extname]" : "assets/[name]-[hash][extname]") } },
  },
})

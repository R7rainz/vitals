/// Wakes the page up: its words are in the HTML already, see `written` in vite.config.ts.
import { StrictMode } from "react"
import { hydrateRoot } from "react-dom/client"
import "./index.css"
import Page from "./Page"

hydrateRoot(document.getElementById("root")!, <StrictMode><Page /></StrictMode>)

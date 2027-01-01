/// The page as text, for the build.
import { StrictMode } from "react"
import { renderToString } from "react-dom/server"
import Page from "./Page"

export const html = renderToString(<StrictMode><Page /></StrictMode>)

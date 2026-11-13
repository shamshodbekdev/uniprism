/**
 * Entry point for the public landing page (index.html → "/").
 *
 * Deliberately independent from the Mini App entry (src/main.tsx): it does
 * not load the Telegram SDK, React Query, the router or any app state, so
 * the landing bundle stays small and fast.
 */

import React from "react";
import ReactDOM from "react-dom/client";

import Landing from "./Landing";
import "./landing.css";

const rootElement = document.getElementById("root");
if (!rootElement) {
  throw new Error("Root element #root not found");
}

ReactDOM.createRoot(rootElement).render(
  <React.StrictMode>
    <Landing />
  </React.StrictMode>,
);

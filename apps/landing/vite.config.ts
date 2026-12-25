import { defineConfig } from "vite";

// The public address, for link previews only. scripts/build_pages_site.py sets it from --base-url.
process.env.VITE_SITE_URL ??= "https://christenjacquottet.github.io/mycuts";

export default defineConfig({
  root: import.meta.dirname,
  // Relative paths, so one build works at a domain root and under a project path like /mycuts/.
  base: "./",
  build: {
    // The bundled packages are MIT licensed, which asks for their notices to travel with the code.
    license: { fileName: "third-party-licenses.md" },
  },
});

# Review-helper assets

`template.html` is the standalone renderer used by `scripts/review_helper.py build`
and served as `ui://review-helper/app.html` by `scripts/review_helper_mcp.py`.

`mcp-ext-apps.bundle.js` bundles `{ App, applyDocumentTheme, applyHostStyleVariables }`
from `@modelcontextprotocol/ext-apps@2.0.4` as `window.McpExtApps` for MCP Apps mode.
Standalone builds do not inline it.

To regenerate `mcp-ext-apps.bundle.js`:

```sh
npm install @modelcontextprotocol/ext-apps@2.0.4 esbuild
printf 'export { App, applyDocumentTheme, applyHostStyleVariables } from "@modelcontextprotocol/ext-apps";\n' > entry.js
npx esbuild entry.js --bundle --minify --format=iife --global-name=McpExtApps --outfile=mcp-ext-apps.bundle.js
```

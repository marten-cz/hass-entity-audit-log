import js from "@eslint/js";
import tseslint from "typescript-eslint";

export default tseslint.config(
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    rules: {
      "@typescript-eslint/no-explicit-any": "error",
      // Audit data must only ever be rendered through Lit's escaping templates.
      "no-restricted-imports": ["error", { patterns: ["lit/directives/unsafe-*"] }],
      "no-restricted-properties": [
        "error",
        { property: "innerHTML" },
        { property: "outerHTML" },
        { property: "insertAdjacentHTML" },
      ],
    },
  },
  // Tests reset the document between cases.
  { files: ["tests/**"], rules: { "no-restricted-properties": "off" } },
);

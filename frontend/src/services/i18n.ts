import cs from "../translations/cs.json";
import en from "../translations/en.json";

type Tree = { [key: string]: string | Tree };

/** To add a language: add translations/<code>.json and list it here. */
export const LANGUAGES: Record<string, Tree> = { en: en as Tree, cs: cs as Tree };

function lookup(tree: Tree, key: string): string | undefined {
  let node: string | Tree | undefined = tree;
  for (const part of key.split(".")) {
    if (typeof node !== "object") return undefined;
    node = node[part];
  }
  return typeof node === "string" ? node : undefined;
}

export type Localize = {
  (key: string, params?: Record<string, unknown>): string;
  /** The translation, or undefined when none exists. */
  maybe(key: string): string | undefined;
  language: string;
};

export function localizer(language: string | undefined): Localize {
  const code = (language ?? "en").split("-")[0];
  const tree = LANGUAGES[code] ?? LANGUAGES.en;
  const maybe = (key: string) => lookup(tree, key) ?? lookup(LANGUAGES.en, key);
  const t = ((key: string, params: Record<string, unknown> = {}) =>
    (maybe(key) ?? key).replace(/\{(\w+)\}/g, (_, name) => String(params[name] ?? ""))) as Localize;
  t.maybe = maybe;
  t.language = LANGUAGES[code] ? (language as string) : "en";
  return t;
}

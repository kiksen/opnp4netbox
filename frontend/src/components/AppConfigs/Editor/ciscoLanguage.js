import {
  HighlightStyle,
  StreamLanguage,
  syntaxHighlighting,
} from "@codemirror/language";
import { tags as t } from "@lezer/highlight";

// There is no cisco mode in @codemirror/legacy-modes, so this is a small
// hand written tokenizer. It does not try to understand the config, it only
// makes it readable.

// commands which start a line or a sub mode
const KEYWORDS = new Set([
  "aaa",
  "access-list",
  "accounting",
  "authentication",
  "authorization",
  "aux",
  "banner",
  "boot",
  "channel-group",
  "con",
  "crypto",
  "default",
  "deny",
  "description",
  "duplex",
  "enable",
  "encapsulation",
  "end",
  "exec-timeout",
  "exit",
  "hostname",
  "hold-queue",
  "interface",
  "ip",
  "ipv6",
  "key",
  "line",
  "logging",
  "login",
  "mtu",
  "network",
  "no",
  "ntp",
  "password",
  "permit",
  "privilege",
  "radius",
  "router",
  "secret",
  "service",
  "shutdown",
  "snmp-server",
  "spanning-tree",
  "speed",
  "standby",
  "switchport",
  "tacacs",
  "transport",
  "username",
  "version",
  "vlan",
  "vrf",
  "vty",
]);

// values and modifiers
const ATOMS = new Set([
  "access",
  "active",
  "add",
  "allowed",
  "any",
  "auto",
  "down",
  "eq",
  "full",
  "half",
  "host",
  "in",
  "log",
  "mode",
  "native",
  "off",
  "on",
  "out",
  "passive",
  "remove",
  "trunk",
  "up",
]);

const ciscoMode = {
  name: "cisco",

  startState() {
    return { inBanner: false };
  },

  token(stream, state) {
    // banner motd ^C ... ^C - everything up to the closing delimiter is text
    if (state.inBanner) {
      if (stream.match(/^\^C?/)) {
        state.inBanner = false;
        return "string";
      }
      stream.skipToEnd();
      return "string";
    }

    if (stream.eatSpace()) return null;

    // a line starting with "!" is a comment / separator
    if (stream.peek() === "!") {
      stream.skipToEnd();
      return "comment";
    }

    // quoted strings
    const quote = stream.peek();
    if (quote === '"' || quote === "'") {
      stream.next();
      while (!stream.eol()) {
        if (stream.next() === quote) break;
      }
      return "string";
    }

    // ipv4 address / prefix / netmask - must come before bare numbers
    if (stream.match(/^\d{1,3}(?:\.\d{1,3}){3}(?:\/\d{1,2})?\b/)) {
      return "number";
    }

    // bare numbers: vlan ids, timers, acl numbers
    if (stream.match(/^\d+\b/)) return "number";

    // interface names: GigabitEthernet1/0/1, Te1/0/1, Vlan10, Port-channel3, Lo0
    // must come before the generic word rule
    if (stream.match(/^[A-Za-z][A-Za-z-]*\d+(?:\/\d+)*(?:\.\d+)?\b/)) {
      return "typeName";
    }

    const word = stream.match(/^[A-Za-z][\w.-]*/);
    if (word) {
      const value = word[0].toLowerCase();
      if (value === "banner") {
        state.inBanner = true;
        return "keyword";
      }
      if (KEYWORDS.has(value)) return "keyword";
      if (ATOMS.has(value)) return "atom";
      return null;
    }

    stream.next();
    return null;
  },

  languageData: {
    commentTokens: { line: "!" },
  },

  // custom token names have to be declared, the built in ones
  // (keyword/comment/string/number/atom) are resolved by StreamLanguage itself
  tokenTable: {
    typeName: t.typeName,
  },
};

// colors taken from themes/adminGreen.js (lightAdminTheme) - main.jsx only
// ever mounts the light theme, so one palette is enough
const ciscoHighlightStyle = HighlightStyle.define([
  { tag: t.comment, color: "#6A737D", fontStyle: "italic" },
  { tag: t.keyword, color: "#0D4A26", fontWeight: "bold" },
  { tag: t.atom, color: "#8A5A00" },
  { tag: t.number, color: "#0066CC" },
  { tag: t.typeName, color: "#1A7A40", fontWeight: "bold" },
  { tag: t.string, color: "#C0392B" },
]);

/**
 * Extension bundle for <CodeMirror extensions={[cisco()]} />
 */
export function cisco() {
  return [
    StreamLanguage.define(ciscoMode),
    syntaxHighlighting(ciscoHighlightStyle),
  ];
}

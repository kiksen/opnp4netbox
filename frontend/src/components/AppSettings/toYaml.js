const yamlValue = (v) =>
  typeof v === "string" && /^[\w./-]+$/.test(v) ? v : JSON.stringify(v);

// NetBox filters are flat (key: scalar or list), so a tiny renderer is enough
export const toYaml = (filters) =>
  filters
    .map((f) =>
      Object.entries(f)
        .map(([k, v], i) => `${i === 0 ? "- " : "  "}${k}: ${yamlValue(v)}`)
        .join("\n"),
    )
    .join("\n");

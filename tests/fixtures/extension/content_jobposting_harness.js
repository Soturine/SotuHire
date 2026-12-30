const fs = require("fs");
const path = require("path");
const vm = require("vm");

const posting = {
  "@context": "https://schema.org",
  "@type": "https://schema.org/JobPosting",
  title: "Pessoa Desenvolvedora Backend",
  description: "<p>Construa APIs <strong>Python</strong>.</p>",
  hiringOrganization: {
    "@type": "Organization",
    name: "Empresa Exemplo",
  },
  jobLocation: {
    "@type": "Place",
    address: {
      "@type": "PostalAddress",
      addressLocality: "Recife",
      addressRegion: "PE",
      addressCountry: { "@type": "Country", name: "Brasil" },
    },
  },
};

const deep = (levels) => {
  let value = "end";
  for (let i = 0; i < levels; i += 1) value = { next: value };
  return value;
};
// JSON.stringify overflows on the deep case that JSON.parse accepts.
const serialize = (value) => {
  let depth = 0;
  let node = value;
  while (node && typeof node === "object" && "next" in node && depth < 1000) {
    node = node.next;
    depth += 1;
  }
  if (depth < 1000) return JSON.stringify(value);
  return `${'{"next":'.repeat(30_000)}1${"}".repeat(30_000)}`;
};
const SCENARIOS = {
  nested: { scripts: [{ mainEntity: { list: [{ "@type": "Thing" }, posting] } }] },
  // A results page: the vacancy open in it is the one whose title the heading repeats.
  several: {
    heading: "Analista de Dados",
    scripts: [[posting, { ...posting, title: "Analista de Dados", description: "SQL" }]],
  },
  unrelated: {
    heading: "Vagas em Recife",
    scripts: [[posting, { ...posting, title: "Analista de Dados" }]],
  },
  hostile: {
    scripts: [
      {
        ...posting,
        title: { "@value": "not text" },
        name: "Título em texto",
        hiringOrganization: { name: { nested: true } },
        baseSalary: deep(40),
        identifier: "x".repeat(50_000),
        unknownField: "dropped",
      },
    ],
  },
  tooDeep: { scripts: [deep(30_000)] },
  tooLarge: { scripts: [{ ...posting, padding: "x".repeat(600 * 1024) }] },
};
const scenario = SCENARIOS[process.argv[3] || "nested"];
const heading = scenario.heading ? { innerText: scenario.heading } : null;
const body = { innerText: "Requisitos\n\n  Python   e SQL\nTexto visível" };
let listener;

global.window = {
  location: {
    href: "https://jobs.example/vaga/42?utm_source=test",
    hostname: "jobs.example",
    pathname: "/vaga/42",
  },
};
global.document = {
  title: "Título genérico",
  body,
  querySelector: (selector) => (selector === "h1" ? heading : null),
  querySelectorAll: (selector) => {
    if (selector === "main, article, [role='main']") return [body];
    if (selector === "script[type='application/ld+json']") {
      return scenario.scripts.map((value) => ({ textContent: serialize(value) }));
    }
    return [];
  },
};
// Enough of an inert document for stripHtml: tags dropped, line breaks kept.
global.DOMParser = class {
  parseFromString(html) {
    const [first, ...rest] = html.split("<");
    const text = rest.map((part) => part.slice(part.indexOf(">") + 1));
    return { querySelectorAll: () => [], body: { textContent: [first, ...text].join("") } };
  }
};
global.chrome = {
  runtime: {
    onMessage: {
      addListener(callback) {
        listener = callback;
      },
    },
  },
};

const source = fs.readFileSync(
  path.resolve(process.argv[2], "content.js"),
  "utf8",
);
vm.runInThisContext(source, { filename: "content.js" });

let response;
listener({ type: "SOTUHIRE_CAPTURE" }, {}, (payload) => {
  response = payload;
});
process.stdout.write(JSON.stringify(response[process.argv[4] || "capture"]));

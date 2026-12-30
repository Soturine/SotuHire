(() => {
  const MAX_JSON_LD_SCRIPTS = 20;
  const MAX_JSON_LD_CHARS = 512 * 1024;
  const MAX_JSON_LD_DEPTH = 8;
  const MAX_JSON_LD_NODES = 5000;
  const POSTING_FIELDS = [
    "@context",
    "@type",
    "title",
    "description",
    "datePosted",
    "validThrough",
    "employmentType",
    "hiringOrganization",
    "jobLocation",
    "jobLocationType",
    "applicantLocationRequirements",
    "baseSalary",
    "identifier",
    "url",
  ];
  // Collapses spaces but keeps line breaks: a vacancy's headings and lists depend on them.
  const lines = (value) =>
    String(value || "")
      .replace(/[^\S\n]+/g, " ")
      .replace(/ ?\n[ \n]*/g, "\n")
      .trim();
  // github_injected.js defines this on GitHub: its own button is never part of the page read.
  const readPage = (read) =>
    globalThis.SotuHireReadWithoutInjected
      ? globalThis.SotuHireReadWithoutInjected(read)
      : read();
  const text = (element) => (element?.innerText || "").replace(/\s+/g, " ").trim();
  const firstText = (selectors) => {
    for (const selector of selectors) {
      const value = text(document.querySelector(selector));
      if (value) return value;
    }
    return "";
  };
  const pageText = () => {
    const candidates = [...document.querySelectorAll("main, article, [role='main']")];
    const read = (element) => lines(element?.innerText);
    const preferred = candidates.map(read).sort((a, b) => b.length - a.length)[0];
    return (preferred || read(document.body)).slice(0, 200000);
  };
  const company = () =>
    firstText([
      "[data-company-name]",
      ".company-name",
      ".job-details-jobs-unified-top-card__company-name",
      "[class*='company']"
    ]).slice(0, 500);
  const jobLocation = () =>
    firstText([
      "[data-location]",
      ".job-location",
      ".job-details-jobs-unified-top-card__primary-description-container",
      "[class*='location']"
    ]).slice(0, 500);
  const stripHtml = (value) => {
    // An inert document: assigning innerHTML to a node of the page would fetch its images.
    const parsed = new DOMParser().parseFromString(
      String(value || "")
        .slice(0, MAX_JSON_LD_CHARS)
        .replace(/<(?:br|hr)\b[^>]*>|<\/(?:p|div|li|ul|ol|h[1-6]|tr|section)\s*>/gi, "$&\n"),
      "text/html",
    );
    parsed.querySelectorAll("script, style, noscript, template").forEach((node) => node.remove());
    return lines(parsed.body?.textContent);
  };
  const plain = (value) => (typeof value === "string" ? value.trim() : "");
  // The page is untrusted: every walk over its JSON-LD is bounded in size, depth and nodes.
  const jobPostingsIn = (root) => {
    const found = [];
    const pending = [[root, 0]];
    let visited = 0;
    while (pending.length && visited < MAX_JSON_LD_NODES) {
      const [value, depth] = pending.shift();
      visited += 1;
      if (!value || typeof value !== "object" || depth > MAX_JSON_LD_DEPTH) continue;
      if (!Array.isArray(value)) {
        const types = Array.isArray(value["@type"]) ? value["@type"] : [value["@type"]];
        if (
          types.some(
            (type) => plain(type).toLowerCase().split(/[\/#]/).pop() === "jobposting",
          )
        ) {
          found.push(value);
          continue;
        }
      }
      for (const nested of Object.values(value).slice(0, MAX_JSON_LD_NODES)) {
        pending.push([nested, depth + 1]);
      }
    }
    return found;
  };
  const sameText = (left, right) =>
    Boolean(left) && left.localeCompare(right, undefined, { sensitivity: "base" }) === 0;
  const structuredJobPosting = (heading) => {
    const postings = [];
    const scripts = [
      ...document.querySelectorAll("script[type='application/ld+json']"),
    ].slice(0, MAX_JSON_LD_SCRIPTS);
    for (const script of scripts) {
      const source = script.textContent || "";
      if (source.length > MAX_JSON_LD_CHARS) continue;
      try {
        postings.push(...jobPostingsIn(JSON.parse(source || "null")));
      } catch (_error) {
        // Invalid JSON-LD is ignored; semantic and visible-text fallbacks remain available.
      }
    }
    if (postings.length < 2) return postings[0] || null;
    // A page that lists several vacancies: use the one it is about, or none.
    const here = window.location.href.split(/[?#]/)[0];
    return (
      postings.find((item) => plain(item.url).split(/[?#]/)[0] === here) ||
      postings.find((item) => sameText(plain(item.title || item.name), heading)) ||
      null
    );
  };
  // Only what the Local Companion keeps, so one hostile field cannot refuse the whole capture.
  const boundedPosting = (posting) =>
    Object.fromEntries(
      POSTING_FIELDS.filter((key) => posting?.[key] != null)
        .map((key) => [
          key,
          typeof posting[key] === "string" ? posting[key].slice(0, 20000) : posting[key],
        ])
        .filter(([, value]) => {
          try {
            return JSON.stringify(value).length <= 30000 && nesting(value) <= MAX_JSON_LD_DEPTH;
          } catch (_error) {
            return false; // nested past the engine's own limit
          }
        }),
    );
  const nesting = (value) =>
    value && typeof value === "object"
      ? 1 + Math.max(0, ...Object.values(value).map(nesting))
      : 0;
  const structuredCompany = (posting) => {
    const organization = posting?.hiringOrganization;
    return typeof organization === "string"
      ? organization
      : plain(organization?.name);
  };
  const structuredLocation = (posting) => {
    const locations = Array.isArray(posting?.jobLocation)
      ? posting.jobLocation
      : [posting?.jobLocation];
    const values = locations
      .slice(0, 20)
      .map((item) => item?.address || item)
      .filter(Boolean)
      .map((address) => {
        if (typeof address === "string") return address;
        const country =
          typeof address.addressCountry === "string"
            ? address.addressCountry
            : address.addressCountry?.name;
        return [
          address.addressLocality,
          address.addressRegion,
          country,
        ]
          .map(plain)
          .filter(Boolean)
          .join(", ");
      })
      .filter(Boolean);
    if (values.length) return values.join(" · ");
    return plain(posting?.jobLocationType);
  };
  // Where each field came from, so the popup can say how much of the reading to trust. It stays in
  // the popup: the capture sent to SotuHire keeps its own contract.
  const reading = (posting, captured) => {
    const origin = (published, value) => (published ? "published" : value ? "visible" : "missing");
    const frame = [...document.querySelectorAll("iframe[src]")].find((item) => {
      const box = item.getBoundingClientRect();
      return box.width >= 300 && box.height >= 300 && hostOf(item.src) !== location.hostname;
    });
    return {
      job_title: origin(plain(posting?.title) || plain(posting?.name), captured.job_title),
      company: origin(structuredCompany(posting), captured.company),
      location: origin(structuredLocation(posting), captured.location),
      description: origin(stripHtml(plain(posting?.description)), captured.description),
      characters: captured.description.length,
      // A vacancy inside another site's frame is out of reach of this page's permission.
      frame_host: captured.description.length < 600 && frame ? hostOf(frame.src) : "",
    };
  };
  const hostOf = (value) => {
    try {
      return new URL(value, document.baseURI).hostname;
    } catch (_error) {
      return "";
    }
  };
  // SotuHire keeps up to 2048 characters: past that, what is after "?" is tracking, not the vacancy.
  const address = (value) => (value.length > 2048 ? value.split(/[?#]/)[0].slice(0, 2048) : value);
  const readVacancy = () => {
    const visible = pageText();
    const heading = firstText(["h1", "[role='heading'][aria-level='1']", "h2"]);
    const posting = structuredJobPosting(heading);
    const structuredDescription = stripHtml(plain(posting?.description));
    const title = plain(posting?.title) || plain(posting?.name) || heading || document.title;
    const captured = {
      kind: "job",
      page_title: document.title.slice(0, 500),
      url: address(window.location.href),
      domain: window.location.hostname,
      visible_text: visible,
      job_title: title.slice(0, 500),
      company: structuredCompany(posting).slice(0, 500) || company(),
      location: structuredLocation(posting).slice(0, 500) || jobLocation(),
      description: (structuredDescription || visible).slice(0, 100000),
      extraction_strategy: posting ? "schema_org_jobposting" : "semantic_visible_text",
      structured_data: boundedPosting(posting),
      captured_at: new Date().toISOString(),
      collection_method: "browser_assisted_capture"
    };
    return { capture: captured, reading: reading(posting, captured) };
  };
  const applicationRows = () => {
    const selectors = [
      "[data-job-id]",
      "[data-testid*='job']",
      "[data-testid*='vaga']",
      "li.jobs-job-tracker-list-item",
      "[class*='job-tracker'] li",
      "[class*='application'] li",
      "[class*='job-card']",
      "[class*='vacancy']",
      "[class*='vaga']",
      "[class*='opportunity']"
    ];
    const rows = [...document.querySelectorAll(selectors.join(","))];
    const seen = new Set();
    return rows
      .map((row) => {
        const rowText = text(row).slice(0, 4000);
        const anchor = row.querySelector("a[href]");
        const title = text(row.querySelector("h1,h2,h3,[class*='title'],[data-testid*='title']")) || text(anchor);
        const rowCompany = text(row.querySelector("[class*='company'],[class*='employer'],[data-testid*='company']"));
        const rowLocation = text(row.querySelector("[class*='location'],[data-testid*='location']"));
        const url = anchor?.href || window.location.href;
        return {
          kind: "job",
          page_title: (title || document.title).slice(0, 500),
          url: address(url),
          domain: new URL(url).hostname,
          visible_text: rowText,
          job_title: title.slice(0, 500),
          company: rowCompany.slice(0, 500),
          location: rowLocation.slice(0, 500),
          description: rowText,
          captured_at: new Date().toISOString(),
          collection_method: "browser_assisted_capture"
        };
      })
      .filter((item) => {
        const key = `${item.job_title}|${item.company}|${item.url}`;
        if (!item.job_title || seen.has(key)) return false;
        seen.add(key);
        return true;
      })
      .slice(0, 500);
  };
  const projectCapture = (deep = false) => {
    const parts = window.location.pathname.split("/").filter(Boolean);
    const github = window.location.hostname.toLowerCase() === "github.com";
    const pageType = github
      ? (parts.length >= 2 ? "github_repo" : "github_profile")
      : "portfolio";
    const links = [...document.querySelectorAll("a[href]")];
    const files = links
      .map((anchor) => anchor.getAttribute("title") || anchor.getAttribute("href") || "")
      .filter((value) => /(^|\/)(README|src|app|modules|tests|docs|\.github|package\.json|pyproject\.toml|requirements\.txt|Dockerfile)/i.test(value))
      .slice(0, deep ? 200 : 80);
    const commitMessages = [...document.querySelectorAll(
      "[data-testid*='commit'] a, [class*='commit'] a, a[href*='/commit/']"
    )].map(text).filter(Boolean).slice(0, deep ? 200 : 30);
    const topics = [...document.querySelectorAll("[data-octo-click*='topic'], [class*='topic']")]
      .map(text).filter(Boolean).slice(0, 100);
    const languages = [...document.querySelectorAll("[aria-label*='language'], [class*='language']")]
      .map(text).filter(Boolean).slice(0, 100);
    const readme = firstText([
      "#readme",
      "article.markdown-body",
      "[data-testid='readme']",
      "[class*='readme']"
    ]);
    return {
      url: address(window.location.href),
      owner: github ? (parts[0] || "") : "",
      repo: github ? (parts[1] || "") : "",
      title: (firstText(["h1", "title"]) || document.title).slice(0, 500),
      page_type: pageType,
      visible_text: pageText(),
      readme_text: readme.slice(0, 100000),
      files_sampled: [...new Set(files)],
      commit_messages: [...new Set(commitMessages)],
      languages: [...new Set(languages)],
      topics: [...new Set(topics)],
      analysis_result: { use_github_api: pageType === "github_repo" },
      provider_used: "local"
    };
  };

  chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (message.type === "SOTUHIRE_CAPTURE") sendResponse(readPage(readVacancy));
    if (message.type === "SOTUHIRE_APPLICATIONS") sendResponse(readPage(() => ({ applications: applicationRows() })));
    if (message.type === "SOTUHIRE_PROJECT") {
      sendResponse(readPage(() => ({ project: projectCapture(Boolean(message.deep)) })));
    }
    return true;
  });
})();

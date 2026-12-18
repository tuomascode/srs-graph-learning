import crypto from "node:crypto";
import { EventEmitter } from "node:events";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import { buildQueue } from "../../src/lib/queue.js";
import { addDays } from "../../src/lib/sm2.js";

// ---------------------------------------------------------------------------
// Fixture builders
// ---------------------------------------------------------------------------

const TODAY = new Date().toISOString().slice(0, 10);

function makeFlashMeta() {
  return {
    schemaVersion: 2,
    id: crypto.randomUUID(),
    cards: {
      content: { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount: 0 },
      graph: { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount: 0 },
    },
    exercises: {},
  };
}

function buildFixture(root) {
  fs.writeFileSync(path.join(root, "graph.json"), JSON.stringify({ edges: [] }));

  const scopeDir = path.join(root, "scope-a");
  fs.mkdirSync(scopeDir);
  fs.writeFileSync(path.join(scopeDir, "index.md"), "Scope A");
  fs.writeFileSync(
    path.join(scopeDir, "graph.json"),
    JSON.stringify({
      learningComplete: true,
      edges: [{ source: "node-x", target: "node-y" }],
      nodes: { "node-w": { nodeType: "exercise" } },
    }),
  );
  fs.writeFileSync(path.join(scopeDir, "flash-meta.json"), JSON.stringify(makeFlashMeta()));

  for (const name of ["node-x", "node-y", "node-z", "node-w"]) {
    const dir = path.join(scopeDir, name);
    fs.mkdirSync(dir);
    fs.writeFileSync(path.join(dir, "index.md"), `${name} content`);
    fs.writeFileSync(path.join(dir, "flash-meta.json"), JSON.stringify(makeFlashMeta()));
  }
}

// ---------------------------------------------------------------------------
// Mock req / res helpers
// ---------------------------------------------------------------------------

function mockGet(url, headers = {}) {
  return { method: "GET", url, headers };
}

function mockPost(url, body, headers = {}) {
  const em = new EventEmitter();
  em.method = "POST";
  em.url = url;
  em.headers = headers;
  process.nextTick(() => {
    em.emit("data", Buffer.from(typeof body === "string" ? body : JSON.stringify(body)));
    em.emit("end");
  });
  return em;
}

function makeRes() {
  const chunks = [];
  const res = {
    statusCode: 0,
    _headers: {},
    setHeader(k, v) { res._headers[k] = v; },
    end(data) { if (data != null) chunks.push(Buffer.isBuffer(data) ? data : Buffer.from(data)); },
    json() { return JSON.parse(Buffer.concat(chunks).toString()); },
  };
  return res;
}

// ---------------------------------------------------------------------------
// Suite setup — isolated temp dir + fresh module import with that dir as MAP_ROOT
// ---------------------------------------------------------------------------

let tmpDir;
let middleware;

beforeAll(async () => {
  tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "fsapi-test-"));
  buildFixture(tmpDir);
  process.env.FLASHCARD_MAP_DIR = tmpDir;
  vi.resetModules();
  const mod = await import("../../plugin/fs-api.mjs");
  middleware = mod.fsApiMiddleware;
});

afterAll(() => {
  fs.rmSync(tmpDir, { recursive: true, force: true });
});

async function call(req) {
  const res = makeRes();
  let forwarded = false;
  await middleware(req, res, () => { forwarded = true; });
  return { res, forwarded };
}

// ---------------------------------------------------------------------------
// GET /api/graph
// ---------------------------------------------------------------------------

describe("GET /api/graph", () => {
  it("returns nodes, edges, scopes, and settings", async () => {
    const { res } = await call(mockGet("/api/graph"));
    expect(res.statusCode).toBe(200);
    const body = res.json();
    expect(body.scopes).toHaveLength(1);
    expect(body.scopes[0].id).toBe("scope-a");
    expect(body.nodes.map((n) => n.id).sort()).toEqual([
      "scope-a/node-w", "scope-a/node-x", "scope-a/node-y", "scope-a/node-z",
    ]);
    expect(body.edges).toHaveLength(1);
    expect(body.settings).toBeDefined();
    expect(body.mapRoot).toBeUndefined();
  });

  it("exposes position from graph.json nodes map when present", async () => {
    const scopeDir = path.join(tmpDir, "scope-a");
    fs.writeFileSync(
      path.join(scopeDir, "graph.json"),
      JSON.stringify({
        learningComplete: true,
        edges: [{ source: "node-x", target: "node-y" }],
        nodes: { "node-x": { nodeType: "content", position: { x: 100, y: 200 } } },
      }),
    );
    vi.resetModules();
    const mod = await import("../../plugin/fs-api.mjs");
    const mw = mod.fsApiMiddleware;
    const res = makeRes();
    await mw(mockGet("/api/graph"), res, () => {});
    const body = res.json();
    const nodeX = body.nodes.find((n) => n.id === "scope-a/node-x");
    expect(nodeX.position).toEqual({ x: 100, y: 200 });
    const nodeY = body.nodes.find((n) => n.id === "scope-a/node-y");
    expect(nodeY.position).toBeNull();
    // Restore original graph.json (including node-w's exercise classification) for subsequent tests
    fs.writeFileSync(
      path.join(scopeDir, "graph.json"),
      JSON.stringify({
        learningComplete: true,
        edges: [{ source: "node-x", target: "node-y" }],
        nodes: { "node-w": { nodeType: "exercise" } },
      }),
    );
  });
});

describe("GET /api/graph → buildQueue — edge direction", () => {
  it("graph.json edge A → B makes A the earlier study card", async () => {
    const graphPath = path.join(tmpDir, "scope-a", "graph.json");
    const original = fs.readFileSync(graphPath, "utf8");
    // node-z sorts after node-x alphabetically, so only the edge can put it first
    fs.writeFileSync(graphPath, JSON.stringify({
      learningComplete: true,
      edges: [{ source: "node-z", target: "node-x" }],
      nodes: { "node-w": { nodeType: "exercise" } },
    }));
    try {
      const { res } = await call(mockGet("/api/graph"));
      const { nodes, edges } = res.json();
      expect(edges).toEqual([{ source: "scope-a/node-z", target: "scope-a/node-x" }]);
      const ids = buildQueue(nodes, ["content"], 100, TODAY, [], edges).map((c) => c.nodeId);
      expect(ids.indexOf("scope-a/node-z")).toBeLessThan(ids.indexOf("scope-a/node-x"));
    } finally {
      fs.writeFileSync(graphPath, original);
    }
  });
});

// ---------------------------------------------------------------------------
// GET /api/settings
// ---------------------------------------------------------------------------

describe("GET /api/settings", () => {
  it("returns default dailyLimit when no settings file", async () => {
    const sf = path.join(tmpDir, "flash-settings.json");
    if (fs.existsSync(sf)) fs.unlinkSync(sf);
    const { res } = await call(mockGet("/api/settings"));
    expect(res.statusCode).toBe(200);
    expect(res.json().dailyLimit).toBe(20);
  });
});

// ---------------------------------------------------------------------------
// POST /api/settings
// ---------------------------------------------------------------------------

describe("POST /api/settings", () => {
  it("persists a new dailyLimit", async () => {
    const { res } = await call(mockPost("/api/settings", { dailyLimit: 42 }));
    expect(res.statusCode).toBe(200);
    expect(res.json().ok).toBe(true);
    const { res: res2 } = await call(mockGet("/api/settings"));
    expect(res2.json().dailyLimit).toBe(42);
  });
});

// ---------------------------------------------------------------------------
// POST /api/flash-meta
// ---------------------------------------------------------------------------

describe("POST /api/flash-meta", () => {
  it("updates a content card state", async () => {
    const state = { easiness: 2.8, interval: 3, repetitions: 1, nextReview: TODAY, seenCount: 1 };
    const { res } = await call(
      mockPost("/api/flash-meta", { nodeId: "scope-a/node-x", cardType: "content", state }),
    );
    expect(res.statusCode).toBe(200);
    const meta = JSON.parse(
      fs.readFileSync(path.join(tmpDir, "scope-a", "node-x", "flash-meta.json"), "utf8"),
    );
    expect(meta.cards.content.easiness).toBe(2.8);
    expect(meta.cards.content.interval).toBe(3);
  });

  it("returns 404 when node flash-meta.json does not exist", async () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount: 0 };
    const { res } = await call(
      mockPost("/api/flash-meta", { nodeId: "scope-a/ghost", cardType: "content", state }),
    );
    expect(res.statusCode).toBe(404);
  });

  it("returns 400 when required fields are missing", async () => {
    const { res } = await call(mockPost("/api/flash-meta", { cardType: "content" }));
    expect(res.statusCode).toBe(400);
  });

  it("exercise cardType writes into cards.content, clamped to tomorrow", async () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 1, nextReview: TODAY, seenCount: 1 };
    const { res } = await call(
      mockPost("/api/flash-meta", { nodeId: "scope-a/node-y", cardType: "exercise", state }),
    );
    expect(res.statusCode).toBe(200);
    const meta = JSON.parse(
      fs.readFileSync(path.join(tmpDir, "scope-a", "node-y", "flash-meta.json"), "utf8"),
    );
    expect(meta.cards.content.nextReview > TODAY).toBe(true);
    expect(meta.cards.content.repetitions).toBe(1);
  });

  it("exercise cardType does not require a filename", async () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount: 0 };
    const { res } = await call(
      mockPost("/api/flash-meta", { nodeId: "scope-a/node-x", cardType: "exercise", state }),
    );
    expect(res.statusCode).toBe(200);
  });

  it("marks a content card introducedOn today the first time it's rated", async () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 1, nextReview: TODAY, seenCount: 1 };
    await call(mockPost("/api/flash-meta", { nodeId: "scope-a/node-z", cardType: "content", state }));
    const meta = JSON.parse(
      fs.readFileSync(path.join(tmpDir, "scope-a", "node-z", "flash-meta.json"), "utf8"),
    );
    expect(meta.cards.content.introducedOn).toBe(TODAY);
  });

  it("preserves introducedOn across a later same-day rating of an already-seen content card", async () => {
    // node-z was just introduced above; rate it again as a same-day review.
    const state = { easiness: 2.6, interval: 2, repetitions: 2, nextReview: TODAY, seenCount: 2 };
    await call(mockPost("/api/flash-meta", { nodeId: "scope-a/node-z", cardType: "content", state }));
    const meta = JSON.parse(
      fs.readFileSync(path.join(tmpDir, "scope-a", "node-z", "flash-meta.json"), "utf8"),
    );
    expect(meta.cards.content.introducedOn).toBe(TODAY);
  });

  it("marks an exercise's shared content bucket with introducedOn the first time it's rated", async () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 1, nextReview: TODAY, seenCount: 1 };
    await call(mockPost("/api/flash-meta", { nodeId: "scope-a/node-w", cardType: "exercise", state }));
    const meta = JSON.parse(
      fs.readFileSync(path.join(tmpDir, "scope-a", "node-w", "flash-meta.json"), "utf8"),
    );
    expect(meta.cards.content.introducedOn).toBe(TODAY);
  });
});

describe("POST /api/flash-meta — back-dated reviewDate", () => {
  const YESTERDAY = addDays(TODAY, -1);
  const readMeta = (name) =>
    JSON.parse(fs.readFileSync(path.join(tmpDir, "scope-a", name, "flash-meta.json"), "utf8"));
  const resetMeta = (name) =>
    fs.writeFileSync(path.join(tmpDir, "scope-a", name, "flash-meta.json"), JSON.stringify(makeFlashMeta()));

  it("marks introducedOn with the reviewDate instead of today", async () => {
    resetMeta("node-z");
    const state = { easiness: 2.5, interval: 1, repetitions: 1, nextReview: TODAY, seenCount: 1 };
    const { res } = await call(
      mockPost("/api/flash-meta", { nodeId: "scope-a/node-z", cardType: "content", state, reviewDate: YESTERDAY }),
    );
    expect(res.statusCode).toBe(200);
    expect(readMeta("node-z").cards.content.introducedOn).toBe(YESTERDAY);
  });

  it("clamps exercises to the day after reviewDate, not the day after today", async () => {
    resetMeta("node-w");
    const state = { easiness: 2.5, interval: 1, repetitions: 1, nextReview: YESTERDAY, seenCount: 1 };
    await call(
      mockPost("/api/flash-meta", { nodeId: "scope-a/node-w", cardType: "exercise", state, reviewDate: YESTERDAY }),
    );
    expect(readMeta("node-w").cards.content.nextReview).toBe(TODAY);
  });

  it("rejects a future reviewDate", async () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 1, nextReview: TODAY, seenCount: 1 };
    const { res } = await call(
      mockPost("/api/flash-meta", { nodeId: "scope-a/node-z", cardType: "content", state, reviewDate: addDays(TODAY, 2) }),
    );
    expect(res.statusCode).toBe(400);
  });

  it("rejects a malformed reviewDate", async () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 1, nextReview: TODAY, seenCount: 1 };
    const { res } = await call(
      mockPost("/api/flash-meta", { nodeId: "scope-a/node-z", cardType: "content", state, reviewDate: "yesterday" }),
    );
    expect(res.statusCode).toBe(400);
  });
});

// ---------------------------------------------------------------------------
// GET /api/graph — stats.newCardsToday
// ---------------------------------------------------------------------------

describe("GET /api/graph — stats.newCardsToday", () => {
  it("counts content and exercise nodes introduced today, sharing one total", async () => {
    // Deterministic, independent of any earlier test's mutations in this file.
    const baseCard = { easiness: 2.5, interval: 1, repetitions: 1, nextReview: TODAY, seenCount: 1 };
    const writeIntroducedOn = (name, introducedOn) => {
      const metaPath = path.join(tmpDir, "scope-a", name, "flash-meta.json");
      const meta = JSON.parse(fs.readFileSync(metaPath, "utf8"));
      meta.cards.content = introducedOn ? { ...baseCard, introducedOn } : { ...baseCard };
      fs.writeFileSync(metaPath, JSON.stringify(meta));
    };
    writeIntroducedOn("node-x", TODAY);   // content node, introduced today
    writeIntroducedOn("node-y", null);    // content node, NOT introduced today
    writeIntroducedOn("node-z", TODAY);   // content node, introduced today
    writeIntroducedOn("node-w", TODAY);   // node-w is nodeType "exercise" — now counts too

    const { res } = await call(mockGet("/api/graph"));
    const body = res.json();
    expect(body.stats.newCardsToday).toBe(3);
  });
});

// ---------------------------------------------------------------------------
// POST /api/freeze, POST /api/unfreeze
// ---------------------------------------------------------------------------

describe("POST /api/freeze / POST /api/unfreeze", () => {
  function settingsFilePath() {
    return path.join(tmpDir, "flash-settings.json");
  }

  function resetSettings() {
    if (fs.existsSync(settingsFilePath())) fs.unlinkSync(settingsFilePath());
  }

  it("returns 400 when unfreezing while not frozen", async () => {
    resetSettings();
    const { res } = await call(mockPost("/api/unfreeze", {}));
    expect(res.statusCode).toBe(400);
  });

  it("freezing sets frozenSince, and freezing again while frozen returns 400", async () => {
    resetSettings();
    const { res } = await call(mockPost("/api/freeze", {}));
    expect(res.statusCode).toBe(200);
    expect(res.json().frozenSince).toMatch(/^\d{4}-\d{2}-\d{2}$/);

    const { res: getRes } = await call(mockGet("/api/settings"));
    expect(getRes.json().frozenSince).toBe(res.json().frozenSince);

    const { res: secondFreeze } = await call(mockPost("/api/freeze", {}));
    expect(secondFreeze.statusCode).toBe(400);
  });

  it("unfreezing the same day as freezing clears frozenSince without changing any dates", async () => {
    // Frozen (today) by the previous test.
    const before = fs.readFileSync(path.join(tmpDir, "scope-a", "node-y", "flash-meta.json"), "utf8");
    const { res } = await call(mockPost("/api/unfreeze", {}));
    expect(res.statusCode).toBe(200);
    expect(res.json().daysShifted).toBe(0);

    const after = fs.readFileSync(path.join(tmpDir, "scope-a", "node-y", "flash-meta.json"), "utf8");
    expect(after).toBe(before);

    const { res: settingsRes } = await call(mockGet("/api/settings"));
    expect(settingsRes.json().frozenSince).toBeNull();
  });

  it("unfreezing after N days shifts every nextReview (content, graph, legacy exercises) by exactly N days", async () => {
    // Deterministic baseline, independent of any earlier test's mutations.
    const nodeXMeta = {
      schemaVersion: 2,
      id: crypto.randomUUID(),
      cards: {
        content: { easiness: 2.5, interval: 1, repetitions: 0, nextReview: "2026-01-01", seenCount: 0 },
        graph: { easiness: 2.5, interval: 1, repetitions: 0, nextReview: "2026-01-05", seenCount: 0 },
      },
      // Legacy per-exercise state that can still carry its own nextReview.
      exercises: { "old-exercise.md": { easiness: 2.5, interval: 1, repetitions: 0, nextReview: "2026-01-10", seenCount: 0 } },
    };
    fs.writeFileSync(path.join(tmpDir, "scope-a", "node-x", "flash-meta.json"), JSON.stringify(nodeXMeta));

    const N = 7;
    resetSettings();
    const { res: freezeRes } = await call(mockPost("/api/freeze", {}));
    const frozenSince = freezeRes.json().frozenSince;
    // Backdate frozenSince by N days directly on disk — same date helper the server uses.
    const settings = JSON.parse(fs.readFileSync(settingsFilePath(), "utf8"));
    settings.frozenSince = addDays(frozenSince, -N);
    fs.writeFileSync(settingsFilePath(), JSON.stringify(settings));

    const { res: unfreezeRes } = await call(mockPost("/api/unfreeze", {}));
    expect(unfreezeRes.statusCode).toBe(200);
    const body = unfreezeRes.json();
    expect(body.daysShifted).toBe(N);
    expect(body.filesUpdated).toBeGreaterThan(0);

    const updated = JSON.parse(fs.readFileSync(path.join(tmpDir, "scope-a", "node-x", "flash-meta.json"), "utf8"));
    expect(updated.cards.content.nextReview).toBe(addDays("2026-01-01", N));
    expect(updated.cards.graph.nextReview).toBe(addDays("2026-01-05", N));
    expect(updated.exercises["old-exercise.md"].nextReview).toBe(addDays("2026-01-10", N));

    const { res: settingsRes } = await call(mockGet("/api/settings"));
    expect(settingsRes.json().frozenSince).toBeNull();
  });
});

// ---------------------------------------------------------------------------
// GET /api/node-content
// ---------------------------------------------------------------------------

describe("GET /api/node-content", () => {
  it("returns 400 when nodeId or cardType is missing", async () => {
    const { res } = await call(mockGet("/api/node-content?nodeId=scope-a%2Fnode-x"));
    expect(res.statusCode).toBe(400);
  });

  it("returns 404 for an unknown node", async () => {
    const { res } = await call(
      mockGet("/api/node-content?nodeId=scope-a%2Fno-such-node&cardType=content"),
    );
    expect(res.statusCode).toBe(404);
  });

  it("returns content for a valid content node", async () => {
    const { res } = await call(
      mockGet("/api/node-content?nodeId=scope-a%2Fnode-x&cardType=content"),
    );
    expect(res.statusCode).toBe(200);
    expect(res.json().content).toBe("node-x content");
  });

  it("returns content for cardType=exercise too — exercise content lives in index.md", async () => {
    const { res } = await call(
      mockGet("/api/node-content?nodeId=scope-a%2Fnode-x&cardType=exercise"),
    );
    expect(res.statusCode).toBe(200);
    expect(res.json().content).toBe("node-x content");
  });
});

// ---------------------------------------------------------------------------
// GET /api/node-image
// ---------------------------------------------------------------------------

describe("GET /api/node-image", () => {
  it("returns 404 for a missing image", async () => {
    const { res } = await call(
      mockGet("/api/node-image?nodeId=scope-a%2Fnode-x&filename=missing.png"),
    );
    expect(res.statusCode).toBe(404);
  });

  it("returns 400 for path-traversal attempt in filename", async () => {
    const { res } = await call(
      mockGet("/api/node-image?nodeId=scope-a%2Fnode-x&filename=../../secret"),
    );
    expect(res.statusCode).toBe(400);
  });

  it("serves an existing image with correct Content-Type", async () => {
    const imgPath = path.join(tmpDir, "scope-a", "node-x", "sample.png");
    fs.writeFileSync(imgPath, Buffer.from([0x89, 0x50, 0x4e, 0x47]));
    const { res } = await call(
      mockGet("/api/node-image?nodeId=scope-a%2Fnode-x&filename=sample.png"),
    );
    expect(res.statusCode).toBe(200);
    expect(res._headers["Content-Type"]).toBe("image/png");
  });
});

// ---------------------------------------------------------------------------
// GET /api/node-notebook
// ---------------------------------------------------------------------------

describe("GET /api/node-notebook", () => {
  const nbUrl = (filename) =>
    `/api/node-notebook?nodeId=scope-a%2Fnode-w&filename=${encodeURIComponent(filename)}`;

  beforeAll(() => {
    const dir = path.join(tmpDir, "scope-a", "node-w");
    fs.writeFileSync(path.join(dir, "solution.ipynb"), JSON.stringify({ nbformat: 4, cells: [] }));
    fs.writeFileSync(path.join(dir, "broken.ipynb"), "{not json");
  });

  it("lists notebooks on the node in GET /api/graph", async () => {
    const { res } = await call(mockGet("/api/graph"));
    const nodes = res.json().nodes;
    expect(nodes.find((n) => n.id === "scope-a/node-w").notebooks).toEqual(["broken.ipynb", "solution.ipynb"]);
    expect(nodes.find((n) => n.id === "scope-a/node-y").notebooks).toEqual([]);
  });

  it("returns the parsed notebook JSON", async () => {
    const { res } = await call(mockGet(nbUrl("solution.ipynb")));
    expect(res.statusCode).toBe(200);
    expect(res.json().notebook).toEqual({ nbformat: 4, cells: [] });
  });

  it("returns 400 for a non-.ipynb filename", async () => {
    const { res } = await call(mockGet(nbUrl("index.md")));
    expect(res.statusCode).toBe(400);
  });

  it("returns 400 for path-traversal attempt in filename", async () => {
    const { res } = await call(mockGet(nbUrl("../../secret.ipynb")));
    expect(res.statusCode).toBe(400);
  });

  it("returns 403 for a nodeId escaping the map root", async () => {
    const { res } = await call(mockGet("/api/node-notebook?nodeId=..%2F..&filename=x.ipynb"));
    expect(res.statusCode).toBe(403);
  });

  it("returns 404 for a missing notebook", async () => {
    const { res } = await call(mockGet(nbUrl("missing.ipynb")));
    expect(res.statusCode).toBe(404);
  });

  it("returns 422 for a notebook that isn't valid JSON", async () => {
    const { res } = await call(mockGet(nbUrl("broken.ipynb")));
    expect(res.statusCode).toBe(422);
  });
});

// ---------------------------------------------------------------------------
// Non-API path
// ---------------------------------------------------------------------------

describe("non-API path", () => {
  it("forwards to next() for non-API paths", async () => {
    const { forwarded } = await call(mockGet("/some/page"));
    expect(forwarded).toBe(true);
  });
});

// ---------------------------------------------------------------------------
// Path confinement + missing map dir (publish-prep)
// ---------------------------------------------------------------------------

describe("POST /api/flash-meta — path confinement", () => {
  it("rejects a nodeId that escapes the map root into a sibling directory", async () => {
    const sibling = `${tmpDir}-sibling`;
    const nodeDir = path.join(sibling, "node");
    fs.mkdirSync(nodeDir, { recursive: true });
    const metaPath = path.join(nodeDir, "flash-meta.json");
    const original = JSON.stringify(makeFlashMeta());
    fs.writeFileSync(metaPath, original);
    try {
      const state = { easiness: 2.5, interval: 6, repetitions: 2, nextReview: TODAY, seenCount: 1 };
      const nodeId = `../${path.basename(sibling)}/node`;
      const { res } = await call(mockPost("/api/flash-meta", { nodeId, cardType: "content", state }));
      expect(res.statusCode).toBe(403);
      expect(fs.readFileSync(metaPath, "utf8")).toBe(original);
    } finally {
      fs.rmSync(sibling, { recursive: true, force: true });
    }
  });
});

describe("no map directory configured", () => {
  it("API calls fail with a hint to run ./setup", async () => {
    const saved = process.env.FLASHCARD_MAP_DIR;
    delete process.env.FLASHCARD_MAP_DIR;
    try {
      const { res } = await call(mockGet("/api/settings"));
      expect(res.statusCode).toBe(500);
      expect(res.json().error).toMatch(/FLASHCARD_MAP_DIR.*\.\/setup/);
    } finally {
      process.env.FLASHCARD_MAP_DIR = saved;
    }
  });

  it("the dev server refuses to start", async () => {
    const saved = process.env.FLASHCARD_MAP_DIR;
    delete process.env.FLASHCARD_MAP_DIR;
    try {
      const { fsApiPlugin } = await import("../../plugin/fs-api.mjs");
      const server = { middlewares: { use: () => {} } };
      expect(() => fsApiPlugin().configureServer(server)).toThrow(/\.\/setup/);
    } finally {
      process.env.FLASHCARD_MAP_DIR = saved;
    }
  });
});

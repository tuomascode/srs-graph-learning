import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { humaniseSlug } from "../src/lib/humanise.js";
import { addDays, defaultCardState, todayString } from "../src/lib/sm2.js";
import { log } from "./logger.mjs";

export const NO_MAP_DIR_MESSAGE =
  "No map directory configured: set FLASHCARD_MAP_DIR, or run ./setup <dir> from the repo root.";

// Read at call time, not import time: vite.config.js imports this module
// before it injects the repo-root .env into process.env.
function getMapRoot() {
  const dir = process.env.FLASHCARD_MAP_DIR;
  return dir ? path.resolve(dir) : null;
}

function isInside(root, target) {
  return target.startsWith(root + path.sep);
}

// ---------------------------------------------------------------------------
// Filesystem helpers
// ---------------------------------------------------------------------------

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function writeJson(filePath, obj) {
  fs.writeFileSync(filePath, JSON.stringify(obj, null, 2) + "\n", "utf8");
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    req.on("error", reject);
  });
}

export function sendJson(res, code, obj) {
  res.statusCode = code;
  res.setHeader("Content-Type", "application/json");
  res.setHeader("Cache-Control", "no-store");
  res.end(JSON.stringify(obj));
}

// ---------------------------------------------------------------------------
// flash-meta.json helpers
// ---------------------------------------------------------------------------

function defaultFlashMeta() {
  return {
    schemaVersion: 2,
    id: crypto.randomUUID(),
    cards: {
      content: defaultCardState(),
    },
    exercises: {},
  };
}

function ensureFlashMeta(nodeDir) {
  const metaPath = path.join(nodeDir, "flash-meta.json");
  if (!fs.existsSync(metaPath)) {
    const meta = defaultFlashMeta();
    writeJson(metaPath, meta);
    return meta;
  }
  const meta = readJson(metaPath);
  let dirty = false;
  if (!meta.exercises) { meta.exercises = {}; meta.schemaVersion = 2; dirty = true; }
  if (!meta.cards.graph) {
    meta.cards.graph = defaultCardState();
    dirty = true;
  }
  for (const cardState of Object.values(meta.cards)) {
    if (cardState.seenCount === undefined) { cardState.seenCount = 0; dirty = true; }
  }
  for (const exState of Object.values(meta.exercises)) {
    if (exState.seenCount === undefined) { exState.seenCount = 0; dirty = true; }
  }
  if (dirty) writeJson(metaPath, meta);
  return meta;
}

// ---------------------------------------------------------------------------
// flash-settings.json helpers
// ---------------------------------------------------------------------------

const DEFAULT_SETTINGS = { dailyLimit: 20, frozenSince: null };

function settingsPath(mapRoot) {
  return path.join(mapRoot, "flash-settings.json");
}

function readSettings(mapRoot) {
  const sp = settingsPath(mapRoot);
  if (!fs.existsSync(sp)) return { ...DEFAULT_SETTINGS };
  try {
    return { ...DEFAULT_SETTINGS, ...readJson(sp) };
  } catch {
    return { ...DEFAULT_SETTINGS };
  }
}

function writeSettings(mapRoot, settings) {
  writeJson(settingsPath(mapRoot), settings);
}

// ---------------------------------------------------------------------------
// Freeze / unfreeze helpers
// ---------------------------------------------------------------------------

// Local-midnight day difference (toStr - fromStr), matching addDays' local-time
// convention so freeze/unfreeze agrees with SM-2 date math on DST-transition days.
function daysBetween(fromStr, toStr) {
  const [y1, m1, d1] = fromStr.split("-").map(Number);
  const [y2, m2, d2] = toStr.split("-").map(Number);
  const from = new Date(y1, m1 - 1, d1);
  const to = new Date(y2, m2 - 1, d2);
  return Math.round((to - from) / 86400000);
}

// Recursively finds every flash-meta.json under dir, regardless of learningComplete
// — unlike walkGraph, freezing must cover scopes that aren't opted into review yet.
function findAllFlashMetaFiles(dir) {
  const results = [];
  let entries;
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return results;
  }
  for (const entry of entries) {
    const entryPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...findAllFlashMetaFiles(entryPath));
    } else if (entry.name === "flash-meta.json") {
      results.push(entryPath);
    }
  }
  return results;
}

// Recursively shifts every "nextReview" date string found anywhere in obj by `days`.
// Schema-agnostic on purpose: covers cards.content, cards.graph, and any legacy
// exercises.* entries without needing to know the flash-meta.json shape.
function shiftNextReviewDates(obj, days) {
  if (!obj || typeof obj !== "object") return;
  for (const [key, value] of Object.entries(obj)) {
    if (key === "nextReview" && typeof value === "string") {
      obj[key] = addDays(value, days);
    } else {
      shiftNextReviewDates(value, days);
    }
  }
}

// ---------------------------------------------------------------------------
// Graph walker
// ---------------------------------------------------------------------------

/**
 * Walk a graph directory and return nodes + edges.
 *
 * Only nodes whose immediate parent directory has `"learningComplete": true` in its
 * graph.json are included as flashcard nodes. This lets the user opt individual
 * subgraphs into review without including everything.
 *
 * node.id = relative path from mapRoot using "/" (e.g. "matrices/matrix")
 * node.neighbours = [id, ...]  (undirected, deduped, namespaced)
 */
function walkGraph(dir, relPrefix) {
  const nodes = [];
  const edges = [];
  const scopes = [];
  const stats = { nodeDirs: 0, graphJsons: 0, readyScopes: 0, newCardsToday: 0 };

  const graphPath = path.join(dir, "graph.json");
  let localEdges = [];
  let isReady = false;
  let nodeTypeMap = {};
  if (fs.existsSync(graphPath)) {
    try {
      const g = readJson(graphPath);
      localEdges = Array.isArray(g.edges) ? g.edges : [];
      isReady = g.learningComplete === true;
      nodeTypeMap = (g.nodes !== null && typeof g.nodes === "object") ? g.nodes : {};
    } catch {
      localEdges = [];
    }
  }

  if (isReady && relPrefix) {
    const slug = relPrefix.split("/").pop();
    const meta = ensureFlashMeta(dir);
    let content = "";
    try { content = fs.readFileSync(path.join(dir, "index.md"), "utf8"); } catch {}
    scopes.push({
      id: relPrefix,
      label: humaniseSlug(slug),
      content,
      flashMetaId: meta.id,
      graphCard: { state: meta.cards.graph },
    });
    stats.readyScopes++;
  }

  const neighbourMap = new Map();
  for (const { source, target } of localEdges) {
    const srcId = relPrefix ? `${relPrefix}/${source}` : source;
    const tgtId = relPrefix ? `${relPrefix}/${target}` : target;
    if (isReady) edges.push({ source: srcId, target: tgtId });
    if (!neighbourMap.has(srcId)) neighbourMap.set(srcId, new Set());
    if (!neighbourMap.has(tgtId)) neighbourMap.set(tgtId, new Set());
    neighbourMap.get(srcId).add(tgtId);
    neighbourMap.get(tgtId).add(srcId);
  }

  let entries;
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return { nodes, edges, scopes };
  }

  for (const entry of entries) {
    if (!entry.isDirectory()) continue;
    const childDir = path.join(dir, entry.name);
    const childId = relPrefix ? `${relPrefix}/${entry.name}` : entry.name;
    const indexPath = path.join(childDir, "index.md");

    if (!fs.existsSync(indexPath)) continue;
    stats.nodeDirs++;

    if (isReady) {
      const meta = ensureFlashMeta(childDir);
      let content = "";
      try {
        content = fs.readFileSync(indexPath, "utf8");
      } catch {
        content = "";
      }
      const composite = fs.existsSync(path.join(childDir, "graph.json"));
      const neighbours = [...(neighbourMap.get(childId) ?? [])];

      const IMAGE_EXTS = new Set([".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"]);
      const TASK_ANSWER_RE = /^image-(task|answer)-\d{2,}\.[^.]+$/;
      const files = fs.readdirSync(childDir).sort();
      const allImages = files.filter((f) => IMAGE_EXTS.has(path.extname(f).toLowerCase()));
      const notebooks = files.filter((f) => path.extname(f).toLowerCase() === ".ipynb");
      const images = allImages.filter((f) => !TASK_ANSWER_RE.test(f));
      const taskImages = allImages.filter((f) => TASK_ANSWER_RE.test(f) && f.startsWith("image-task-"));
      const answerImages = allImages.filter((f) => TASK_ANSWER_RE.test(f) && f.startsWith("image-answer-"));
      const nodeType = nodeTypeMap[entry.name]?.nodeType ?? "content";

      nodes.push({
        id: childId,
        label: humaniseSlug(entry.name),
        content,
        composite,
        neighbours,
        images,
        taskImages,
        answerImages,
        notebooks,
        flashMetaId: meta.id,
        nodeType,
        position: nodeTypeMap[entry.name]?.position ?? null,
        flashCards: {
          content: meta.cards.content,
        },
      });

      // Daily new-card limit caps unstudied content AND exercises, sharing one
      // budget (see queue.js buildQueue) — only structural category nodes are excluded.
      if (nodeType !== "category" && meta.cards.content.introducedOn === todayString()) {
        stats.newCardsToday++;
      }
    }

    if (fs.existsSync(path.join(childDir, "graph.json"))) {
      stats.graphJsons++;
      const sub = walkGraph(childDir, childId);
      nodes.push(...sub.nodes);
      edges.push(...sub.edges);
      scopes.push(...sub.scopes);
      stats.nodeDirs += sub.stats.nodeDirs;
      stats.graphJsons += sub.stats.graphJsons;
      stats.readyScopes += sub.stats.readyScopes;
      stats.newCardsToday += sub.stats.newCardsToday;
    }
  }

  return { nodes, edges, scopes, stats };
}

const EXT_MIME = {
  png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg",
  gif: "image/gif", webp: "image/webp", svg: "image/svg+xml",
};

function serveImage(res, imgPath) {
  const ext = path.extname(imgPath).slice(1).toLowerCase();
  const data = fs.readFileSync(imgPath);
  res.statusCode = 200;
  res.setHeader("Content-Type", EXT_MIME[ext] ?? "application/octet-stream");
  res.setHeader("Cache-Control", "public, max-age=60");
  res.end(data);
}

// ---------------------------------------------------------------------------
// Route handlers — (req, res, mapRoot)
// ---------------------------------------------------------------------------

async function handleGetGraph(req, res, mapRoot) {
  const { nodes, edges, scopes, stats } = walkGraph(mapRoot, "");
  const settings = readSettings(mapRoot);
  log("info", "GET /api/graph", { scopes: stats.readyScopes, nodeDirs: stats.nodeDirs, graphJsons: stats.graphJsons });
  sendJson(res, 200, { nodes, edges, scopes, settings, stats });
}

async function handlePostFlashMeta(req, res, mapRoot) {
  const raw = await readBody(req);
  const { nodeId, cardType, state, reviewDate } = JSON.parse(raw || "{}");
  if (!nodeId || !cardType || !state) {
    sendJson(res, 400, { error: "nodeId, cardType, state required" }); return;
  }
  if (reviewDate !== undefined && !(/^\d{4}-\d{2}-\d{2}$/.test(reviewDate) && reviewDate <= todayString())) {
    sendJson(res, 400, { error: "reviewDate must be YYYY-MM-DD and not in the future" }); return;
  }
  // A back-dated session (cards reviewed on paper on an earlier day) schedules from that day.
  const today = reviewDate ?? todayString();
  const metaPath = path.resolve(mapRoot, ...nodeId.split("/"), "flash-meta.json");
  if (!isInside(mapRoot, metaPath)) {
    sendJson(res, 403, { error: "Forbidden" }); return;
  }
  if (!fs.existsSync(metaPath)) {
    sendJson(res, 404, { error: "flash-meta.json not found for node" }); return;
  }
  const meta = readJson(metaPath);
  if (cardType === "exercise" || cardType === "content") {
    // Mark the day a card first leaves the unseen pool, and keep that marker on
    // later ratings — this is what lets the daily new-card limit survive a page
    // refresh (see queue.js buildQueue / fs-api.mjs stats.newCardsToday). Exercises
    // share this same "content" bucket and the same daily budget as content cards;
    // they're just also clamped to never repeat same-day.
    const prev = meta.cards.content;
    const wasUnseen = (prev?.seenCount ?? 0) === 0;
    const introducedOn = wasUnseen && state.seenCount > 0 ? today : prev?.introducedOn;
    let saved = introducedOn ? { ...state, introducedOn } : state;
    if (cardType === "exercise") {
      const tomorrow = addDays(today, 1);
      if (saved.nextReview < tomorrow) saved = { ...saved, nextReview: tomorrow };
    }
    meta.cards.content = saved;
  } else {
    meta.cards[cardType] = state;
  }
  writeJson(metaPath, meta);
  log("info", "POST /api/flash-meta", { nodeId, cardType, interval: state.interval, nextReview: state.nextReview, reviewDate });
  sendJson(res, 200, { ok: true });
}

async function handleGetSettings(req, res, mapRoot) {
  sendJson(res, 200, readSettings(mapRoot));
}

async function handlePostSettings(req, res, mapRoot) {
  const raw = await readBody(req);
  const body = JSON.parse(raw || "{}");
  const updated = { ...readSettings(mapRoot), ...body };
  writeSettings(mapRoot, updated);
  log("info", "POST /api/settings", { updated });
  sendJson(res, 200, { ok: true });
}

async function handlePostFreeze(req, res, mapRoot) {
  const settings = readSettings(mapRoot);
  if (settings.frozenSince) {
    sendJson(res, 400, { error: `Already frozen since ${settings.frozenSince}` }); return;
  }
  const frozenSince = todayString();
  writeSettings(mapRoot, { ...settings, frozenSince });
  log("info", "POST /api/freeze", { frozenSince });
  sendJson(res, 200, { ok: true, frozenSince });
}

async function handlePostUnfreeze(req, res, mapRoot) {
  const settings = readSettings(mapRoot);
  if (!settings.frozenSince) {
    sendJson(res, 400, { error: "Not frozen" }); return;
  }
  const days = daysBetween(settings.frozenSince, todayString());
  let filesUpdated = 0;
  if (days > 0) {
    for (const metaPath of findAllFlashMetaFiles(mapRoot)) {
      const meta = readJson(metaPath);
      shiftNextReviewDates(meta, days);
      writeJson(metaPath, meta);
      filesUpdated++;
    }
  }
  writeSettings(mapRoot, { ...settings, frozenSince: null });
  log("info", "POST /api/unfreeze", { daysShifted: days, filesUpdated });
  sendJson(res, 200, { ok: true, daysShifted: days, filesUpdated });
}

async function handleGetNodeContent(req, res, mapRoot) {
  const qs = new URL(req.url, "http://localhost").searchParams;
  const nodeId = qs.get("nodeId") ?? "";
  const cardType = qs.get("cardType") ?? "";
  if (!nodeId || !cardType) {
    sendJson(res, 400, { error: "nodeId and cardType required" }); return;
  }
  const filePath = path.resolve(mapRoot, ...nodeId.split("/"), "index.md");
  if (!isInside(mapRoot, filePath)) {
    sendJson(res, 403, { error: "Forbidden" }); return;
  }
  if (!fs.existsSync(filePath)) {
    sendJson(res, 404, { error: "Not found" }); return;
  }
  const content = fs.readFileSync(filePath, "utf8");
  sendJson(res, 200, { content });
}

async function handleGetImage(req, res, mapRoot) {
  const qs = new URL(req.url, "http://localhost").searchParams;
  const nodeId = qs.get("nodeId") ?? "";
  const filename = qs.get("filename") ?? "";
  if (!nodeId || !filename || filename.includes("/") || filename.includes("..")) {
    sendJson(res, 400, { error: "nodeId and filename required" }); return;
  }
  const imgPath = path.resolve(mapRoot, ...nodeId.split("/"), filename);
  if (!isInside(mapRoot, imgPath)) {
    sendJson(res, 403, { error: "Forbidden" }); return;
  }
  if (!fs.existsSync(imgPath)) {
    sendJson(res, 404, { error: "Not found" }); return;
  }
  serveImage(res, imgPath);
}

async function handleGetNotebook(req, res, mapRoot) {
  const qs = new URL(req.url, "http://localhost").searchParams;
  const nodeId = qs.get("nodeId") ?? "";
  const filename = qs.get("filename") ?? "";
  if (
    !nodeId || !filename || filename.includes("/") || filename.includes("..") ||
    path.extname(filename).toLowerCase() !== ".ipynb"
  ) {
    sendJson(res, 400, { error: "nodeId and .ipynb filename required" }); return;
  }
  const nbPath = path.resolve(mapRoot, ...nodeId.split("/"), filename);
  if (!isInside(mapRoot, nbPath)) {
    sendJson(res, 403, { error: "Forbidden" }); return;
  }
  if (!fs.existsSync(nbPath)) {
    sendJson(res, 404, { error: "Not found" }); return;
  }
  let notebook;
  try {
    notebook = JSON.parse(fs.readFileSync(nbPath, "utf8"));
  } catch {
    sendJson(res, 422, { error: "Notebook is not valid JSON" }); return;
  }
  sendJson(res, 200, { notebook });
}

// ---------------------------------------------------------------------------
// Route table
// ---------------------------------------------------------------------------

export const ROUTES = new Map([
  ["GET /api/graph",          handleGetGraph],
  ["POST /api/flash-meta",    handlePostFlashMeta],
  ["GET /api/settings",       handleGetSettings],
  ["POST /api/settings",      handlePostSettings],
  ["POST /api/freeze",        handlePostFreeze],
  ["POST /api/unfreeze",      handlePostUnfreeze],
  ["GET /api/node-content",   handleGetNodeContent],
  ["GET /api/node-image",     handleGetImage],
  ["GET /api/node-notebook",  handleGetNotebook],
]);

// ---------------------------------------------------------------------------
// API middleware — unified dispatch through ROUTES
// ---------------------------------------------------------------------------

export async function fsApiMiddleware(req, res, next) {
  const url = req.url?.split("?")[0] ?? "";
  if (!url.startsWith("/api/")) {
    next();
    return;
  }
  try {
    const handler = ROUTES.get(`${req.method} ${url}`);
    if (!handler) {
      sendJson(res, 404, { error: "Unknown API route" });
      return;
    }
    const mapRoot = getMapRoot();
    if (!mapRoot) {
      sendJson(res, 500, { error: NO_MAP_DIR_MESSAGE }); return;
    }
    await handler(req, res, mapRoot);
  } catch (e) {
    log("error", "unhandled API error", { url, message: String(e?.message ?? e) });
    sendJson(res, 500, { error: String(e?.message ?? e) });
  }
}

// ---------------------------------------------------------------------------
// Vite plugin
// ---------------------------------------------------------------------------

export function fsApiPlugin() {
  return {
    name: "fs-api",
    configureServer(server) {
      if (!getMapRoot()) throw new Error(NO_MAP_DIR_MESSAGE);
      server.middlewares.use(fsApiMiddleware);
    },
  };
}

// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../../src/App.jsx";
import { addDays, todayString } from "../../src/lib/sm2.js";

const TODAY = todayString();

function state(overrides = {}) {
  return { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount: 0, ...overrides };
}

function node(id) {
  return {
    id: `scope/${id}`,
    label: id,
    content: `${id} body`,
    nodeType: "content",
    neighbours: [],
    flashMetaId: `scope/${id}`,
    flashCards: { content: state() },
  };
}

const SCOPE = { id: "scope", label: "Scope", content: "", flashMetaId: "scope", graphCard: { state: state({ nextReview: addDays(TODAY, 30) }) } };

// In-memory stand-in for the fs-api plugin: ratings POSTed to /api/flash-meta
// change what the next GET /api/graph returns, like the filesystem does.
let disk;
let fetchMock;
beforeEach(() => {
  disk = { nodes: [node("a"), node("b")] };
  fetchMock = vi.fn(async (url, init) => {
    if (url === "/api/graph") {
      const body = {
        nodes: structuredClone(disk.nodes),
        edges: [],
        scopes: [SCOPE],
        settings: { dailyLimit: 20, frozenSince: null },
        stats: { newCardsToday: 0 },
      };
      return { ok: true, status: 200, json: async () => body };
    }
    if (url === "/api/flash-meta") {
      const { nodeId, state: s } = JSON.parse(init.body);
      disk.nodes.find((n) => n.id === nodeId).flashCards.content = s;
    }
    if (url.startsWith("/api/node-content?")) {
      const nodeId = new URLSearchParams(url.split("?")[1]).get("nodeId");
      return { ok: true, status: 200, json: async () => ({ content: `${nodeId} edited` }) };
    }
    return { ok: true, status: 200, json: async () => ({}) };
  });
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const graphFetches = () => fetchMock.mock.calls.filter(([u]) => u === "/api/graph").length;
const contentOption = () => screen.getByRole("button", { name: /^Content/ });

async function startContentReview() {
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: /^Content/ }));
  fireEvent.click(screen.getByRole("button", { name: /^Start studying/ }));
}

async function rateGood() {
  fireEvent.click(await screen.findByRole("button", { name: /Flip/ }));
  fireEvent.click(screen.getByRole("button", { name: /^Good/ }));
}

describe("App — leaving a review session shows due counts from disk", () => {
  it("← Graphs mid-session refetches the graph", async () => {
    await startContentReview();
    expect(contentOption).toThrow();
    await rateGood();
    await screen.findByText('What does "b" describe?');

    fireEvent.click(screen.getByRole("button", { name: "← Graphs" }));

    expect(await screen.findByText("1 due")).toBeTruthy();
    expect(graphFetches()).toBe(2);
  });

  it("Mode mid-session refetches the graph", async () => {
    await startContentReview();
    await rateGood();
    await screen.findByText('What does "b" describe?');

    fireEvent.click(screen.getByRole("button", { name: "Mode" }));

    expect(await screen.findByText("1 due")).toBeTruthy();
    expect(graphFetches()).toBe(2);
  });

  it.each(["Change graph", "Change study mode"])("%s on the done screen refetches the graph", async (label) => {
    await startContentReview();
    await rateGood();
    await screen.findByText('What does "b" describe?');
    await rateGood();

    fireEvent.click(await screen.findByRole("button", { name: label }));

    await vi.waitFor(() => expect(graphFetches()).toBe(2));
    await vi.waitFor(() => expect(screen.queryByText(/\d+ due/)).toBeNull());
    expect(contentOption()).toBeTruthy();
  });
});

describe("App — the next card starts face down", () => {
  it("never renders the next card's answer after a rating", async () => {
    await startContentReview();
    fireEvent.click(await screen.findByRole("button", { name: /Flip/ }));

    // Record every DOM state, not just the settled one: a flip state carried
    // over from the previous card shows the answer before an effect resets it.
    let answerShown = false;
    const observer = new MutationObserver(() => {
      if (document.body.textContent.includes("b body")) answerShown = true;
    });
    observer.observe(document.body, { childList: true, subtree: true, characterData: true });
    fireEvent.click(screen.getByRole("button", { name: /^Good/ }));
    await screen.findByText('What does "b" describe?');
    observer.disconnect();

    expect(answerShown).toBe(false);
    expect(screen.getByRole("button", { name: /Flip/ })).toBeTruthy();
  });

  it("a card rated Bad comes back face down", async () => {
    disk.nodes = [node("a")];
    await startContentReview();
    fireEvent.click(await screen.findByRole("button", { name: /Flip/ }));
    expect(screen.getByText("a body")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: /^Bad/ }));

    expect(await screen.findByRole("button", { name: /Flip/ })).toBeTruthy();
    expect(screen.queryByText("a body")).toBeNull();
  });

  it("reloading a card from disk turns it face down with the new content", async () => {
    await startContentReview();
    fireEvent.click(await screen.findByRole("button", { name: /Flip/ }));

    fireEvent.click(screen.getByTitle("Reload content from disk"));

    fireEvent.click(await screen.findByRole("button", { name: /Flip/ }));
    expect(await screen.findByText("scope/a edited")).toBeTruthy();
  });
});

describe("App — review column width", () => {
  const column = async () => (await screen.findByRole("button", { name: "← Graphs" })).closest(".mx-auto");

  it("content cards keep the narrow column", async () => {
    await startContentReview();
    expect((await column()).className).toContain("max-w-lg");
  });

  it("exercise cards get a wider column for wide answers (e.g. proof trees)", async () => {
    disk.nodes = [{ ...node("ex"), nodeType: "exercise", content: "# Task\nex task\n\n# Answer\nex answer" }];
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: /^Exercises/ }));
    fireEvent.click(screen.getByRole("button", { name: /^Start studying/ }));
    await screen.findByText("ex task");
    expect((await column()).className).toContain("max-w-3xl");
  });
});

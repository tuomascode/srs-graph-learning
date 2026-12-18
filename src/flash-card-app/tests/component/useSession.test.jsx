// @vitest-environment jsdom
import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useSession } from "../../src/hooks/useSession.js";
import { REQUEUE_OFFSET } from "../../src/lib/queue.js";
import { addDays, todayString } from "../../src/lib/sm2.js";

const TODAY = todayString();
const MODES = ["content", "exercises"];

function state(overrides = {}) {
  return { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount: 0, ...overrides };
}

function node(id, overrides = {}) {
  return {
    id: `scope/${id}`,
    label: id,
    content: `${id} body`,
    nodeType: "content",
    neighbours: [],
    flashMetaId: `scope/${id}`,
    flashCards: { content: state() },
    ...overrides,
  };
}

// a, b, c, d all new and due today; no edges, so queue order is node order.
const NODES = ["a", "b", "c", "d"].map((id) => node(id));

let fetchMock;
beforeEach(() => {
  fetchMock = vi.fn(async () => ({ ok: true, status: 200 }));
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => vi.unstubAllGlobals());

function setup({ nodes = NODES, modes = MODES, limit = 20, newCardsToday = 0, today = TODAY } = {}) {
  return renderHook(() => useSession(nodes, modes, limit, [], [], newCardsToday, today));
}

const queueIds = (result) => result.current.currentCard?.nodeId;
const lastPost = (url) => {
  const call = fetchMock.mock.calls.filter(([u]) => u === url).at(-1);
  return call && JSON.parse(call[1].body);
};

describe("useSession — initial queue", () => {
  it("starts on the first due card", () => {
    const { result } = setup();
    expect(result.current.currentCard.nodeId).toBe("scope/a");
    expect(result.current.remaining).toBe(4);
    expect(result.current.isDone).toBe(false);
    expect(result.current.dailyLimit).toBe(20);
  });

  it("is done with no current card when nothing is due", () => {
    const { result } = setup({ nodes: [node("x", { flashCards: { content: state({ nextReview: addDays(TODAY, 3) }) } })] });
    expect(result.current.isDone).toBe(true);
    expect(result.current.currentCard).toBeNull();
    expect(result.current.nextReviewDate).toBe(addDays(TODAY, 3));
  });

  it("caps new cards at the daily limit minus cards already introduced today", () => {
    const { result } = setup({ limit: 3, newCardsToday: 1 });
    expect(result.current.remaining).toBe(2);
    expect(result.current.newCardsTodayCount).toBe(1);
  });
});

describe("useSession — rate", () => {
  it("good: persists the new state and removes the card", async () => {
    const { result } = setup();
    await act(() => result.current.rate(5));
    const body = lastPost("/api/flash-meta");
    expect(body.nodeId).toBe("scope/a");
    expect(body.cardType).toBe("content");
    expect(body.state.seenCount).toBe(1);
    expect(body.state.nextReview > TODAY).toBe(true);
    expect(body).not.toHaveProperty("reviewDate");
    expect(result.current.remaining).toBe(3);
    expect(queueIds(result)).toBe("scope/b");
    expect(result.current.newCardsTodayCount).toBe(1);
  });

  it("bad content card: stays due today and is requeued REQUEUE_OFFSET places later", async () => {
    const { result } = setup();
    await act(() => result.current.rate(1));
    expect(lastPost("/api/flash-meta").state.nextReview).toBe(TODAY);
    expect(result.current.remaining).toBe(4);
    const seen = [];
    for (let i = 0; i < REQUEUE_OFFSET + 1; i++) {
      seen.push(result.current.currentCard.nodeId);
      await act(() => result.current.rate(5));
    }
    expect(seen).toEqual(["scope/b", "scope/c", "scope/a"].slice(0, REQUEUE_OFFSET + 1));
  });

  it("a requeued card counts as new only once", async () => {
    const { result } = setup({ nodes: [node("a")] });
    await act(() => result.current.rate(1));
    expect(result.current.newCardsTodayCount).toBe(1);
    await act(() => result.current.rate(5));
    expect(result.current.newCardsTodayCount).toBe(1);
    expect(result.current.isDone).toBe(true);
  });

  it("bad exercise card leaves the queue (never repeated same day)", async () => {
    const { result } = setup({ nodes: [node("ex", { nodeType: "exercise" }), node("b")] });
    expect(result.current.currentCard.cardType).toBe("exercise");
    await act(() => result.current.rate(1));
    expect(lastPost("/api/flash-meta").cardType).toBe("exercise");
    expect(result.current.remaining).toBe(1);
    expect(queueIds(result)).toBe("scope/b");
  });

  it("back-dated session sends reviewDate with each rating", async () => {
    const past = addDays(TODAY, -2);
    const { result } = setup({ today: past, nodes: [node("a", { flashCards: { content: state({ nextReview: past }) } })] });
    await act(() => result.current.rate(5));
    expect(lastPost("/api/flash-meta").reviewDate).toBe(past);
  });

  it("failed POST rejects and leaves the queue unchanged", async () => {
    fetchMock.mockResolvedValueOnce({ ok: false, status: 500 });
    const { result } = setup();
    await expect(act(() => result.current.rate(5))).rejects.toThrow("flash-meta POST failed: 500");
    expect(result.current.remaining).toBe(4);
    expect(queueIds(result)).toBe("scope/a");
    expect(result.current.newCardsTodayCount).toBe(0);
  });

  it("is a no-op once the session is done", async () => {
    const { result } = setup({ nodes: [] });
    await act(() => result.current.rate(5));
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("useSession — schedule", () => {
  it("persists nextReview exactly `days` ahead and removes the card", async () => {
    const { result } = setup();
    await act(() => result.current.schedule(10));
    expect(lastPost("/api/flash-meta").state.nextReview).toBe(addDays(TODAY, 10));
    expect(result.current.remaining).toBe(3);
    expect(result.current.newCardsTodayCount).toBe(1);
  });
});

describe("useSession — review (come back to this)", () => {
  it("requeues the card without persisting or counting it as introduced", () => {
    const { result } = setup();
    act(() => result.current.review());
    expect(fetchMock).not.toHaveBeenCalled();
    expect(result.current.remaining).toBe(4);
    expect(queueIds(result)).toBe("scope/b");
    expect(result.current.newCardsTodayCount).toBe(0);
  });

  it("the reviewed card comes back unchanged and still new", async () => {
    const { result } = setup();
    act(() => result.current.review());
    for (let i = 0; i < REQUEUE_OFFSET; i++) await act(() => result.current.rate(5));
    expect(result.current.currentCard.nodeId).toBe("scope/a");
    expect(result.current.currentCard.state.seenCount).toBe(0);
    expect(result.current.currentCard.requeueKey).toBe(1);
  });
});

describe("useSession — reloadCurrentCard", () => {
  it("swaps the current card's content and bumps its reloadKey", () => {
    const { result } = setup();
    act(() => result.current.reloadCurrentCard("fresh body"));
    expect(result.current.currentCard.content).toBe("fresh body");
    expect(result.current.currentCard.reloadKey).toBe(1);
    act(() => result.current.reloadCurrentCard("fresher"));
    expect(result.current.currentCard.reloadKey).toBe(2);
    expect(result.current.remaining).toBe(4);
  });
});

describe("useSession — setDailyLimit", () => {
  it("clamps to at least 1, persists it and rebuilds the queue", async () => {
    const { result } = setup();
    await act(() => result.current.setDailyLimit(0));
    expect(result.current.dailyLimit).toBe(1);
    expect(lastPost("/api/settings")).toEqual({ dailyLimit: 1 });
    expect(result.current.remaining).toBe(1);
    await act(() => result.current.setDailyLimit(3));
    expect(result.current.remaining).toBe(3);
  });

  it("still rebuilds the queue when saving settings fails", async () => {
    const errSpy = vi.spyOn(console, "error").mockImplementation(() => {});
    fetchMock.mockResolvedValueOnce({ ok: false, status: 500 });
    const { result } = setup();
    await act(() => result.current.setDailyLimit(2));
    expect(result.current.remaining).toBe(2);
    expect(errSpy).toHaveBeenCalled();
    errSpy.mockRestore();
  });
});

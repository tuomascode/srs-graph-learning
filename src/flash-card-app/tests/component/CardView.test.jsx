// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("../../src/components/card/ScopeGraph.jsx", () => ({
  ScopeGraph: ({ scopeId }) => <div data-testid="scope-graph">{scopeId}</div>,
}));
vi.mock("../../src/components/NotebookView.jsx", () => ({
  NotebookView: ({ filename }) => <div data-testid="notebook">{filename}</div>,
}));

const { CardView } = await import("../../src/components/card/CardView.jsx");

afterEach(cleanup);

const TODAY = new Date().toISOString().slice(0, 10);
const state = (seenCount = 0) => ({ easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount });

function makeCard(overrides = {}) {
  return {
    nodeId: "neural-nets/backprop",
    cardType: "content",
    label: "Backprop",
    content: "Chain rule body.\n\n# hint\nThink gradients.",
    images: [],
    taskImages: [],
    answerImages: [],
    notebooks: [],
    neighbours: [],
    state: state(),
    ...overrides,
  };
}

function renderCard(card, extra = {}) {
  const handlers = { onRate: vi.fn(), onSchedule: vi.fn(), onReview: vi.fn(), onReload: vi.fn() };
  render(<CardView card={card} {...handlers} allNodes={[]} edges={[]} {...extra} />);
  return handlers;
}

const flipButton = () => screen.getByRole("button", { name: /Flip|Done — self-evaluate|Show sub-graph/ });
const ratingButton = (label) => screen.getByRole("button", { name: new RegExp(`^${label}`) });

describe("CardView — shared chrome across card types", () => {
  const cards = {
    content: makeCard(),
    exercise: makeCard({ cardType: "exercise", label: "Ex 1", content: "# Task\nDo it.\n\n# Answer\nDone." }),
    graph: makeCard({ cardType: "graph", nodeId: "neural-nets", label: "Neural nets", content: "" }),
  };

  for (const [type, card] of Object.entries(cards)) {
    describe(type, () => {
      it("shows the type badge and label", () => {
        renderCard(card);
        expect(screen.getByText(type)).toBeTruthy();
        expect(screen.getAllByText(card.label, { exact: false }).length).toBeGreaterThan(0);
      });

      it("reload button calls onReload, and is absent without the handler", () => {
        const h = renderCard(card);
        fireEvent.click(screen.getByTitle("Reload content from disk"));
        expect(h.onReload).toHaveBeenCalledOnce();
        cleanup();
        renderCard(card, { onReload: undefined });
        expect(screen.queryByTitle("Reload content from disk")).toBeNull();
      });

      it("hides rating buttons until flipped", () => {
        renderCard(card);
        expect(screen.queryByRole("button", { name: /^Good/ })).toBeNull();
        fireEvent.click(flipButton());
        expect(ratingButton("Good")).toBeTruthy();
      });

      it("Space flips the card", () => {
        renderCard(card);
        fireEvent.keyDown(document.body, { code: "Space" });
        expect(ratingButton("Good")).toBeTruthy();
      });

      it("rating buttons call onRate with 1 / 3 / 5", () => {
        const h = renderCard(card);
        fireEvent.click(flipButton());
        fireEvent.click(ratingButton("Bad"));
        fireEvent.click(ratingButton("Neutral"));
        fireEvent.click(ratingButton("Good"));
        expect(h.onRate.mock.calls).toEqual([[1], [3], [5]]);
      });

      it("custom interval calls onSchedule with the day count", () => {
        const h = renderCard(card);
        fireEvent.click(flipButton());
        fireEvent.change(screen.getByLabelText("Review again in"), { target: { value: "7" } });
        fireEvent.click(screen.getByRole("button", { name: /^Set/ }));
        expect(h.onSchedule).toHaveBeenCalledWith(7);
      });

      it("new card offers 'Review — come back to this', calling onReview", () => {
        const h = renderCard(card);
        fireEvent.click(flipButton());
        fireEvent.click(screen.getByRole("button", { name: "Review — come back to this" }));
        expect(h.onReview).toHaveBeenCalledOnce();
      });

      it("already-seen card has no 'Review — come back to this' button", () => {
        renderCard({ ...card, state: state(2) });
        fireEvent.click(flipButton());
        expect(screen.queryByRole("button", { name: "Review — come back to this" })).toBeNull();
      });
    });
  }
});

describe("CardView — per-type content", () => {
  it("content: shows the scope label, the hint before flip and the body after", () => {
    renderCard(makeCard({ images: ["a.png"] }));
    expect(screen.getByText("· Neural Nets")).toBeTruthy();
    expect(screen.getByText("Think gradients.")).toBeTruthy();
    expect(screen.queryByText("Chain rule body.")).toBeNull();
    fireEvent.click(flipButton());
    expect(screen.getByText("Chain rule body.")).toBeTruthy();
    expect(screen.queryByText("Think gradients.")).toBeNull();
    expect(screen.getByAltText("a.png").getAttribute("src")).toBe(
      "/api/node-image?nodeId=neural-nets%2Fbackprop&filename=a.png"
    );
  });

  it("exercise: task before flip; answer, answer images and notebooks after", () => {
    renderCard(makeCard({
      cardType: "exercise",
      content: "# Task\nDo it.\n\n# Answer\nDone.",
      taskImages: ["t.png"],
      answerImages: ["ans.png"],
      notebooks: ["nb.ipynb"],
    }));
    expect(screen.getByText("Do it.")).toBeTruthy();
    expect(screen.getByAltText("t.png")).toBeTruthy();
    expect(screen.queryByText("Done.")).toBeNull();
    fireEvent.click(flipButton());
    expect(screen.getByText("Done.")).toBeTruthy();
    expect(screen.getByAltText("ans.png")).toBeTruthy();
    expect(screen.getByTestId("notebook").textContent).toBe("nb.ipynb");
    expect(screen.getByText(/Rate your performance on paper/)).toBeTruthy();
  });

  it("graph: counts direct children before flip, shows the sub-graph after", () => {
    const allNodes = [{ id: "neural-nets/a" }, { id: "neural-nets/b" }, { id: "neural-nets/b/deep" }, { id: "other/x" }];
    renderCard(makeCard({ cardType: "graph", nodeId: "neural-nets", label: "Neural nets", content: "" }), { allNodes });
    expect(screen.getByText("2 nodes")).toBeTruthy();
    fireEvent.click(flipButton());
    expect(screen.getByTestId("scope-graph").textContent).toBe("neural-nets");
  });
});

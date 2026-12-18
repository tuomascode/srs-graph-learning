// @vitest-environment jsdom
import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { MarkdownMath } from "../../src/components/MarkdownMath.jsx";

afterEach(cleanup);

const displays = (source) => render(<MarkdownMath source={source} />).container.querySelectorAll(".katex-display").length;

describe("MarkdownMath — display math", () => {
  it("renders a $$…$$ block as display math", () => {
    expect(displays("$$\nx = y\n$$")).toBe(1);
  });

  it("renders a line holding only $$…$$ as display math (so wide proof trees get the scrolling display box)", () => {
    expect(displays("Intro\n\n$$\\dfrac{A}{B}$$\n\nOutro")).toBe(1);
  });

  it("keeps $$…$$ inside running text inline", () => {
    expect(displays("so $$x$$ holds")).toBe(0);
  });
});

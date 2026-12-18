import { Component } from "react";
import ReactMarkdown from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import "katex/dist/katex.min.css";

// remark-math 6 parses a one-line $$…$$ as inline math, so wide proof trees written that way
// would skip the scrolling .katex-display box; a line holding only $$…$$ is meant as display.
const promoteDisplayMath = (src) => src.replace(/^[ \t]*\$\$([^\n]+?)\$\$[ \t]*$/gm, (_, tex) => `$$\n${tex}\n$$`);

export class MarkdownMath extends Component {
  constructor(props) {
    super(props);
    this.state = { err: null };
  }

  static getDerivedStateFromError() {
    return { err: true };
  }

  componentDidUpdate(prevProps) {
    if (prevProps.source !== this.props.source) this.setState({ err: null });
  }

  render() {
    const { source, invert = true } = this.props;
    if (this.state.err) {
      return <pre className="whitespace-pre-wrap text-sm text-slate-300">{source}</pre>;
    }
    return (
      <div className={`prose prose-sm max-w-none ${invert ? "prose-invert" : ""}`}>
        <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]}>
          {promoteDisplayMath(source)}
        </ReactMarkdown>
      </div>
    );
  }
}

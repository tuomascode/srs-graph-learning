/**
 * In-memory replica of the test-graph/ directory structure.
 *
 * makeTestGraph(today) returns { nodes, scopes } in the exact shape that
 * walkGraph() / GET /api/graph produces, so it can be dropped directly into
 * buildQueue and stats functions without any filesystem reads.
 *
 * Graph structure mirrors test-graph/. Exercises are standalone sibling
 * nodes (nodeType "exercise") linked from their originating content node,
 * matching how migrate_node_exercises() converts them on disk:
 *   scope: neural-networks (3 content nodes + 4 exercise nodes)
 *     activation-functions  — neighbours: [backpropagation]
 *       └─ activation-functions-sigmoid-derivative (exercise)
 *       └─ activation-functions-relu-vs-sigmoid (exercise)
 *     backpropagation       — neighbours: [gradient-descent, activation-functions]
 *     gradient-descent      — neighbours: [backpropagation]
 *       └─ gradient-descent-gradient-step (exercise)
 *       └─ gradient-descent-learning-rate-effect (exercise)
 *
 *   scope: probability (3 content nodes + 2 exercise nodes)
 *     random-variables      — neighbours: [bayes-theorem, expectation]
 *     bayes-theorem         — neighbours: [random-variables]
 *       └─ bayes-theorem-medical-test (exercise)
 *     expectation           — neighbours: [random-variables]
 *       └─ expectation-expected-value (exercise)
 *
 * All flash states are reset to { easiness: 2.5, interval: 1, repetitions: 0, nextReview: today }.
 * Pass a different today string to simulate a later date.
 */
export function makeTestGraph(today = "2026-01-01") {
  const fresh = () => ({ easiness: 2.5, interval: 1, repetitions: 0, nextReview: today, seenCount: 0 });

  function makeNode(id, neighbours, nodeType = "content", images = []) {
    return {
      id,
      label: id.split("/").pop().replace(/-/g, " "),
      content: `# ${id}\n\nContent for ${id}.`,
      composite: false,
      neighbours,
      images,
      taskImages: [],
      answerImages: [],
      flashMetaId: `meta-${id}`,
      nodeType,
      flashCards: { content: fresh() },
    };
  }

  function makeExerciseNode(id) {
    const node = makeNode(id, [], "exercise");
    node.content = `# Task\n\nExercise: ${id}\n\n# Answer\n\nAnswer for ${id}.`;
    return node;
  }

  const nodes = [
    makeNode(
      "neural-networks/activation-functions",
      ["neural-networks/backpropagation"],
    ),
    makeExerciseNode("neural-networks/activation-functions-sigmoid-derivative"),
    makeExerciseNode("neural-networks/activation-functions-relu-vs-sigmoid"),
    makeNode(
      "neural-networks/backpropagation",
      ["neural-networks/gradient-descent", "neural-networks/activation-functions"],
    ),
    makeNode(
      "neural-networks/gradient-descent",
      ["neural-networks/backpropagation"],
    ),
    makeExerciseNode("neural-networks/gradient-descent-gradient-step"),
    makeExerciseNode("neural-networks/gradient-descent-learning-rate-effect"),
    makeNode(
      "probability/random-variables",
      ["probability/bayes-theorem", "probability/expectation"],
    ),
    makeNode(
      "probability/bayes-theorem",
      ["probability/random-variables"],
    ),
    makeExerciseNode("probability/bayes-theorem-medical-test"),
    makeNode(
      "probability/expectation",
      ["probability/random-variables"],
    ),
    makeExerciseNode("probability/expectation-expected-value"),
  ];

  const scopes = [
    {
      id: "neural-networks",
      label: "Neural Networks",
      content: "Overview of neural networks.",
      flashMetaId: "meta-neural-networks",
      graphCard: { state: fresh() },
    },
    {
      id: "probability",
      label: "Probability",
      content: "Overview of probability theory.",
      flashMetaId: "meta-probability",
      graphCard: { state: fresh() },
    },
  ];

  const edges = [
    { source: "neural-networks/backpropagation", target: "neural-networks/activation-functions" },
    { source: "neural-networks/backpropagation", target: "neural-networks/gradient-descent" },
    { source: "neural-networks/activation-functions", target: "neural-networks/activation-functions-sigmoid-derivative" },
    { source: "neural-networks/activation-functions", target: "neural-networks/activation-functions-relu-vs-sigmoid" },
    { source: "neural-networks/gradient-descent", target: "neural-networks/gradient-descent-gradient-step" },
    { source: "neural-networks/gradient-descent", target: "neural-networks/gradient-descent-learning-rate-effect" },
    { source: "probability/random-variables", target: "probability/bayes-theorem" },
    { source: "probability/random-variables", target: "probability/expectation" },
    { source: "probability/bayes-theorem", target: "probability/bayes-theorem-medical-test" },
    { source: "probability/expectation", target: "probability/expectation-expected-value" },
  ];

  return { nodes, scopes, edges };
}

/**
 * Return total exercise-node count across all nodes.
 * Useful for asserting counts in tests.
 */
export function totalExerciseCount(nodes) {
  return nodes.filter((n) => n.nodeType === "exercise").length;
}
